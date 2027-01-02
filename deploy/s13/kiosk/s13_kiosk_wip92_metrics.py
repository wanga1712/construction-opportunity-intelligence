"""Read-only WIP-9.2.1 kiosk pipeline metrics with a durable observed-transition journal."""
from __future__ import annotations
import json, os, sqlite3, subprocess, time
from datetime import datetime, time as dt_time, timedelta
from zoneinfo import ZoneInfo

_CACHE = {"at": 0, "data": None, "msk_date": None}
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

def _primary_stage_states():
    """Use the deployed PRIMARY selector and exact assessment cache contract."""
    code = r'''
from dotenv import load_dotenv
load_dotenv('/opt/CRM_Streamlit/.env')
import psycopg2
from src.services.crm_db_runtime import require_crm_db_connect_kwargs
from src.services.primary_qualification_v2.input_loader import candidates
from src.services.primary_qualification_v2.projection import canonical_fingerprint
from src.services.primary_qualification_v2.store import AssessmentStore, effective_primary_result
c = psycopg2.connect(**require_crm_db_connect_kwargs())
c.set_session(readonly=True, autocommit=False)
store = AssessmentStore(c)
candidate_rows = list(candidates(c))
candidate_ids = sorted({int(row['id']) for row in candidate_rows})
states = {}
medals = {}
if candidate_ids:
    with c.cursor() as cur:
        cur.execute("""SELECT DISTINCT ON (procurement_id) procurement_id,
              upper(coalesce(normalized_result->>'original_medal',''))
            FROM procurement_ai_assessments
            WHERE procurement_id = ANY(%s)
              AND normalized_result->>'scope'='primary_qualification.v2'
              AND normalized_result->>'accepted'='true' AND upper(status)='SUCCESS'
            ORDER BY procurement_id,assessment_version DESC,id DESC""", (candidate_ids,))
        for pid, medal in cur.fetchall():
            if medal:
                medals[int(pid)] = medal
for row in candidate_rows:
    pid = int(row['id'])
    fingerprint = canonical_fingerprint(row)
    exists = store.exists(pid, fingerprint)
    if not exists:
        states[pid] = 'WAITING'
        medals.pop(pid, None)
        continue
    result = effective_primary_result(c, pid)
    if result is not None:
        states[pid] = 'DONE'
        continue
    with c.cursor() as cur:
        cur.execute("""SELECT upper(status) FROM procurement_ai_assessments
            WHERE procurement_id=%s AND input_fingerprint=%s
              AND normalized_result->>'scope'='primary_qualification.v2'
            ORDER BY assessment_version DESC,id DESC LIMIT 1""", (pid, fingerprint))
        found = cur.fetchone()
    status = found[0] if found else ''
    states[pid] = {'PENDING':'RUNNING','FAILED':'ERROR','SUCCESS':'EXCLUDED'}.get(status,'ERROR')
for pid,state in sorted(states.items()):
    print(f'{pid}|{state}|{medals.get(pid, "")}')
c.rollback()
c.close()
'''
    p = subprocess.run(
        ["runuser","-u","sergey","--","/opt/CRM_Streamlit/.venv313/bin/python","-c",code],
        cwd="/opt/CRM_Streamlit",capture_output=True,text=True,timeout=45,check=True)
    states={}; medals={}
    for line in p.stdout.splitlines():
        parts=line.split("|",2)
        if len(parts)>=2 and parts[0].isdigit():
            pid=int(parts[0]); states[pid]=parts[1].upper()
            if len(parts)==3 and parts[2].upper() in ('GOLD','SILVER','BRONZE','WOOD'):
                medals[pid]=parts[2].upper()
    return states,medals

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
        had_scope_snapshot=db.execute("SELECT 1 FROM stage_observation_snapshot WHERE scope=? LIMIT 1",(scope,)).fetchone() is not None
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
                    # The first snapshot is the explicit initial residual. Later unseen IDs are observed arrivals.
                    if had_scope_snapshot and not classifier_changed:
                        arrival,_=_event_kind("NOT_RECEIVED",state)
                        if arrival:
                            db.execute("INSERT INTO stage_event_scoped(procurement_id,stage,scope,old_state,new_state,observed_at,law,kind) VALUES(?,?,?,?,?,?,?,?)",(r["id"],stage,scope,"NOT_RECEIVED",state,now,r["law"],"ARRIVAL_OBSERVED"))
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
        baseline=db.execute("SELECT member_count,observed_at,stage_counts_json FROM stage_observation_snapshot WHERE scope=? ORDER BY observed_at,observation_id LIMIT 1",(scope,)).fetchone()
        cumulative_arrivals={stage:int(count) for stage,count in db.execute("SELECT stage,count(DISTINCT procurement_id) FROM stage_event_scoped WHERE scope=? AND kind='ARRIVAL_OBSERVED' GROUP BY stage",(scope,)).fetchall()}
    result={stage:{"arrived_today":0,"completed_today":0} for stage in stage_counts}
    for stage,kind,count in counts:
        item=result.setdefault(stage,{"arrived_today":0,"completed_today":0})
        item["arrived_today" if kind=="ARRIVAL_OBSERVED" else "completed_today"]=int(count)
    try: baseline_counts=json.loads(baseline[2]) if baseline else None
    except (TypeError,ValueError): baseline_counts=None
    return {"scope":scope,"snapshot_id":snapshot_id,"cohort_id":snapshot_id,"observation_id":observation_id,"observed_at":now,"member_count":len(ids),"initial_residual":int(baseline[0]) if baseline else None,"initial_residual_at":baseline[1] if baseline else None,"initial_stage_counts":baseline_counts,"subsequent_arrivals":cumulative_arrivals,"stages":result,"stage_counts":stage_counts,"classifier_version":CLASSIFIER_VERSION},first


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


def _prior_main_pipeline_states():
    """Return only IDs already observed in this standard pipeline scope."""
    prior={}
    try:
        with sqlite3.connect(f"file:{EVENT_DB}?mode=ro",uri=True,timeout=2) as db:
            rows=db.execute("SELECT procurement_id,stage,state,law FROM stage_state_scoped WHERE scope='main_pipeline'").fetchall()
        for pid,stage,state,law in rows:
            item=prior.setdefault(int(pid),{"law":law,"stages":{}})
            item["stages"][stage]=str(state).upper()
    except sqlite3.Error:
        pass
    return prior

def _recovery_ids():
    """Keep the explicitly deferred historical recovery cohort out of the main pipeline."""
    if not _recovery_backlog_module:
        raise RuntimeError("RECOVERY-01 membership source unavailable; refusing an unbounded main workset")
    try:
        return {int(row["id"]) for row in _recovery_backlog_module.stage_member_records()}
    except Exception as exc:
        raise RuntimeError("RECOVERY-01 membership could not be excluded") from exc

def _main_pipeline_baseline():
    """Return the durable launch observation for the main workset, if present."""
    try:
        with sqlite3.connect(EVENT_DB, timeout=3) as db:
            row=db.execute(
                "SELECT min(observed_at) FROM stage_observation_snapshot WHERE scope='main_pipeline'"
            ).fetchone()
        return row[0] if row and row[0] else None
    except sqlite3.Error:
        return None

def _post_baseline_sync_ids(baseline):
    """New CRM rows created by S7-to-S13 sync after the main-workset baseline.

    crm_created_at is assigned by the existing CRM insert path. Admission is
    intentionally absent here: every new synchronized procurement joins stage 1.
    """
    if not baseline:
        return set()
    safe_baseline=str(baseline).replace("'","''")
    rows=_psql("crm",f"SELECT id FROM crm_procurements WHERE crm_created_at > '{safe_baseline}'::timestamptz",20)
    return {int(row[0]) for row in rows if row and str(row[0]).isdigit()}

def _pipeline_records(existing_ids=(),include_selector=True):
    """Build the cumulative first-four-stage set from canonical CRM IDs and runtime evidence only."""
    prior=_prior_main_pipeline_states()
    if include_selector:
        selector_states,selector_medals=_primary_stage_states()
    else:
        selector_states,selector_medals={},{}
    accepted_rows=_psql("crm",r"""
      WITH latest AS (
        SELECT DISTINCT ON(procurement_id) procurement_id,upper(status) status,normalized_result
        FROM procurement_ai_assessments
        WHERE normalized_result->>'scope'='primary_qualification.v2'
        ORDER BY procurement_id,started_at DESC,assessment_version DESC,id DESC
      )
      SELECT procurement_id,coalesce(normalized_result->>'original_medal','')
      FROM latest WHERE status='SUCCESS' AND normalized_result->>'accepted'='true'
    """,20)
    accepted_medals={int(r[0]):r[1].upper() for r in accepted_rows if r[1].upper() in ('GOLD','SILVER','BRONZE','WOOD')}
    accepted_ids=set(accepted_medals)
    cumulative_rows=_psql("crm",r"""
      SELECT DISTINCT procurement_id, 'accepted'
      FROM procurement_ai_assessments
      WHERE normalized_result->>'scope'='primary_qualification.v2'
        AND upper(status)='SUCCESS' AND normalized_result->>'accepted'='true'
    """,20)
    accepted_history_ids={int(r[0]) for r in cumulative_rows if r[0].isdigit()}
    accepted_history_count=len(accepted_history_ids - _recovery_ids())
    prior_ids=set(prior)
    extra_ids={int(x) for x in existing_ids if str(x).isdigit()}
    recovery=_recovery_ids()
    sync_arrival_ids=_post_baseline_sync_ids(_main_pipeline_baseline())
    pipeline_ids=(accepted_ids|set(selector_states)|prior_ids|extra_ids|sync_arrival_ids)-recovery
    if not pipeline_ids:
        return [],accepted_medals,accepted_history_count
    id_list=','.join(str(x) for x in sorted(pipeline_ids))
    base_rows=_psql('crm',f"""
      SELECT p.id,CASE WHEN p.source_table LIKE '%44%' THEN 'LAW44' WHEN p.source_table LIKE '%223%' THEN 'LAW223' ELSE 'UNKNOWN' END,
             upper(coalesce(a.admission_state,'UNKNOWN')),coalesce(a.admission_policy_version,'')
      FROM crm_procurements p LEFT JOIN crm_procurement_scope_authority a ON a.procurement_id=p.id
      WHERE p.id=ANY(ARRAY[{id_list}]::bigint[])
    """,20)
    base={int(r[0]):(r[1],r[2].upper(),r[3]) for r in base_rows}
    queue_rows=_psql('document_intelligence',f"""
      SELECT DISTINCT ON(procurement_id) procurement_id,upper(status),
             lower(coalesce(category_context->>'documents_ready_for_parsing','false')) IN ('true','t','1'),
             coalesce(lease_expires_at>now() AND heartbeat_at>now()-interval '5 minutes',false)
      FROM document_processing_queue
      WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY'
        AND procurement_id=ANY(ARRAY[{id_list}]::bigint[])
      ORDER BY procurement_id,coalesce(completed_at,started_at,created_at) DESC,id DESC
    """,20)
    queue={int(r[0]):(r[1].upper(),str(r[2]).lower() in ('true','t','1'),str(r[3]).lower() in ('true','t','1')) for r in queue_rows}
    latest_assessment_rows=_psql('crm',f"""
      WITH latest AS (
        SELECT DISTINCT ON(procurement_id) procurement_id,upper(status) status,normalized_result
        FROM procurement_ai_assessments
        WHERE normalized_result->>'scope'='primary_qualification.v2'
          AND procurement_id=ANY(ARRAY[{id_list}]::bigint[])
        ORDER BY procurement_id,started_at DESC,assessment_version DESC,id DESC
      ) SELECT procurement_id,status,coalesce(normalized_result->>'accepted','false'),coalesce(normalized_result->>'original_medal','') FROM latest
    """,20)
    latest_assessment={int(r[0]):(r[1].upper(),r[2].lower()=='true',r[3].upper()) for r in latest_assessment_rows}
    records=[]
    for pid in sorted(pipeline_ids):
        law,admission,policy=base.get(pid,(prior.get(pid,{}).get('law','UNKNOWN'),'UNKNOWN',''))
        admission=admission if policy=='BUSINESS_RESEARCH_ADMISSION_V2' else (admission if admission in ('HOLD','EXCLUDED','REJECTED') else 'UNKNOWN')
        old=prior.get(pid,{}).get('stages',{})
        a=latest_assessment.get(pid)
        if pid in selector_states:
            primary_state=selector_states[pid]
        elif a and a[0]=='SUCCESS' and a[1]:
            primary_state='DONE'
        elif a and a[0] in ('PENDING','QUEUED','RUNNING','PROCESSING','IN_PROGRESS'):
            primary_state='RUNNING' if a[0] in ('RUNNING','PROCESSING','IN_PROGRESS') else 'WAITING'
        elif a and a[0] in ('FAILED','ERROR','INVALID'):
            primary_state='ERROR'
        elif admission in ('HOLD','EXCLUDED','REJECTED'):
            primary_state='EXCLUDED'
        else:
            primary_state=old.get('primary','WAITING')
        if pid in queue:
            status,ready,valid_lease=queue[pid]
            if status in ('COMPLETED','SUCCESS'): download_state='DONE' if ready else 'ERROR'
            elif status in ('PROCESSING','RUNNING','IN_PROGRESS'): download_state='RUNNING' if valid_lease else 'ERROR'
            elif status in ('FAILED','ERROR','INVALID'): download_state='ERROR'
            elif status in ('NO_LINKS','SKIPPED_NOT_TARGET','EXCLUDED','REJECTED'): download_state='EXCLUDED'
            else: download_state='WAITING'
        elif admission in ('HOLD','EXCLUDED','REJECTED'):
            download_state='EXCLUDED'
        elif a and a[0]=='SUCCESS' and a[1]:
            download_state=old.get('download','WAITING')
        else:
            download_state=old.get('download','NOT_RECEIVED')
        if admission in ('ELIGIBLE','ADMITTED','PASS','ALLOW'):
            admission_state='DONE'
        elif admission=='HOLD': admission_state='HOLD'
        elif admission in ('EXCLUDED','REJECTED','OUT_OF_PROFILE','DISABLED'):
            admission_state='EXCLUDED'
        elif admission in ('PENDING','QUEUED','RUNNING','PROCESSING','IN_PROGRESS'):
            admission_state='RUNNING' if admission in ('RUNNING','PROCESSING','IN_PROGRESS') else 'WAITING'
        else:
            admission_state=old.get('admission','WAITING')
        if admission_state in ('HOLD','EXCLUDED') and primary_state in ('WAITING','NOT_RECEIVED'):
            primary_state='EXCLUDED'
        if admission_state in ('HOLD','EXCLUDED') and download_state=='NOT_RECEIVED':
            download_state='EXCLUDED'
        records.append({'id':pid,'law':law,'download_queued':pid in queue,
                        'stages':{'sync':'PRESENT','admission':admission_state,'primary':primary_state,'download':download_state}})
    return records,accepted_medals,accepted_history_count

def _summarize_pipeline(records,accepted_medals,accepted_result_count):
    stages=('sync','admission','primary','download')
    result={}
    for stage in stages:
        by_id={int(r['id']):r for r in records}
        counts={'total':len(by_id),'passed':0,'working':0,'waiting':0,'error':0,'excluded':0,'held':0,'not_received':0,
                'by_law':{'44-ФЗ':0,'223-ФЗ':0,'UNKNOWN':0},'passed_laws':{'44-ФЗ':0,'223-ФЗ':0,'UNKNOWN':0}}
        for pid,record in by_id.items():
            law={'LAW44':next(k for k in counts['by_law'] if k.startswith('44-')),'LAW223':next(k for k in counts['by_law'] if k.startswith('223-'))}.get(record['law'],record['law'])
            if law not in counts['by_law']: law='UNKNOWN'
            state=record['stages'][stage]
            counts['by_law'][law]+=1
            if state in ('DONE','SUCCESS','COMPLETED','PRESENT','ELIGIBLE','ADMITTED','PASS','ALLOW','ACTIVE'):
                counts['passed']+=1;counts['passed_laws'][law]+=1
            elif state in ('RUNNING','PROCESSING','IN_PROGRESS','CLAIMED'):
                counts['working']+=1
            elif state in ('FAILED','ERROR','INVALID','STALE'):
                counts['error']+=1
            elif state=='HOLD':
                counts['held']+=1
            elif state in ('REJECTED','OUT_OF_PROFILE','EXCLUDED','DISABLED'):
                counts['excluded']+=1
            else:
                counts['waiting']+=1
                if state in ('NOT_RECEIVED','UNKNOWN'): counts['not_received']+=1
        if stage in ('primary','download'):
            counts['medals']={m:sum(1 for pid,medal in accepted_medals.items() if medal==m and pid in by_id and (stage=='download' or by_id[pid]['stages'][stage] in ('DONE','SUCCESS','COMPLETED'))) for m in ('GOLD','SILVER','BRONZE','WOOD')}
        if stage=='download':
            accepted_in_scope=set(accepted_medals)&set(by_id)
            queue_ids={int(r['id']) for r in records if r.get('download_queued')}
            counts['not_enqueued']=len(accepted_in_scope-queue_ids)
            counts['queued_waiting']=sum(1 for r in records if r['stages']['download']=='WAITING' and r.get('download_queued'))
        result[stage]=counts
    result['primary']['accepted_results']=accepted_result_count
    result['primary']['accepted_results_unit']='unique CRM ID'
    result['primary']['accepted_results_scope']='accumulated accepted PRIMARY results; standard pipeline IDs minus the explicitly deferred RECOVERY-01 manifest'
    return result

def _stage_worksets():
    """Cumulative standard pipeline workset; all active stages share the same CRM ID membership."""
    try:
        records,medals,accepted_count=_pipeline_records(include_selector=True)
        stages=_summarize_pipeline(records,medals,accepted_count)
        return {'available':True,'unit':'unique canonical CRM ID; shared cumulative standard pipeline scope',
                'scope':'main_pipeline; RECOVERY-01 excluded; initial residual is the first observed snapshot',
                'member_ids':[int(r['id']) for r in records],'stages':stages,'_records':records}
    except Exception as exc:
        return {'available':False,'error':type(exc).__name__,'unit':'unique canonical CRM ID; shared cumulative standard pipeline scope'}

def refresh_stage_worksets(worksets):
    """Refresh saved IDs and add newly eligible IDs from the canonical selector."""
    if not isinstance(worksets,dict) or not worksets.get('available'):
        return worksets
    try:
        records,medals,accepted_count=_pipeline_records(existing_ids=worksets.get('member_ids') or (),include_selector=True)
        stages=_summarize_pipeline(records,medals,accepted_count)
        journal,_=_event_journal(records,'main_pipeline')
        return {**worksets,'member_ids':[int(r['id']) for r in records],'stages':stages,
                'journal':{k:v for k,v in journal.items() if k not in ('stages','stage_counts')},
                'events':journal.get('stages')}
    except Exception as exc:
        return {**worksets,'refresh_error':type(exc).__name__,'refresh_available':False}


def _daily_bounds(as_of=None):
    """Return one explicit Europe/Moscow day window for both read-only database snapshots."""
    current = as_of if as_of is not None else datetime.now(TZ)
    if current.tzinfo is None:
        current = current.replace(tzinfo=TZ)
    local = current.astimezone(TZ)
    start = datetime.combine(local.date(), dt_time.min, tzinfo=TZ)
    return local.date().isoformat(), start, start + timedelta(days=1)


def _daily_operations(as_of=None):
    """Facts from operation timestamps; observation-journal timestamps are not throughput."""
    day, day_start, day_end = _daily_bounds(as_of)
    bounds_sql = "SELECT TIMESTAMPTZ '" + day_start.isoformat() + "' s, TIMESTAMPTZ '" + day_end.isoformat() + "' e"
    crm_sql = r"""
    WITH b AS (__DAILY_BOUNDS__),
    n AS (SELECT p.id,CASE WHEN p.source_table LIKE '%44%' THEN '44' WHEN p.source_table LIKE '%223%' THEN '223' ELSE '?' END law
          FROM crm_procurements p,b WHERE p.crm_created_at>=b.s AND p.crm_created_at<b.e),
    a AS (SELECT procurement_id,upper(status) status,started_at,completed_at,normalized_result
          FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2'),
    accepted_today AS (SELECT DISTINCT ON (procurement_id) procurement_id,upper(normalized_result->>'original_medal') medal
          FROM a,b WHERE completed_at>=b.s AND completed_at<b.e AND status='SUCCESS'
            AND normalized_result->>'accepted'='true'
          ORDER BY procurement_id,completed_at DESC,started_at DESC)
    SELECT 'sync.new',count(DISTINCT id)::text FROM n
    UNION ALL SELECT 'sync.law.'||law,count(DISTINCT id)::text FROM n GROUP BY law
    UNION ALL SELECT 'sync.updated',count(DISTINCT p.id)::text FROM crm_procurements p,b WHERE p.crm_created_at<b.s AND p.crm_updated_at>=b.s AND p.crm_updated_at<b.e
    UNION ALL SELECT 'sync.source_updated',count(DISTINCT p.id)::text FROM crm_procurements p,b WHERE p.crm_created_at<b.s AND p.source_updated_at>=b.s AND p.source_updated_at<b.e
    UNION ALL SELECT 'admission.checked',count(DISTINCT n.id)::text FROM n JOIN crm_procurement_scope_authority x ON x.procurement_id=n.id,b WHERE x.admission_evaluated_at>=b.s AND x.admission_evaluated_at<b.e
    UNION ALL SELECT 'admission.'||upper(coalesce(x.admission_state,'UNKNOWN')),count(DISTINCT n.id)::text FROM n JOIN crm_procurement_scope_authority x ON x.procurement_id=n.id,b WHERE x.admission_evaluated_at>=b.s AND x.admission_evaluated_at<b.e GROUP BY upper(coalesce(x.admission_state,'UNKNOWN'))
    UNION ALL SELECT 'primary.started',count(DISTINCT procurement_id)::text FROM a,b WHERE started_at>=b.s AND started_at<b.e
    UNION ALL SELECT 'primary.completed',count(DISTINCT procurement_id)::text FROM a,b WHERE completed_at>=b.s AND completed_at<b.e
    UNION ALL SELECT 'primary.accepted',count(DISTINCT procurement_id)::text FROM a,b WHERE completed_at>=b.s AND completed_at<b.e AND status='SUCCESS' AND normalized_result->>'accepted'='true'
    UNION ALL SELECT 'primary.error',count(DISTINCT procurement_id)::text FROM a,b WHERE completed_at>=b.s AND completed_at<b.e AND status IN ('FAILED','ERROR','INVALID')
    UNION ALL SELECT 'primary.medal.'||coalesce(medal,'UNKNOWN'),count(*)::text FROM accepted_today GROUP BY medal
    UNION ALL SELECT 'primary.law.'||CASE WHEN p.source_table LIKE '%44%' THEN '44' WHEN p.source_table LIKE '%223%' THEN '223' ELSE '?' END,count(DISTINCT accepted.procurement_id)::text
          FROM accepted_today accepted JOIN crm_procurements p ON p.id=accepted.procurement_id GROUP BY 1
    UNION ALL SELECT 'primary.new_without_accepted',count(DISTINCT n.id)::text FROM n WHERE NOT EXISTS (SELECT 1 FROM a,b WHERE a.procurement_id=n.id AND a.completed_at>=b.s AND a.completed_at<b.e AND a.status='SUCCESS' AND a.normalized_result->>'accepted'='true')
    UNION ALL SELECT 'sync.error_jobs',coalesce(sum(error_count),0)::text FROM crm_sync_jobs,b WHERE coalesce(finished_at,started_at)>=b.s AND coalesce(finished_at,started_at)<b.e
    """
    crm_sql = crm_sql.replace("__DAILY_BOUNDS__", bounds_sql)
    v={r[0]:int(r[1]) for r in _psql("crm",crm_sql,18) if len(r)>1 and r[1].lstrip("-").isdigit()}
    laws={k:v.get("sync.law."+k) for k in ("44","223","?")}
    src="CRM: crm_created_at; CRM edits by crm_updated_at; source edits separately by source_updated_at; authority/assessment/queue operation timestamps; Europe/Moscow day"
    sync={"incoming":v.get("sync.new"),"completed":v.get("sync.new"),"law_split":laws,"opening_balance":None,"working":None,"waiting":None,"errors":None,"error_jobs":v.get("sync.error_jobs"),"excluded":None,"hold":None,"crm_updates_existing":v.get("sync.updated"),"source_updates_existing":v.get("sync.source_updated"),"source":src}
    ast={k.split(".",1)[1]:n for k,n in v.items() if k.startswith("admission.") and k!="admission.checked"}
    checked=v.get("admission.checked"); new=v.get("sync.new")
    admission={"incoming":new,"completed":checked,"law_split":laws,"opening_balance":None,"working":None,"waiting":None if new is None or checked is None else max(0,new-checked),"errors":ast.get("ERROR",0)+ast.get("FAILED",0)+ast.get("INVALID",0),"excluded":ast.get("EXCLUDED",0)+ast.get("REJECTED",0),"hold":ast.get("HOLD",0),"states":ast,"source":src}
    primary={"incoming":v.get("primary.started"),"completed":v.get("primary.accepted"),"evaluations_completed":v.get("primary.completed"),"reused_saved_scores":None,"law_split":{k:v.get("primary.law."+k) for k in ("44","223","?")},"opening_balance":None,"working":None,"waiting":None,"errors":v.get("primary.error"),"excluded":None,"hold":None,"new_without_accepted":v.get("primary.new_without_accepted"),"medals_today":{m:v.get("primary.medal."+m) for m in ("GOLD","SILVER","BRONZE","WOOD")},"source":src}
    doc_sql=r"""
    WITH b AS (__DAILY_BOUNDS__),
    q AS (SELECT DISTINCT ON(procurement_id) procurement_id,upper(status) status,created_at,started_at,completed_at,next_attempt_at,lease_expires_at,heartbeat_at,lower(coalesce(category_context->>'documents_ready_for_parsing','false')) IN ('true','t','1') ready
          FROM document_processing_queue WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY' ORDER BY procurement_id,created_at DESC,id DESC)
    SELECT 'created',count(DISTINCT procurement_id)::text FROM document_processing_queue,b WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY' AND created_at>=s AND created_at<e
    UNION ALL SELECT 'completed_ready',count(DISTINCT procurement_id)::text FROM document_processing_queue,b WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY' AND completed_at>=s AND completed_at<e AND upper(status) IN ('COMPLETED','SUCCESS') AND lower(coalesce(category_context->>'documents_ready_for_parsing','false')) IN ('true','t','1')
    UNION ALL SELECT 'working',count(DISTINCT procurement_id)::text FROM q WHERE status IN ('PROCESSING','RUNNING','IN_PROGRESS') AND lease_expires_at>now() AND heartbeat_at>now()-interval '5 minutes'
    UNION ALL SELECT 'waiting',count(DISTINCT procurement_id)::text FROM q WHERE status IN ('PENDING','QUEUED','RETRY') AND coalesce(next_attempt_at,now())<=now()
    UNION ALL SELECT 'delayed',count(DISTINCT procurement_id)::text FROM q WHERE status IN ('PENDING','QUEUED','RETRY') AND next_attempt_at>now()
    UNION ALL SELECT 'errors_today',count(DISTINCT q.procurement_id)::text FROM q,b WHERE status IN ('FAILED','ERROR','INVALID') AND completed_at>=s AND completed_at<e
    UNION ALL SELECT 'errors_prior',count(DISTINCT q.procurement_id)::text FROM q,b WHERE status IN ('FAILED','ERROR','INVALID') AND completed_at<s
    UNION ALL SELECT 'excluded_today',count(DISTINCT q.procurement_id)::text FROM q,b WHERE status IN ('NO_LINKS','SKIPPED_NOT_TARGET','EXCLUDED','REJECTED') AND completed_at>=s AND completed_at<e
    UNION ALL SELECT 'completed_id',procurement_id::text FROM document_processing_queue,b WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY' AND completed_at>=s AND completed_at<e AND upper(status) IN ('COMPLETED','SUCCESS') AND lower(coalesce(category_context->>'documents_ready_for_parsing','false')) IN ('true','t','1')
    """
    doc_sql = doc_sql.replace("__DAILY_BOUNDS__", bounds_sql)
    doc_rows=_psql("document_intelligence",doc_sql,18)
    completed_ids=sorted({int(r[1]) for r in doc_rows if len(r)>1 and r[0]=="completed_id" and r[1].isdigit()})
    d={r[0]:int(r[1]) for r in doc_rows if len(r)>1 and r[0]!="completed_id" and r[1].lstrip("-").isdigit()}
    if completed_ids:
        ids=",".join(str(pid) for pid in completed_ids)
        download_law_rows=_psql("crm","SELECT CASE WHEN p.source_table LIKE '%44%' THEN '44' WHEN p.source_table LIKE '%223%' THEN '223' ELSE '?' END,count(DISTINCT i.id)::text FROM unnest(ARRAY["+ids+"]::bigint[]) i(id) LEFT JOIN crm_procurements p ON p.id=i.id GROUP BY 1",18)
        download_laws={row[0]:int(row[1]) for row in download_law_rows if len(row)>1 and row[1].isdigit()}
    else:
        download_laws={"44":0,"223":0,"?":0}
    dl={"incoming":d.get("created"),"completed":d.get("completed_ready"),"law_split":{k:download_laws.get(k) for k in ("44","223","?")},"opening_balance":None,"working":d.get("working"),"waiting":d.get("waiting"),"delayed_retries":d.get("delayed"),"errors":d.get("errors_today"),"unresolved_prior_errors":d.get("errors_prior"),"excluded":d.get("excluded_today"),"hold":None,"source":"V2 DOWNLOAD_ONLY queue; created/completed timestamps; valid lease+heartbeat; Europe/Moscow day"}
    parse_sql=r"""
    WITH b AS (__DAILY_BOUNDS__),
    jobs AS (
      SELECT j.*,upper(j.status) status_u
      FROM stage5_parse_jobs j
    ),
    processed_jobs AS (
      SELECT j.* FROM jobs j
      WHERE j.status_u='COMPLETED'
        AND CASE WHEN jsonb_typeof(j.file_manifest)='array'
                 THEN jsonb_array_length(j.file_manifest)>0 ELSE false END
        AND NOT EXISTS (
          SELECT 1 FROM jsonb_array_elements(
            CASE WHEN jsonb_typeof(j.file_manifest)='array' THEN j.file_manifest ELSE '[]'::jsonb END
          ) fm
          WHERE fm->>'document_file_id' ~ '^[0-9]+$'
            AND NOT EXISTS (
              SELECT 1 FROM stage5_parse_results r
              WHERE r.procurement_id=j.procurement_id
                AND r.document_file_id=(fm->>'document_file_id')::bigint
                AND r.physical_download_key IS NOT DISTINCT FROM fm->>'physical_download_key'
            )
        )
    ),
    latest_results AS (
      SELECT DISTINCT ON (procurement_id,coalesce(physical_download_key,
                    'file:'||coalesce(document_file_id::text,'result:'||id::text)))
             procurement_id,document_file_id,physical_download_key,upper(outcome) outcome
      FROM stage5_parse_results
      ORDER BY procurement_id,coalesce(physical_download_key,
               'file:'||coalesce(document_file_id::text,'result:'||id::text)),created_at DESC,id DESC
    ),
    result_flags AS (
      SELECT procurement_id,count(*) result_files,
             count(*) FILTER (WHERE outcome='NEEDS_OCR') ocr_files,
             count(*) FILTER (WHERE outcome IN ('REVIEW_REQUIRED','UNSUPPORTED_FORMAT','MISSING_FILE','DAMAGED_FILE','PARSE_ERROR')) additional_files,
             bool_or(outcome='NEEDS_OCR') needs_ocr,
             bool_or(outcome IN ('REVIEW_REQUIRED','UNSUPPORTED_FORMAT','MISSING_FILE','DAMAGED_FILE','PARSE_ERROR')) needs_additional
      FROM latest_results GROUP BY procurement_id
    )
    SELECT 'incoming_jobs',count(*),count(DISTINCT j.procurement_id) FROM jobs j,b WHERE j.created_at>=b.s AND j.created_at<b.e
    UNION ALL SELECT 'incoming_id',0,j.procurement_id FROM jobs j,b WHERE j.created_at>=b.s AND j.created_at<b.e GROUP BY j.procurement_id
    UNION ALL SELECT 'completed_jobs',count(*),count(DISTINCT j.procurement_id) FROM processed_jobs j,b WHERE j.completed_at>=b.s AND j.completed_at<b.e
    UNION ALL SELECT 'completed_id',0,j.procurement_id FROM processed_jobs j,b WHERE j.completed_at>=b.s AND j.completed_at<b.e GROUP BY j.procurement_id
    UNION ALL SELECT 'working',count(*),count(DISTINCT procurement_id) FROM jobs WHERE status_u='PROCESSING' AND lease_until>now() AND heartbeat_at>now()-interval '5 minutes'
    UNION ALL SELECT 'unleased_processing',count(*),count(DISTINCT procurement_id) FROM jobs WHERE status_u='PROCESSING' AND NOT coalesce((lease_until>now() AND heartbeat_at>now()-interval '5 minutes'),false)
    UNION ALL SELECT 'ready',count(*),count(DISTINCT procurement_id) FROM jobs WHERE status_u='QUEUED' AND available_at<=now()
    UNION ALL SELECT 'delayed',count(*),count(DISTINCT procurement_id) FROM jobs WHERE status_u='QUEUED' AND available_at>now()
    UNION ALL SELECT 'waiting',count(*),count(DISTINCT procurement_id) FROM jobs WHERE status_u='QUEUED'
    UNION ALL SELECT 'backlog',count(*),count(DISTINCT procurement_id) FROM jobs WHERE status_u IN ('QUEUED','PROCESSING')
    UNION ALL SELECT 'opening_backlog',count(*),count(DISTINCT j.procurement_id) FROM jobs j,b WHERE j.status_u IN ('QUEUED','PROCESSING') AND j.created_at<b.s
    UNION ALL SELECT 'failed_terminal_today',count(*),count(DISTINCT j.procurement_id) FROM jobs j,b WHERE j.status_u='FAILED' AND j.updated_at>=b.s AND j.updated_at<b.e
    UNION ALL SELECT 'failed_prior',count(*),count(DISTINCT j.procurement_id) FROM jobs j,b WHERE j.status_u='FAILED' AND j.updated_at<b.s
    UNION ALL SELECT 'failed_attempt_today',count(*),count(DISTINCT j.procurement_id)
      FROM stage5_parse_attempts a JOIN jobs j ON j.id=a.job_id,b
      WHERE upper(a.status)='FAILED' AND a.finished_at>=b.s AND a.finished_at<b.e
    UNION ALL SELECT 'fully_processed_today',count(*),count(DISTINCT j.procurement_id)
      FROM processed_jobs j JOIN result_flags r USING (procurement_id),b
      WHERE j.completed_at>=b.s AND j.completed_at<b.e
        AND r.result_files>0 AND NOT coalesce(r.needs_ocr,false) AND NOT coalesce(r.needs_additional,false)
    UNION ALL SELECT 'fully_processed_id',0,j.procurement_id
      FROM processed_jobs j JOIN result_flags r USING (procurement_id),b
      WHERE j.completed_at>=b.s AND j.completed_at<b.e
        AND r.result_files>0 AND NOT coalesce(r.needs_ocr,false) AND NOT coalesce(r.needs_additional,false)
      GROUP BY j.procurement_id
    UNION ALL SELECT 'fully_processed_total',count(*),count(DISTINCT j.procurement_id)
      FROM processed_jobs j JOIN result_flags r USING (procurement_id)
      WHERE r.result_files>0
        AND NOT coalesce(r.needs_ocr,false) AND NOT coalesce(r.needs_additional,false)
    UNION ALL SELECT 'ocr_files',count(*),count(DISTINCT procurement_id) FROM latest_results WHERE outcome='NEEDS_OCR'
    UNION ALL SELECT 'additional_files',count(*),count(DISTINCT procurement_id) FROM latest_results
      WHERE outcome IN ('REVIEW_REQUIRED','UNSUPPORTED_FORMAT','MISSING_FILE','DAMAGED_FILE','PARSE_ERROR')
    UNION ALL SELECT 'primary_completed_total',count(*),count(DISTINCT procurement_id) FROM processed_jobs
    """
    parse_sql=parse_sql.replace("__DAILY_BOUNDS__",bounds_sql)
    parse_rows=_psql("document_intelligence",parse_sql,18)
    filename_rows = _psql("document_intelligence", r"""
      WITH latest AS (
        SELECT DISTINCT ON (procurement_id,COALESCE(physical_download_key,
                     'file:'||COALESCE(document_file_id::text,'result:'||id::text)))
               procurement_id,upper(outcome) outcome,
               COALESCE(NULLIF(metadata->>'file_name',''),
                        NULLIF(regexp_replace(COALESCE(archive_member_path,source_path,''),'^.*/',''),''),
                        '(без имени)') file_name
        FROM stage5_parse_results
        ORDER BY procurement_id,COALESCE(physical_download_key,
                 'file:'||COALESCE(document_file_id::text,'result:'||id::text)),created_at DESC,id DESC
      ), per_name AS (
        SELECT file_name,count(*) documents,count(DISTINCT procurement_id) procurements,
               count(*) FILTER (WHERE outcome='TARGET_READY') target_ready,
               count(*) FILTER (WHERE outcome='NON_TARGET') non_target,
               count(*) FILTER (WHERE outcome='CONTAINER_ONLY') container_only,
               count(*) FILTER (WHERE outcome='NEEDS_OCR') needs_ocr,
               count(*) FILTER (WHERE outcome IN ('REVIEW_REQUIRED','UNSUPPORTED_FORMAT')) review,
               count(*) FILTER (WHERE outcome IN ('MISSING_FILE','DAMAGED_FILE','PARSE_ERROR')) errors
        FROM latest GROUP BY file_name
      ), top_names AS (
        SELECT * FROM per_name ORDER BY documents DESC,file_name LIMIT 25
      )
      SELECT 'TOTAL', '', count(*),count(DISTINCT procurement_id),
             count(*) FILTER (WHERE outcome='TARGET_READY'),
             count(*) FILTER (WHERE outcome='NON_TARGET'),
             count(*) FILTER (WHERE outcome='CONTAINER_ONLY'),
             count(*) FILTER (WHERE outcome='NEEDS_OCR'),
             count(*) FILTER (WHERE outcome IN ('REVIEW_REQUIRED','UNSUPPORTED_FORMAT')),
             count(*) FILTER (WHERE outcome IN ('MISSING_FILE','DAMAGED_FILE','PARSE_ERROR'))
      FROM latest
      UNION ALL
      SELECT 'NAME',file_name,documents,procurements,target_ready,non_target,container_only,needs_ocr,review,errors FROM top_names
      ORDER BY 1,3 DESC,2
    """, 18)
    progress_rows = _psql("document_intelligence", """
      WITH active AS (
        SELECT j.id,j.procurement_id,j.file_manifest,j.heartbeat_at,a.started_at,
               to_jsonb(j)->'parse_progress' AS progress
        FROM stage5_parse_jobs j
        LEFT JOIN stage5_parse_attempts a
          ON a.job_id=j.id AND a.attempt_number=j.attempt_count AND a.status='RUNNING'
        WHERE upper(j.status)='PROCESSING' AND j.lease_until>now()
          AND j.heartbeat_at>now()-interval '5 minutes'
        ORDER BY j.heartbeat_at DESC,j.id DESC LIMIT 1
      ), manifest_items AS (
        SELECT a.id,a.procurement_id,a.heartbeat_at,a.started_at,a.progress,
               item.value AS item,item.ordinality,
               EXISTS (
                 SELECT 1 FROM stage5_parse_results r
                 WHERE r.document_file_id=(item.value->>'document_file_id')::bigint
                   AND r.procurement_id=a.procurement_id
                   AND (a.started_at IS NULL OR r.created_at>=a.started_at)
               ) AS finished
        FROM active a
        CROSS JOIN LATERAL jsonb_array_elements(COALESCE(a.file_manifest,'[]'::jsonb)) WITH ORDINALITY AS item(value,ordinality)
      )
      SELECT a.procurement_id::text,
             COALESCE(NULLIF(a.progress->>'current_document_name',''),
                      (SELECT mi.item->>'file_name' FROM manifest_items mi WHERE NOT mi.finished ORDER BY mi.ordinality LIMIT 1),''),
             COALESCE(NULLIF(a.progress->>'current_document_file_id',''),
                      (SELECT mi.item->>'document_file_id' FROM manifest_items mi WHERE NOT mi.finished ORDER BY mi.ordinality LIMIT 1),''),
             COALESCE(NULLIF(a.progress->>'completed',''),(SELECT count(*)::text FROM manifest_items mi WHERE mi.finished),'0'),
             COALESCE(NULLIF(a.progress->>'total',''),jsonb_array_length(COALESCE(a.file_manifest,'[]'::jsonb))::text,'0')
      FROM active a
    """, 10)
    active_document = None
    if progress_rows and len(progress_rows[0]) >= 5:
        pr = progress_rows[0]
        if pr[1]:
            active_document = {
                "procurement_id": int(pr[0]) if pr[0].isdigit() else None,
                "name": pr[1],
                "document_file_id": int(pr[2]) if pr[2].isdigit() else None,
                "completed": int(pr[3]) if pr[3].isdigit() else 0,
                "total": int(pr[4]) if pr[4].isdigit() else None,
            }

    pv={r[0]:(int(r[1]),int(r[2])) for r in parse_rows if len(r)>2 and r[0] not in ("incoming_id","completed_id","fully_processed_id") and r[1].lstrip("-").isdigit() and r[2].lstrip("-").isdigit()}
    parse_incoming_ids=sorted({int(r[2]) for r in parse_rows if len(r)>2 and r[0]=="incoming_id" and r[2].isdigit()})
    parse_completed_ids=sorted({int(r[2]) for r in parse_rows if len(r)>2 and r[0]=="completed_id" and r[2].isdigit()})
    fully_processed_ids=sorted({int(r[2]) for r in parse_rows if len(r)>2 and r[0]=="fully_processed_id" and r[2].isdigit()})
    incoming_list=",".join(map(str,parse_incoming_ids)) or "NULL"
    completed_list=",".join(map(str,fully_processed_ids)) or "NULL"
    primary_pass_list=",".join(map(str,parse_completed_ids)) or "NULL"
    parse_law_rows=_psql("crm",f"""
      WITH ids AS (
        SELECT 'incoming' kind,x id FROM unnest(ARRAY[{incoming_list}]::bigint[]) x
        UNION ALL SELECT 'primary_pass',x id FROM unnest(ARRAY[{primary_pass_list}]::bigint[]) x
        UNION ALL SELECT 'completed',x id FROM unnest(ARRAY[{completed_list}]::bigint[]) x)
      SELECT ids.kind,CASE WHEN p.source_table LIKE '%44%' THEN '44' WHEN p.source_table LIKE '%223%' THEN '223' ELSE '?' END,count(DISTINCT ids.id)::text
      FROM ids LEFT JOIN crm_procurements p ON p.id=ids.id GROUP BY ids.kind,2
    """,18)
    lawsets={"incoming":{"44":None,"223":None,"?":None},"primary_pass":{"44":None,"223":None,"?":None},"completed":{"44":None,"223":None,"?":None}}
    for row in parse_law_rows:
        if len(row)>2 and row[0] in lawsets and row[2].isdigit(): lawsets[row[0]][row[1]]=int(row[2])
    failed_today_ids=set()
    if pv.get("failed_terminal_today",(0,0))[1] or pv.get("failed_attempt_today",(0,0))[1]:
        fail_rows=_psql("document_intelligence",f"""
          WITH b AS ({bounds_sql}), jobs AS (SELECT id,procurement_id,upper(status) status_u,updated_at FROM stage5_parse_jobs)
          SELECT DISTINCT j.procurement_id FROM jobs j,b WHERE j.status_u='FAILED' AND j.updated_at>=b.s AND j.updated_at<b.e
          UNION SELECT DISTINCT j.procurement_id FROM stage5_parse_attempts a JOIN jobs j ON j.id=a.job_id,b
          WHERE upper(a.status)='FAILED' AND a.finished_at>=b.s AND a.finished_at<b.e
        """,18)
        failed_today_ids={r[0] for r in fail_rows if r and r[0].isdigit()}
    filename_total={"documents":0,"procurements":0,"target_ready":0,"non_target":0,"container_only":0,"needs_ocr":0,"review":0,"errors":0}
    filename_top=[]
    for row in filename_rows:
        if len(row)<10: continue
        values=[int(x) if str(x).lstrip("-").isdigit() else 0 for x in row[2:10]]
        item={"documents":values[0],"procurements":values[1],"target_ready":values[2],"non_target":values[3],"container_only":values[4],"needs_ocr":values[5],"review":values[6],"errors":values[7]}
        if row[0]=="TOTAL": filename_total=item
        elif row[0]=="NAME":
            item["file_name"]=row[1]
            item["target_ready_percent"]=round(100*values[2]/values[0],1) if values[0] else None
            item["resolved_percent"]=round(100*(values[2]+values[3]+values[4])/values[0],1) if values[0] else None
            filename_top.append(item)
    parse={"incoming":pv.get("incoming_jobs",(None,None))[1],"incoming_jobs":pv.get("incoming_jobs",(None,None))[0],
           "completed":pv.get("completed_jobs",(None,None))[1],"primary_pass_today":pv.get("completed_jobs",(None,None))[1],
           "completed_jobs_today":pv.get("completed_jobs",(None,None))[0],"fully_processed_today":pv.get("fully_processed_today",(None,None))[1],
           "fully_processed_total":pv.get("fully_processed_total",(None,None))[1],
           "primary_pass_total":pv.get("primary_completed_total",(None,None))[1],
           "law_split":lawsets["primary_pass"],"primary_pass_law_split":lawsets["primary_pass"],"incoming_law_split":lawsets["incoming"],
           "opening_balance":pv.get("opening_backlog",(None,None))[1],
           "working":pv.get("working",(None,None))[1],"working_jobs":pv.get("working",(None,None))[0],
           "waiting":pv.get("waiting",(None,None))[1],
           "ready_jobs":pv.get("ready",(None,None))[0],"delayed_jobs":pv.get("delayed",(None,None))[0],
           "delayed_retries":pv.get("delayed",(None,None))[1],
           "backlog":pv.get("backlog",(None,None))[1],"backlog_jobs":pv.get("backlog",(None,None))[0],
           "unleased_processing_jobs":pv.get("unleased_processing",(None,None))[0],
           "errors":len(failed_today_ids),"failed_attempts_today":pv.get("failed_attempt_today",(None,None))[0],
           "terminal_failed_today":pv.get("failed_terminal_today",(None,None))[1],
           "unresolved_prior_errors":pv.get("failed_prior",(None,None))[1],
           "ocr_files":pv.get("ocr_files",(None,None))[0],"ocr_procurements":pv.get("ocr_files",(None,None))[1],
           "additional_files":pv.get("additional_files",(None,None))[0],"additional_procurements":pv.get("additional_files",(None,None))[1],
           "active_document":active_document,
           "file_name_effectiveness":{"total":filename_total,"top":filename_top,"source":"latest stage5_parse_results per physical document; cumulative; target_ready is successful target extraction, non_target and container_only are separate terminal outcomes"},
           "active":True,"source":"stage5_parse_jobs (job statuses/timestamps/leases) and latest stage5_parse_results per physical document; all headline queue values are distinct CRM IDs, result details are document counts"}
    category_sql=r"""
    WITH b AS (__DAILY_BOUNDS__), q AS (
      SELECT procurement_id,upper(status) status,requested_at,updated_at,completed_at,last_error
      FROM post_parse_category_jobs
    )
    SELECT 'incoming',count(DISTINCT procurement_id)::text FROM q,b WHERE requested_at>=s AND requested_at<e
    UNION ALL SELECT 'completed',count(DISTINCT procurement_id)::text FROM q,b WHERE status='COMPLETED' AND completed_at>=s AND completed_at<e
    UNION ALL SELECT 'opening',count(DISTINCT procurement_id)::text FROM q,b WHERE status IN ('PENDING','PROCESSING') AND requested_at<s
    UNION ALL SELECT 'working',count(DISTINCT procurement_id)::text FROM q WHERE status='PROCESSING'
    UNION ALL SELECT 'waiting',count(DISTINCT procurement_id)::text FROM q WHERE status='PENDING'
    UNION ALL SELECT 'errors_today',count(DISTINCT procurement_id)::text FROM q,b WHERE status IN ('FAILED','ERROR') AND updated_at>=s AND updated_at<e
    UNION ALL SELECT 'errors_prior',count(DISTINCT procurement_id)::text FROM q,b WHERE status IN ('FAILED','ERROR') AND updated_at<s
    UNION ALL SELECT 'exact_today',count(*)::text FROM document_match_details d,b WHERE d.pipeline_generation='S13_STAGE6_CATEGORY_SEARCH_V2' AND upper(d.match_method)='EXACT' AND d.created_at>=s AND d.created_at<e
    UNION ALL SELECT 'fuzzy_today',count(*)::text FROM document_match_details d,b WHERE d.pipeline_generation='S13_STAGE6_CATEGORY_SEARCH_V2' AND upper(d.match_method) IN ('FUZZY_RATIO','FUZZY_TOKEN_SET') AND d.created_at>=s AND d.created_at<e
    """
    category_rows=_psql("document_intelligence",category_sql.replace("__DAILY_BOUNDS__",bounds_sql),18)
    cv={r[0]:int(r[1]) for r in category_rows if len(r)>1 and r[1].lstrip("-").isdigit()}
    category={"incoming":cv.get("incoming"),"completed":cv.get("completed"),
              "opening_balance":cv.get("opening"),"incoming_total":(cv.get("opening",0)+cv.get("incoming",0)),
              "working":cv.get("working"),"waiting":cv.get("waiting"),
              "errors":cv.get("errors_today"),"unresolved_prior_errors":cv.get("errors_prior"),
              "excluded":0,"hold":0,"exact_matches":cv.get("exact_today"),
              "fuzzy_matches":cv.get("fuzzy_today"),"active":True,
              "source":"post_parse_category_jobs operation timestamps and Stage6 V2 persisted match details; Europe/Moscow day"}
    inactive={k:{"incoming":None,"completed":None,"law_split":None,"opening_balance":None,"working":None,"waiting":None,"errors":None,"excluded":None,"hold":None,"active":False,"source":"inactive; no current operation source"} for k in ("normalization","crm")}
    return {"date":day,"timezone":"Europe/Moscow","day_start":"00:00","day_end":"24:00","stages":{"sync":sync,"admission":admission,"primary":primary,"download":dl,"parse":parse,"category":category,**inactive}}

def refresh_daily_operations():
    """Refresh timestamp-based daily counters for every scheduled dashboard poll."""
    try:
        result = _daily_operations()
        result["available"] = True
        return result
    except Exception as exc:
        return {
            "available": False,
            "error": type(exc).__name__,
            "date": datetime.now(TZ).date().isoformat(),
            "timezone": "Europe/Moscow",
            "stages": {},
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
    if not force and _CACHE["data"] is not None and _CACHE.get("msk_date")==datetime.now(TZ).date().isoformat() and time.monotonic()-_CACHE["at"]<300: return _CACHE["data"]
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
        data["daily_operations"]=_daily_operations()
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
        data["stage_worksets"]=_stage_worksets()
        if data["stage_worksets"].get("available"):
            pipeline_records=data["stage_worksets"].pop("_records",[])
            pipeline_events,pipeline_first=_event_journal(pipeline_records,"main_pipeline")
            data["stage_worksets"]["journal"]={k:v for k,v in pipeline_events.items() if k not in ("stages","stage_counts")}
            data["stage_worksets"]["events"]=pipeline_events.get("stages")
            data["events"]["pipeline"]={**pipeline_events,"history_from":pipeline_first}
            data["stage_accumulated"]={k:v["passed"] for k,v in data["stage_worksets"]["stages"].items()}
            data["stage_accumulated"]["primary"]=data["stage_worksets"]["stages"].get("primary",{}).get("accepted_results")
            data["primary"]["medals"]=data["stage_worksets"]["stages"].get("primary",{}).get("medals")
            data["stage_accumulated_meta"]={k:{"source":"stage-specific authoritative workset; completed unique CRM IDs","unit":"unique CRM ID","available":True} for k in data["stage_accumulated"]}
            data["stage_accumulated_meta"]["primary"]={"source":"accepted PRIMARY result history","unit":"unique CRM ID","available":data["stage_accumulated"]["primary"] is not None,"scope":"accumulated results; not current selector queue"}
        else:
            data["stage_accumulated"]={k:None for k in ('sync','admission','primary','download','parse','category','normalization','crm')}
            data["stage_accumulated_meta"]={"available":False,"reason":data["stage_worksets"].get("error","stage workset unavailable")}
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
        _CACHE.update({"at":time.monotonic(),"msk_date":datetime.now(TZ).date().isoformat(),"data":data}); return data
    except Exception as e:
        return {"available":False,"error":type(e).__name__}
