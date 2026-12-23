"""Read-only WIP-9.2.1 kiosk pipeline metrics with a durable observed-transition journal."""
from __future__ import annotations
import json, os, sqlite3, subprocess, time
from datetime import datetime
from zoneinfo import ZoneInfo

_CACHE = {"at": 0, "data": None}
TZ = ZoneInfo("Europe/Moscow")
try:
    import wip932_recovery_backlog as _recovery_backlog_module
    _recovery_backlog = _recovery_backlog_module._groups
except Exception:
    _recovery_backlog_module = None
    _recovery_backlog = None
EVENT_DB = "/var/lib/crm-system-health/kiosk-stage-events.sqlite3"
CLASSIFIER_VERSION = "wip932-stage-state-v2"
CRM_SQL = r"""
WITH cohort AS (
 SELECT p.id, CASE WHEN p.source_table LIKE '%44%' THEN 'LAW44' WHEN p.source_table LIKE '%223%' THEN 'LAW223' ELSE 'UNKNOWN' END law,
        coalesce(a.admission_state,'UNKNOWN') admission,
        coalesce(a.admission_policy_version,'') policy,
        coalesce(p.ai_assessment_status,'UNASSESSED') ai_state,
        coalesce(p.crm_stage,'UNKNOWN') crm_stage,
        coalesce(p.award_status,'UNKNOWN') award_status
 FROM crm_procurements p LEFT JOIN crm_procurement_scope_authority a ON a.procurement_id=p.id
 WHERE p.crm_created_at >= (date_trunc('day',now() AT TIME ZONE 'Europe/Moscow') AT TIME ZONE 'Europe/Moscow') AND p.crm_created_at < (date_trunc('day',now() AT TIME ZONE 'Europe/Moscow') AT TIME ZONE 'Europe/Moscow') + interval '1 day'
), latest AS (
 SELECT DISTINCT ON (procurement_id) procurement_id,status,normalized_result,started_at,completed_at
 FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2'
 ORDER BY procurement_id,started_at DESC
), opp AS (
 SELECT procurement_id,count(*) FILTER(WHERE status='CURRENT') current_count,
        count(*) FILTER(WHERE status='CURRENT' AND commercial_state='ACTIVE') active_count
 FROM crm_procurement_category_opportunities GROUP BY procurement_id
), rows AS (
 SELECT c.id,c.law,c.admission,c.policy,c.ai_state,c.crm_stage,c.award_status,
        coalesce(l.status,'') primary_status,
        coalesce(l.normalized_result->>'original_medal','') medal,
        coalesce(l.normalized_result#>>'{quality_gate,quality_status}','') quality,
        coalesce(l.completed_at::text,'') primary_completed,
        coalesce(o.current_count,0) opportunities,coalesce(o.active_count,0) active_opportunities
 FROM cohort c LEFT JOIN latest l ON l.procurement_id=c.id LEFT JOIN opp o ON o.procurement_id=c.id
)
SELECT id,law,admission,policy,ai_state,crm_stage,award_status,primary_status,medal,quality,primary_completed,opportunities,active_opportunities FROM rows ORDER BY id
"""
DOC_SQL = r"""
WITH q AS (
 SELECT DISTINCT ON(procurement_id) procurement_id,status,attempt_count,coalesce(completed_at,started_at,created_at) event_at,started_at,worker_id,lease_expires_at,heartbeat_at,pipeline_generation,category_context->>'documents_ready_for_parsing' documents_ready_for_parsing
 FROM document_processing_queue WHERE procurement_id=ANY(ARRAY[IDS]::bigint[]) ORDER BY procurement_id,coalesce(completed_at,started_at,created_at) DESC,id DESC
), parsed AS (SELECT procurement_id,count(*) rows FROM structured_estimate_rows WHERE procurement_id=ANY(ARRAY[IDS]::bigint[]) GROUP BY procurement_id),
 norm AS (SELECT DISTINCT ON(procurement_id) procurement_id,status,coverage_complete,updated_at FROM estimate_row_normalization_procurements WHERE procurement_id=ANY(ARRAY[IDS]::bigint[]) ORDER BY procurement_id,updated_at DESC,run_id DESC)
SELECT ids.id,coalesce(q.status,''),coalesce(q.attempt_count,0),coalesce(q.event_at::text,''),coalesce(q.started_at::text,''),coalesce(q.worker_id::text,''),coalesce(q.lease_expires_at::text,''),coalesce(q.heartbeat_at::text,''),coalesce(p.rows,0),coalesce(n.status,''),coalesce(n.coverage_complete,false),coalesce(n.updated_at::text,''),coalesce(q.pipeline_generation,''),coalesce(q.documents_ready_for_parsing,'false')
FROM unnest(ARRAY[IDS]::bigint[]) ids(id) LEFT JOIN q ON q.procurement_id=ids.id LEFT JOIN parsed p ON p.procurement_id=ids.id LEFT JOIN norm n ON n.procurement_id=ids.id ORDER BY ids.id
"""

def _psql(db, sql, timeout=18):
    p = subprocess.run(["runuser","-u","postgres","--","psql","-X","-q","-A","-t","-F","|","-d",db,"-v","ON_ERROR_STOP=1","-c",sql],capture_output=True,text=True,timeout=timeout,check=True)
    return [line.split("|") for line in p.stdout.splitlines() if "|" in line]

def _event_kind(old_state, new_state):
    """Classify observed state transitions; never infer intra-snapshot timestamps."""
    terminal={"SUCCESS","COMPLETED","DONE","PRESENT","ELIGIBLE","ACTIVE","NO_DOCUMENT_RESEARCH"}
    received={"WAITING","RUNNING","PROCESSING","IN_PROGRESS",*terminal,"FAILED","ERROR","INVALID","STALE","OUT_OF_PROFILE","REJECTED","EXCLUDED","DISABLED"}
    old_state=str(old_state).upper(); new_state=str(new_state).upper()
    # A true re-entry from a terminal stage into a nonterminal queue is a new
    # arrival. Terminal-to-terminal classifier changes remain ordinary transitions.
    arrival=(old_state in ("NOT_RECEIVED","UNKNOWN") and new_state in received) or (old_state in terminal and new_state in received and new_state not in terminal)
    completion=old_state not in terminal and new_state in terminal
    return arrival, completion

def _event_journal(records, scope="today_cohort"):
    """Persist observed stage snapshots and transitions without inventing backdated events."""
    now = datetime.now(TZ).isoformat(timespec="seconds")
    day = datetime.now(TZ).date().isoformat()
    ids = sorted(int(r["id"]) for r in records)
    import hashlib
    snapshot_id = day.replace("-", "") + "-" + scope + "-" + hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest()[:16]
    observation_id = datetime.now(TZ).strftime("%Y%m%dT%H%M%S%f%z") + "-" + scope
    stage_counts = {}
    for r in records:
        for stage, state in r["stages"].items():
            item = stage_counts.setdefault(stage, {})
            state = str(state).upper()
            item[state] = item.get(state, 0) + 1
    os.makedirs(os.path.dirname(EVENT_DB),exist_ok=True)
    with sqlite3.connect(EVENT_DB,timeout=3) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE IF NOT EXISTS stage_state_scoped(procurement_id INTEGER,stage TEXT,scope TEXT,state TEXT,law TEXT,first_seen TEXT,last_seen TEXT,PRIMARY KEY(procurement_id,stage,scope))")
        db.execute("CREATE TABLE IF NOT EXISTS stage_event_scoped(id INTEGER PRIMARY KEY,procurement_id INTEGER,stage TEXT,scope TEXT,old_state TEXT,new_state TEXT,observed_at TEXT,law TEXT,kind TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS cohort_snapshot(snapshot_id TEXT PRIMARY KEY,day TEXT NOT NULL,observed_at TEXT NOT NULL,cohort_size INTEGER NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS cohort_member(snapshot_id TEXT NOT NULL,procurement_id INTEGER NOT NULL,law TEXT NOT NULL,PRIMARY KEY(snapshot_id,procurement_id))")
        db.execute("CREATE TABLE IF NOT EXISTS cohort_scope_snapshot(snapshot_id TEXT PRIMARY KEY,scope TEXT NOT NULL,observed_at TEXT NOT NULL,member_count INTEGER NOT NULL)")
        # Stable cohort_id identifies membership; observation_id preserves every poll.
        db.execute("CREATE TABLE IF NOT EXISTS stage_observation_snapshot(observation_id TEXT PRIMARY KEY,cohort_id TEXT NOT NULL,scope TEXT NOT NULL,observed_at TEXT NOT NULL,member_count INTEGER NOT NULL,stage_counts_json TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS stage_observation_member(observation_id TEXT NOT NULL,procurement_id INTEGER NOT NULL,law TEXT NOT NULL,PRIMARY KEY(observation_id,procurement_id))")
        db.execute("CREATE TABLE IF NOT EXISTS stage_classifier_baseline(scope TEXT PRIMARY KEY,version TEXT NOT NULL,updated_at TEXT NOT NULL)")
        classifier=db.execute("SELECT version FROM stage_classifier_baseline WHERE scope=?",(scope,)).fetchone()
        has_prior=db.execute("SELECT 1 FROM stage_state_scoped WHERE scope=? LIMIT 1",(scope,)).fetchone() is not None
        classifier_changed=(classifier is not None and classifier[0]!=CLASSIFIER_VERSION) or (classifier is None and has_prior)
        db.execute("INSERT INTO stage_classifier_baseline(scope,version,updated_at) VALUES(?,?,?) ON CONFLICT(scope) DO UPDATE SET version=excluded.version,updated_at=excluded.updated_at",(scope,CLASSIFIER_VERSION,now))
        db.execute("INSERT INTO stage_observation_snapshot VALUES(?,?,?,?,?,?)",(observation_id,snapshot_id,scope,now,len(ids),json.dumps(stage_counts,ensure_ascii=False,separators=(",",":"))))
        db.executemany("INSERT INTO stage_observation_member VALUES(?,?,?)",[(observation_id,int(r["id"]),r["law"]) for r in records])
        db.execute("INSERT OR IGNORE INTO cohort_scope_snapshot VALUES(?,?,?,?)",(snapshot_id,scope,now,len(ids)))
        db.execute("INSERT OR IGNORE INTO cohort_snapshot VALUES(?,?,?,?)",(snapshot_id,day,now,len(ids)))
        db.executemany("INSERT OR IGNORE INTO cohort_member VALUES(?,?,?)",[(snapshot_id,int(r["id"]),r["law"]) for r in records])
        for r in records:
            for stage,state in r["stages"].items():
                state=str(state).upper()
                old=db.execute("SELECT state FROM stage_state_scoped WHERE procurement_id=? AND stage=? AND scope=?",(r["id"],stage,scope)).fetchone()
                if old is None:
                    db.execute("INSERT INTO stage_state_scoped VALUES(?,?,?,?,?,?,?)",(r["id"],stage,scope,state,r["law"],now,now))
                    # First observation is a baseline, not a historical transition.
                elif old[0] != state:
                    old_state=str(old[0]).upper()
                    arrival,completion=_event_kind(old_state,state)
                    kinds=[]
                    if arrival: kinds.append("ARRIVAL_OBSERVED")
                    if completion: kinds.append("COMPLETION_OBSERVED")
                    if not kinds: kinds=["OBSERVED_TRANSITION"]
                    db.execute("UPDATE stage_state_scoped SET state=?,law=?,last_seen=? WHERE procurement_id=? AND stage=? AND scope=?",(state,r["law"],now,r["id"],stage,scope))
                    # Classifier migrations rebase current states without inventing operational transitions.
                    if not classifier_changed:
                        for kind in kinds:
                            db.execute("INSERT INTO stage_event_scoped(procurement_id,stage,scope,old_state,new_state,observed_at,law,kind) VALUES(?,?,?,?,?,?,?,?)",(r["id"],stage,scope,old_state,state,now,r["law"],kind))
                else:
                    db.execute("UPDATE stage_state_scoped SET last_seen=?,law=? WHERE procurement_id=? AND stage=? AND scope=?",(now,r["law"],r["id"],stage,scope))
        db.commit()
        counts=db.execute("SELECT stage,kind,count(DISTINCT procurement_id) FROM stage_event_scoped WHERE scope=? AND observed_at>=? AND kind IN ('ARRIVAL_OBSERVED','COMPLETION_OBSERVED') GROUP BY stage,kind",(scope,day+"T00:00:00",)).fetchall()
        first=db.execute("SELECT min(first_seen) FROM stage_state_scoped WHERE scope=?",(scope,)).fetchone()[0]
    result={stage:{"arrived_today":0,"completed_today":0} for stage in stage_counts}
    for stage,kind,count in counts:
        item=result.setdefault(stage,{"arrived_today":0,"completed_today":0})
        item["arrived_today" if kind=="ARRIVAL_OBSERVED" else "completed_today"]=int(count)
    return {"scope":scope,"snapshot_id":snapshot_id,"cohort_id":snapshot_id,"observation_id":observation_id,"observed_at":now,"member_count":len(ids),"stages":result,"stage_counts":stage_counts,"classifier_version":CLASSIFIER_VERSION},first


def _commercial_result():
    """Aggregate saved CURRENT read-model states; do not infer lifecycle or availability."""
    detail="""SELECT coalesce(o.commercial_state,'UNKNOWN'),
        CASE WHEN p.source_table LIKE '%44%' THEN 'LAW44'
             WHEN p.source_table LIKE '%223%' THEN 'LAW223' ELSE 'UNKNOWN' END,
        coalesce(o.opportunity_track,'UNKNOWN'),
        coalesce(nullif(upper(o.current_effective_medal),''),'UNKNOWN'),
        o.procurement_id, coalesce(o.commercial_category_code,'')
      FROM crm_procurement_category_opportunities o
      LEFT JOIN crm_procurements p ON p.id=o.procurement_id
      WHERE o.status='CURRENT'"""
    states={}
    total={"opportunities":0,"unique_crm_ids":set(),"unique_categories":set(),
           "by_law":{"LAW44":set(),"LAW223":set(),"UNKNOWN":set()},
           "medals":{k:set() for k in ("GOLD","SILVER","BRONZE","WOOD","UNKNOWN")}}
    for r in _psql("crm",detail,35):
        state,law,track,medal=r[0],r[1],r[2],r[3]
        pid=int(r[4]); category=r[5]
        item=states.setdefault(state,{"opportunities":0,"unique_crm_ids":set(),
            "by_law":{"LAW44":set(),"LAW223":set(),"UNKNOWN":set()},
            "by_track":{},"medals":{k:set() for k in ("GOLD","SILVER","BRONZE","WOOD","UNKNOWN")}})
        item["opportunities"]+=1; item["unique_crm_ids"].add(pid)
        item["by_law"].setdefault(law,set()).add(pid)
        item["by_track"].setdefault(track,set()).add(pid)
        item["medals"].setdefault(medal,set()).add(pid)
        total["opportunities"]+=1; total["unique_crm_ids"].add(pid)
        total["by_law"].setdefault(law,set()).add(pid)
        total["medals"].setdefault(medal,set()).add(pid)
        if category: total["unique_categories"].add(category)
    for item in states.values():
        item["unique_crm_ids"]=len(item["unique_crm_ids"])
        item["by_law"]={k:len(v) for k,v in item["by_law"].items()}
        item["by_track"]={k:len(v) for k,v in item["by_track"].items()}
        item["medals"]={k:len(v) for k,v in item["medals"].items()}
    return {"available":True,"source":"crm_procurement_category_opportunities WHERE status=CURRENT; persisted commercial_state only",
        "classification":"saved read-model state; not lifecycle or user-availability inference",
        "current_opportunities":total["opportunities"],"current_unique_crm_ids":len(total["unique_crm_ids"]),
        "current_unique_categories":len(total["unique_categories"]),
        "by_law":{k:len(v) for k,v in total["by_law"].items()},
        "medals":{k:len(v) for k,v in total["medals"].items()},
        "states":states,"user_availability":"UNVERIFIED: canonical user selection is not exposed by this kiosk collector",
        "daily_history":"UNKNOWN: authoritative first-publication event unavailable"}

def _commission_snapshot():
    q="""SELECT p.id,CASE WHEN p.source_table LIKE '%44%' THEN 'LAW44' WHEN p.source_table LIKE '%223%' THEN 'LAW223' ELSE 'UNKNOWN' END FROM crm_procurements p JOIN crm_procurement_scope_authority a ON a.procurement_id=p.id AND a.source_lifecycle='WAITING_SOURCE_OUTCOME' AND a.procurement_scope_type IN ('DESIGN_PROJECT','WORKS_WITH_EMBEDDED_PRODUCTS') AND p.crm_stage NOT IN ('razygranye','execution') AND p.award_status NOT IN ('awarded','cancelled')"""
    rows=_psql("crm",q,20); ids={int(x[0]):x[1] for x in rows}; now=datetime.now(TZ); day=now.date().isoformat()
    os.makedirs(os.path.dirname(EVENT_DB),exist_ok=True)
    with sqlite3.connect(EVENT_DB,timeout=3) as db:
        db.execute("CREATE TABLE IF NOT EXISTS commission_observation(procurement_id INTEGER PRIMARY KEY,law TEXT,state TEXT,first_seen TEXT,last_seen TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS commission_event(id INTEGER PRIMARY KEY,procurement_id INTEGER,law TEXT,kind TEXT,observed_at TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS commission_day(day TEXT PRIMARY KEY,observed_at TEXT,opening_count INTEGER,opening_44 INTEGER,opening_223 INTEGER)")
        db.execute("CREATE TABLE IF NOT EXISTS commission_scope_meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),scope_version TEXT,rebased_day TEXT)")
        scope_version="object_scope_authority_v2"
        scope_row=db.execute("SELECT scope_version,rebased_day FROM commission_scope_meta WHERE singleton=1").fetchone()
        scope_changed=scope_row is None or scope_row[0]!=scope_version
        if scope_changed:
            db.execute("INSERT INTO commission_scope_meta VALUES(1,?,?) ON CONFLICT(singleton) DO UPDATE SET scope_version=excluded.scope_version,rebased_day=excluded.rebased_day",(scope_version,day))
        rebased_today=scope_changed or bool(scope_row and scope_row[1]==day)
        opening=db.execute("SELECT opening_count,opening_44,opening_223,observed_at FROM commission_day WHERE day=?",(day,)).fetchone()
        first_snapshot=opening is None
        if first_snapshot:
            c44=sum(1 for v in ids.values() if v=="LAW44"); c223=sum(1 for v in ids.values() if v=="LAW223")
            db.execute("INSERT INTO commission_day VALUES(?,?,?,?,?)",(day,now.isoformat(timespec="seconds"),len(ids),c44,c223)); opening=(len(ids),c44,c223,now.isoformat(timespec="seconds"))
        for pid,law in ids.items():
            old=db.execute("SELECT state FROM commission_observation WHERE procurement_id=?",(pid,)).fetchone()
            if old is None:
                kind="BASELINE" if first_snapshot or scope_changed else "ENTERED_BUFFER"
                db.execute("INSERT INTO commission_observation VALUES(?,?,?,?,?)",(pid,law,"WAITING",now.isoformat(),now.isoformat())); db.execute("INSERT INTO commission_event(procurement_id,law,kind,observed_at) VALUES(?,?,?,?)",(pid,law,kind,now.isoformat()))
            else:
                if old[0]!="WAITING" and not scope_changed: db.execute("INSERT INTO commission_event(procurement_id,law,kind,observed_at) VALUES(?,?,?,?)",(pid,law,"REENTERED_BUFFER",now.isoformat()))
                db.execute("UPDATE commission_observation SET law=?,state='WAITING',last_seen=? WHERE procurement_id=?",(law,now.isoformat(),pid))
        previous={int(x[0]):x[1] for x in db.execute("SELECT procurement_id,law FROM commission_observation WHERE state='WAITING'").fetchall()}
        for pid,law in previous.items():
            if pid not in ids:
                db.execute("UPDATE commission_observation SET state='LEFT',last_seen=? WHERE procurement_id=?",(now.isoformat(),pid))
                if not scope_changed: db.execute("INSERT INTO commission_event(procurement_id,law,kind,observed_at) VALUES(?,?,?,?)",(pid,law,"LEFT_BUFFER",now.isoformat()))
        db.commit()
        today_events=db.execute("SELECT kind,law,count(DISTINCT procurement_id) FROM commission_event WHERE observed_at>=? GROUP BY kind,law",(day+"T00:00:00",)).fetchall()
    try: opening_time=datetime.fromisoformat(opening[3]); opening_valid=opening_time.date()==now.date() and opening_time.time().hour==0 and opening_time.time().minute<5
    except Exception: opening_valid=False
    return {"available":True,"source":"WAITING_SOURCE_OUTCOME + authoritative object/project scope; excludes direct supply, awarded and cancelled","waiting_now":len(ids),"by_law":{"LAW44":sum(1 for v in ids.values() if v=="LAW44"),"LAW223":sum(1 for v in ids.values() if v=="LAW223")},"opening_balance":opening[0] if opening_valid else None,"opening_by_law":{"LAW44":opening[1] if opening_valid else None,"LAW223":opening[2] if opening_valid else None},"opening_observed_at":opening[3],"opening_valid":opening_valid,"daily":{"entered":None if first_snapshot or rebased_today else sum(int(x[2]) for x in today_events if x[0]=="ENTERED_BUFFER"),"exited":None if first_snapshot or rebased_today else sum(int(x[2]) for x in today_events if x[0]=="LEFT_BUFFER"),"transferred":None,"excluded":None,"awarded":None,"cancelled":None,"history":"UNKNOWN after scope baseline refresh" if rebased_today else "UNKNOWN before monitor activation"},"daily_observed_events":[{"kind":x[0],"law":x[1],"count":int(x[2])} for x in today_events]}

def _storage_inventory():
    """Exact counts by source unit; these are cumulative technical counts, not a sum of procurements."""
    out={"available":True,"captured_at":datetime.now(TZ).isoformat(timespec="seconds"),"sources":{}}
    specs=[
      ("admission","crm","SELECT coalesce(admission_state,'UNKNOWN'),count(*),count(DISTINCT procurement_id) FROM crm_procurement_scope_authority GROUP BY 1"),
      ("document_queue","document_intelligence","SELECT status,count(*),count(DISTINCT procurement_id) FROM document_processing_queue GROUP BY status"),
      ("parse_results","document_intelligence","SELECT status,count(*),count(DISTINCT procurement_id) FROM document_processing_results GROUP BY status"),
      ("estimate_rows","document_intelligence","SELECT 'ALL',count(*),count(DISTINCT procurement_id) FROM structured_estimate_rows"),
      ("confirmed_category_facts","document_intelligence","SELECT 'ALL',count(*),count(DISTINCT procurement_id) FROM confirmed_category_facts"),
      ("category_jobs","document_intelligence","SELECT status,count(*),count(DISTINCT procurement_id) FROM post_parse_category_jobs GROUP BY status"),
      ("category_search_completed","document_intelligence","SELECT 'COMPLETED',count(*),count(DISTINCT procurement_id) FROM post_parse_category_jobs WHERE upper(status) IN ('COMPLETED','SUCCESS','DONE')"),
      ("normalization","document_intelligence","SELECT status,count(*),count(DISTINCT procurement_id) FROM estimate_row_normalization_procurements GROUP BY status"),
      ("opportunities","crm","SELECT status||'/'||coalesce(commercial_state,'UNKNOWN'),count(*),count(DISTINCT procurement_id) FROM crm_procurement_category_opportunities GROUP BY 1"),
      ("commercial_projection","crm","SELECT 'CURRENT',count(*),count(DISTINCT procurement_id) FROM crm_procurement_category_opportunities WHERE status='CURRENT'"),
      ("primary_v2","crm","SELECT coalesce(status,'UNKNOWN'),count(*),count(DISTINCT procurement_id) FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2' GROUP BY 1"),
      ("canonical_cards","crm","SELECT coalesce(research_state,'UNKNOWN'),count(*),count(DISTINCT procurement_id) FROM crm_v3_canonical_procurement_cards GROUP BY 1")]
    for key,db,sql in specs:
        try:
            out["sources"][key]=[{"state":r[0],"rows":int(r[1]),"unique_crm_ids":int(r[2])} for r in _psql(db,sql,35)]
        except Exception as exc:
            out["sources"][key]={"available":False,"error":type(exc).__name__}
    try:
        rows=_psql("crm","SELECT CASE WHEN source_table LIKE '%44%' THEN '44-ФЗ' WHEN source_table LIKE '%223%' THEN '223-ФЗ' ELSE 'UNKNOWN' END,source_table,count(*),count(DISTINCT id) FROM crm_procurements GROUP BY 1,2 ORDER BY 1,2",20)
        laws={"44-ФЗ":0,"223-ФЗ":0,"UNKNOWN":0}; physical=[]
        for law,source,n,unique in rows:
            laws[law]=laws.get(law,0)+int(unique)
            physical.append({"law":law,"source_table":source,"rows":int(n),"unique_crm_ids":int(unique)})
        out["crm"]={"total":sum(laws.values()),"by_law":laws,"physical_sources":physical,"unit":"unique CRM ID"}
    except Exception as exc:
        out["crm"]={"available":False,"error":type(exc).__name__}
    return out

def _accumulated_stage_counts(inventory):
    """Unique-CRM-ID evidence from each stage's own persisted source."""
    sources=(inventory or {}).get("sources",{})
    def unique(source,state=None):
        rows=sources.get(source)
        if not isinstance(rows,list): return None
        return sum(int(r.get("unique_crm_ids") or 0) for r in rows if state is None or str(r.get("state","UNKNOWN")).upper()==state)
    admission=sources.get("admission")
    return {
      "sync":(inventory or {}).get("crm",{}).get("total"),
      "admission":sum(int(r.get("unique_crm_ids") or 0) for r in admission if str(r.get("state","UNKNOWN")).upper() in ("ELIGIBLE","ADMITTED","PASS","ALLOW")) if isinstance(admission,list) else None,
      "primary":unique("primary_v2","SUCCESS"),
      "download":unique("document_queue","COMPLETED"),
      "parse":unique("parse_results","COMPLETED"),
      # Only completed category-job records count; category facts/opportunities do not.
      "category":unique("category_search_completed","COMPLETED"),
      "normalization":unique("normalization","COMPLETED"),
      # Stage 8 is the CURRENT commercial projection, not user availability.
      "crm":unique("commercial_projection","CURRENT"),
    }


def _parse_stage_state(queue_state, parsed_rows, generation="", documents_ready_for_parsing=False):
    if parsed_rows > 0: return "DONE"
    if queue_state in ("COMPLETED","SUCCESS") and generation=="S13_V2_DOWNLOAD_ONLY" and documents_ready_for_parsing: return "WAITING"
    if queue_state in ("COMPLETED","SUCCESS","FAILED"): return "ERROR"
    if queue_state in ("PROCESSING","RUNNING"): return "RUNNING"
    return "NOT_RECEIVED"


def _merge_stage_records(*collections):
    """Merge observed worksets by CRM ID; newer collections replace earlier state."""
    merged={}
    for records in collections:
        for record in records or ():
            merged[int(record["id"])]=record
    return [merged[key] for key in sorted(merged)]

def collect_metrics(force=False):
    if not force and _CACHE["data"] is not None and time.monotonic()-_CACHE["at"]<300: return _CACHE["data"]
    try:
        rows=_psql("crm",CRM_SQL,20)
        ids=[int(r[0]) for r in rows]
        docs={}
        if ids:
            drows=_psql("document_intelligence",DOC_SQL.replace("IDS",",".join(map(str,ids))),18)
            for x in drows:
                docs[int(x[0])] = {"queue":x[1].upper(),"attempts":int(x[2] or 0),"queue_updated":x[3],"started":x[4],"worker":x[5],"lease":x[6],"heartbeat":x[7],"rows":int(x[8] or 0),"normalization":x[9].upper(),"coverage":x[10].lower() in ("true","t","1"),"normalization_updated":x[11],"generation":x[12],"documents_ready_for_parsing":x[13].lower() in ("true","t","1")}
        counts={}
        stage_records=[]
        for r in rows:
            pid=int(r[0]); law={"LAW44":"44-ФЗ","LAW223":"223-ФЗ"}.get(r[1],"UNKNOWN"); d=docs.get(pid,{})
            quality=r[9].upper(); primary="INVALID" if quality=="INVALID" else r[7].upper(); queue=d.get("queue","")
            current=int(r[11] or 0); active=int(r[12] or 0)
            admitted=r[3]=="BUSINESS_RESEARCH_ADMISSION_V2" and r[2].upper() in ("ELIGIBLE","ADMITTED","PASS","ALLOW")
            pstate=primary if primary in ("SUCCESS","COMPLETED","RUNNING","PROCESSING","FAILED","INVALID") else ("WAITING" if admitted else "NOT_RECEIVED")
            qstate=queue or "NOT_RECEIVED"
            live_lease=bool(d.get("lease")) and d.get("lease") > datetime.now(TZ).isoformat()
            fresh_hb=bool(d.get("heartbeat")) and d.get("heartbeat") > (datetime.now(TZ)-__import__("datetime").timedelta(minutes=5)).isoformat()
            if qstate=="PROCESSING" and not (live_lease or fresh_hb): qstate="STALE"
            parse_state=_parse_stage_state(qstate,d.get("rows",0),d.get("generation",""),d.get("documents_ready_for_parsing",False))
            cat_state="DONE" if current else ("NOT_RECEIVED" if not d.get("rows",0) else "DISABLED")
            norm=d.get("normalization","")
            norm_state=norm if norm else ("NOT_RECEIVED" if not d.get("rows",0) else "DISABLED")
            crm_state="ACTIVE" if active else ("NOT_RECEIVED" if not current else "WAITING")
            rdict={"id":pid,"law":law,"stages":{
              "sync":"PRESENT","admission":r[2].upper() if r[3]=="BUSINESS_RESEARCH_ADMISSION_V2" else "UNKNOWN",
              "primary":pstate,"download":qstate,"parse":parse_state,
              "category":cat_state,"normalization":norm_state,"crm":crm_state}}
            rdict["document"]=d; stage_records.append(rdict)
            for name,state in rdict["stages"].items():
                counts.setdefault(name,{"passed":0,"working":0,"waiting":0,"error":0,"excluded":0,"laws":{"44-ФЗ":0,"223-ФЗ":0,"UNKNOWN":0},"passed_laws":{"44-ФЗ":0,"223-ФЗ":0,"UNKNOWN":0}})
                z=counts[name]
                if state in ("SUCCESS","COMPLETED","DONE","PRESENT","ELIGIBLE","ACTIVE","NO_DOCUMENT_RESEARCH"): z["passed"]+=1
                elif state in ("RUNNING","PROCESSING","IN_PROGRESS"): z["working"]+=1
                elif state in ("FAILED","ERROR","INVALID","STALE"): z["error"]+=1
                elif state in ("OUT_OF_PROFILE","REJECTED","EXCLUDED"): z["excluded"]+=1
                elif state=="WAITING": z["waiting"]+=1
                elif state in ("NOT_RECEIVED","DISABLED","UNKNOWN"): z.setdefault(state.lower(),0); z[state.lower()]+=1
                z["laws"][law if law in z["laws"] else "UNKNOWN"]+=1
                if state in ("SUCCESS","COMPLETED","DONE","PRESENT","ELIGIBLE","ACTIVE","NO_DOCUMENT_RESEARCH"): z["passed_laws"][law if law in z["passed_laws"] else "UNKNOWN"]+=1
        cohort_events,first=_event_journal(stage_records,"today_cohort")
        events={"stages":cohort_events["stages"],"cohort":cohort_events,"workset":None,"history_from":first}
        medal={}; gate={}; laws={"44-ФЗ":0,"223-ФЗ":0,"UNKNOWN":0}; waiting=working=errors=0; retries=0
        for r in rows:
            law={"LAW44":"44-ФЗ","LAW223":"223-ФЗ"}.get(r[1],"UNKNOWN"); laws[law if law in laws else "UNKNOWN"]+=1
            if r[8]: medal[r[8].upper()]=medal.get(r[8].upper(),0)+1
            if r[9]: gate[r[9].upper()]=gate.get(r[9].upper(),0)+1
            d=docs.get(int(r[0]),{}); retries+=max(0,d.get("attempts",0)-1)
            if r[9].upper()=="INVALID": errors+=1
            elif r[7].upper() in ("SUCCESS","COMPLETED"): pass
            elif r[7].upper() in ("RUNNING","PROCESSING"): working+=1
            elif r[7].upper() in ("FAILED","INVALID"): errors+=1
            else: waiting+=1
        data={"available":True,"captured_at":datetime.now(TZ).isoformat(timespec="seconds"),"source":"crm_procurements distinct canonical CRM IDs created today; current status snapshot","cohort":{"date":datetime.now(TZ).date().isoformat(),"unique":len(rows),"laws":laws},"stages":counts,"primary":{"medals":medal,"quality_gate":gate,"review":gate.get("REVIEW",0),"working":working,"waiting":waiting,"errors":errors,"retries":retries,"done":len(rows)-working-waiting-errors},"events":{"stages":events,"history_from":first,"cohort_snapshot_id":datetime.now(TZ).date().strftime("%Y%m%d")+"-"+__import__("hashlib").sha256(",".join(map(str,sorted(ids))).encode()).hexdigest()[:16],"older_history":"UNKNOWN_BEFORE_MONITOR_ACTIVATION"},"records":rows,"documents":docs}
        try:
            with sqlite3.connect("file:/var/lib/crm-system-health/history.sqlite3?mode=ro",uri=True,timeout=2) as hdb:
                hdb.row_factory=sqlite3.Row
                points=hdb.execute("SELECT ts,value AS cpu_pct FROM metric_samples WHERE host_id='S13' AND metric='cpu_pct' AND ts>=strftime('%s','now')-900 ORDER BY ts").fetchall()
                data["cpu_history"]={"points":[[float(x["ts"]),float(x["cpu_pct"])] for x in points],"coverage_sec":max(0,int(time.time()-points[0]["ts"])) if points else 0,"source":"existing crm-system-health-collector history.sqlite3"}
        except Exception:
            data["cpu_history"]={"points":[],"coverage_sec":0,"available":False}
        try:
            data["storage_inventory"] = _storage_inventory()
        except Exception as e:
            data["storage_inventory"] = {"available":False,"error":type(e).__name__}
        inv=data.get("storage_inventory",{}); src=inv.get("sources",{})
        def _unique(source,state=None):
            vals=src.get(source,[])
            return sum(int(x.get("unique_crm_ids") or 0) for x in vals if state is None or x.get("state")==state) if isinstance(vals,list) else None
        data["stage_accumulated"]=_accumulated_stage_counts(inv)
        data["stage_accumulated_meta"]={
          "unit":"unique CRM ID; technical evidence, not commercial availability",
          "category":{"source":"post_parse_category_jobs terminal states","unit":"unique CRM ID","available":True},
          "crm":{"source":"crm_procurement_category_opportunities WHERE status=CURRENT","unit":"unique CRM ID with current projection; user availability is separate","available":True}
        }
        try:
            data["documents_global"]={}
            qsql="SELECT '__ACTIVE_TOTAL__',count(1),count(DISTINCT procurement_id),count(1) FILTER(WHERE lease_expires_at>now()),count(1) FILTER(WHERE heartbeat_at>now()-interval '5 minutes') FROM document_processing_queue WHERE upper(status) IN ('PENDING','QUEUED','RETRY','RUNNING','PROCESSING','IN_PROGRESS') UNION ALL SELECT upper(status),count(1),count(DISTINCT procurement_id),count(1) FILTER(WHERE lease_expires_at>now()),count(1) FILTER(WHERE heartbeat_at>now()-interval '5 minutes') FROM document_processing_queue GROUP BY upper(status)"
            for x in _psql("document_intelligence",qsql,10):
                data["documents_global"][x[0].upper()]={"jobs":int(x[1]),"procurements":int(x[2]),"valid_lease":int(x[3]),"fresh_heartbeat":int(x[4])}
            daily_sql="""WITH bounds AS (SELECT date_trunc('day',now() AT TIME ZONE 'Europe/Moscow') AT TIME ZONE 'Europe/Moscow' AS start_at)
            SELECT 'created',count(*),count(DISTINCT procurement_id) FROM document_processing_queue,bounds WHERE created_at>=start_at AND created_at<start_at+interval '1 day'
            UNION ALL SELECT 'completed',count(*),count(DISTINCT procurement_id) FROM document_processing_queue,bounds WHERE completed_at>=start_at AND completed_at<start_at+interval '1 day' AND upper(status) IN ('COMPLETED','SUCCESS')"""
            daily={x[0]:{"jobs":int(x[1]),"procurements":int(x[2])} for x in _psql("document_intelligence",daily_sql,10)}
            data["documents_global"]["today"]={"created":daily.get("created",{"jobs":0,"procurements":0}),"completed":daily.get("completed",{"jobs":0,"procurements":0}),"scope":"all pipeline generations; Europe/Moscow calendar day; includes every pipeline_generation"}
            generation_sql="SELECT coalesce(pipeline_generation,'UNKNOWN'),upper(status),count(*),count(DISTINCT procurement_id) FROM document_processing_queue GROUP BY pipeline_generation,upper(status) ORDER BY pipeline_generation,upper(status)"
            data["documents_global"]["by_generation"]={}
            for x in _psql("document_intelligence",generation_sql,10):
                data["documents_global"]["by_generation"].setdefault(x[0],{})[x[1]]={"jobs":int(x[2]),"procurements":int(x[3])}
            archive_metric_sql="""SELECT coalesce(pipeline_generation,'UNKNOWN'),
                count(*) FILTER (WHERE category_context->'download_metrics' ? 'source_downloaded_documents'),
                sum((category_context->'download_metrics'->>'source_downloaded_documents')::bigint) FILTER (WHERE category_context->'download_metrics' ? 'source_downloaded_documents'),
                sum((category_context->'download_metrics'->>'archives')::bigint) FILTER (WHERE category_context->'download_metrics' ? 'archives'),
                sum((category_context->'download_metrics'->>'unique_nested_files')::bigint) FILTER (WHERE category_context->'download_metrics' ? 'unique_nested_files'),
                sum((category_context->'download_metrics'->>'repeated_nested_files')::bigint) FILTER (WHERE category_context->'download_metrics' ? 'repeated_nested_files'),
                sum((category_context->'download_metrics'->>'documents_ready_for_parsing')::bigint) FILTER (WHERE category_context->'download_metrics' ? 'documents_ready_for_parsing')
                FROM document_processing_queue WHERE upper(status)='COMPLETED' GROUP BY pipeline_generation"""
            data["documents_global"]["download_file_metrics"]={}
            for x in _psql("document_intelligence",archive_metric_sql,10):
                data["documents_global"]["download_file_metrics"][x[0]]={
                    "jobs_with_metrics":int(x[1] or 0), "source_downloaded_documents":int(x[2] or 0),
                    "archives":int(x[3] or 0), "unique_nested_files":int(x[4] or 0),
                    "repeated_nested_files":int(x[5] or 0), "documents_ready_for_parsing":int(x[6] or 0)}
        except Exception:
            data["documents_global"]={"available":False}
        try:
            data["category"]={"medals":{},"opportunities":0,"unique_objects":0,"categories":0,"expected_value":None}
            if ids:
                csql="SELECT coalesce(current_effective_medal,'UNKNOWN'),count(1),count(DISTINCT procurement_id),count(DISTINCT commercial_category_code),sum(expected_category_value) FROM crm_procurement_category_opportunities WHERE status='CURRENT' AND commercial_state='ACTIVE' AND procurement_id=ANY(ARRAY["+",".join(map(str,ids))+"]::bigint[]) GROUP BY 1"
                for x in _psql("crm",csql,10):
                    medal_name=x[0].upper();data["category"]["medals"][medal_name]=int(x[1]);data["category"]["opportunities"]+=int(x[1]);data["category"]["unique_objects"]+=int(x[2]);data["category"]["categories"]+=int(x[3]);data["category"]["expected_value"]=(data["category"]["expected_value"] or 0)+float(x[4] or 0)
                data["category"]["expected_value"]=None
        except Exception:
            data["category"]={"available":False}
        try:
            data["s7"]={"status":"UNKNOWN","time":None,"new_unique":None,"updated_unique":None}
            jr=_psql("crm", "SELECT status,finished_at::text,processed_count,updated_count FROM crm_sync_jobs WHERE lower(status)='ok' AND finished_at IS NOT NULL ORDER BY finished_at DESC LIMIT 1",8)
            if jr: data["s7"].update({"status":jr[0][0],"time":jr[0][1],"new_unique":None,"updated_unique":None})
        except Exception:
            pass
        # Lifecycle events are not available with reliable history and object/project scope.
        data["commission_buffer"]={"available":False,"reason":"UNKNOWN: scoped object/project lifecycle event history is unavailable","daily":{"entered":None,"awarded":None,"cancelled":None,"transferred":None,"repeat_qualification":None},"opening_balance":None,"waiting_now":None,"by_law":{"44-ФЗ":None,"223-ФЗ":None}}
        try:
            data["recovery_backlog"] = _recovery_backlog() if _recovery_backlog else {"available":False,"reason":"recovery backlog module unavailable"}
            if _recovery_backlog:
                manifest_records=_recovery_backlog_module.stage_member_records() if _recovery_backlog_module else []
                workset_records=_merge_stage_records(manifest_records,stage_records)
                workset_events,workset_first=_event_journal(workset_records,"recovery_workset")
                events["workset"]=workset_events
                events["history_from"]=min((x for x in (first,workset_first) if x),default=None)
                data["events"]=events
        except Exception as e:
            data["recovery_backlog"] = {"available":False,"error":type(e).__name__}
        try:
            data["commercial_product"] = _commercial_result()
        except Exception as e:
            data["commercial_product"] = {"available":False,"error":type(e).__name__}
        try:
            data["commission_buffer"] = _commission_snapshot()
        except Exception as e:
            data["commission_buffer"] = {"available":False,"error":type(e).__name__,"waiting_now":None,"opening_balance":None}
        _CACHE.update({"at":time.monotonic(),"data":data}); return data
    except Exception as e:
        return {"available":False,"error":type(e).__name__}
