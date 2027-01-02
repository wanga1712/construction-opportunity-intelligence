"""Scheduling and durable observations for the existing S13 kiosk analytics timer."""
from __future__ import annotations
import json, os, sqlite3, subprocess, time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Moscow")
EVENT_DB = "/var/lib/crm-system-health/kiosk-stage-events.sqlite3"
SNAPSHOT_FILE = "/var/lib/crm-system-health/kiosk-analytics.json"
BASE_WEEKDAY = {(0,0),(7,0),(8,0),(9,0),(10,0),(11,0),(12,0),(14,0),(16,0),(18,0),(20,0),(22,0)}
BASE_WEEKEND = {(0,0),(10,0),(11,0),(12,0),(14,0),(16,0),(18,0),(20,0),(22,0)}
STAGES = ("sync","admission","primary","download","parse","category","normalization","crm")
ACTIVE = {"PENDING","QUEUED","RETRY","RUNNING","PROCESSING","IN_PROGRESS","CLAIMED"}
WORKING = {"RUNNING","PROCESSING","IN_PROGRESS","CLAIMED"}
ERROR = {"FAILED","ERROR","INVALID"}

# Only authoritative queue/status tables are used. A read model is never treated as a queue.
QUERIES = {
 "sync": ("crm", "SELECT '__TOTAL__',count(*),NULL FROM crm_sync_jobs WHERE lower(status) IN ('running','pending','queued') UNION ALL SELECT lower(status),count(*),NULL FROM crm_sync_jobs WHERE lower(status) IN ('running','pending','queued','failed','error') GROUP BY status", True),
 "admission": ("crm", "SELECT '__TOTAL__',count(*),count(DISTINCT procurement_id) FROM crm_procurement_scope_authority WHERE upper(admission_state) IN ('PENDING','QUEUED','RUNNING','PROCESSING') UNION ALL SELECT upper(admission_state),count(*),count(DISTINCT procurement_id) FROM crm_procurement_scope_authority WHERE upper(admission_state) IN ('PENDING','QUEUED','RUNNING','PROCESSING','FAILED','ERROR','INVALID') GROUP BY admission_state", True),
 "primary": ("crm", "SELECT '__TOTAL__',count(*),count(DISTINCT procurement_id) FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2' AND upper(status) IN ('PENDING','QUEUED','RUNNING','PROCESSING','IN_PROGRESS') UNION ALL SELECT upper(status),count(*),count(DISTINCT procurement_id) FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2' AND upper(status) IN ('PENDING','QUEUED','RUNNING','PROCESSING','IN_PROGRESS','FAILED','ERROR','INVALID') GROUP BY status", True),
 "download": ("document_intelligence", "SELECT '__TOTAL__',count(*),count(DISTINCT procurement_id) FROM document_processing_queue WHERE upper(status) IN ('PENDING','QUEUED','RETRY','RUNNING','PROCESSING','IN_PROGRESS') UNION ALL SELECT upper(status),count(*),count(DISTINCT procurement_id) FROM document_processing_queue WHERE upper(status) IN ('PENDING','QUEUED','RETRY','RUNNING','PROCESSING','IN_PROGRESS','FAILED','ERROR','INVALID') GROUP BY status", True),
 "category": ("document_intelligence", "SELECT '__TOTAL__',count(*),count(DISTINCT procurement_id) FROM post_parse_category_jobs WHERE upper(status) IN ('PENDING','QUEUED','RETRY','RUNNING','PROCESSING','IN_PROGRESS','CLAIMED') UNION ALL SELECT upper(status),count(*),count(DISTINCT procurement_id) FROM post_parse_category_jobs WHERE upper(status) IN ('PENDING','QUEUED','RETRY','RUNNING','PROCESSING','IN_PROGRESS','CLAIMED','FAILED','ERROR','INVALID') GROUP BY status", True),
 "normalization": ("document_intelligence", "SELECT '__TOTAL__',count(*),count(DISTINCT procurement_id) FROM estimate_row_normalization_procurements WHERE upper(status) IN ('PENDING','QUEUED','RETRY','RUNNING','PROCESSING','IN_PROGRESS') UNION ALL SELECT upper(status),count(*),count(DISTINCT procurement_id) FROM estimate_row_normalization_procurements WHERE upper(status) IN ('PENDING','QUEUED','RETRY','RUNNING','PROCESSING','IN_PROGRESS','FAILED','ERROR','INVALID') GROUP BY status", True),
}
UNQUEUED = {
 "parse": "Stage5 queue is stage5_parse_jobs; results are per-document rows in stage5_parse_results.",
 "crm": "No separate commercial projection queue is exposed; canonical cards/opportunities are read models, not active jobs.",
}

def is_base_snapshot_time(now: datetime) -> bool:
    local = now.astimezone(TZ)
    slots = BASE_WEEKDAY if local.weekday() < 5 else BASE_WEEKEND
    return (local.hour, local.minute) in slots

def in_monitor_window(now: datetime) -> bool:
    local = now.astimezone(TZ)
    start = 7 if local.weekday() < 5 else 10
    return start <= local.hour < 22 or (local.hour == 22 and local.minute <= 45)

def _rows(db: str, sql: str, timeout: int = 8):
    p = subprocess.run(["runuser","-u","postgres","--","psql","-X","-q","-A","-t","-F","|","-d",db,"-v","ON_ERROR_STOP=1","-c",sql],capture_output=True,text=True,timeout=timeout,check=True)
    return [x.split("|") for x in p.stdout.splitlines() if "|" in x]

def _init(db):
    db.execute("CREATE TABLE IF NOT EXISTS kiosk_stage_poll(id INTEGER PRIMARY KEY, stage TEXT NOT NULL, observed_at TEXT NOT NULL, active INTEGER NOT NULL, payload TEXT NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS kiosk_stage_poll_stage_time ON kiosk_stage_poll(stage,observed_at)")
    db.execute("CREATE TABLE IF NOT EXISTS kiosk_stage_activity(stage TEXT PRIMARY KEY, active INTEGER NOT NULL, last_payload TEXT NOT NULL, last_seen TEXT NOT NULL, last_active_at TEXT, last_drained_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS kiosk_monitor_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)")

def discover_and_poll(full_data=None) -> dict:
    """One 15-minute discovery pass; query only real stage queue/status sources."""
    started=time.monotonic(); now=datetime.now(TZ); observed=now.isoformat(timespec="seconds"); result={}
    for stage in STAGES:
        q=QUERIES.get(stage)
        t=time.monotonic()
        if stage == "download":
            # Queue scope is S13_V2_DOWNLOAD_ONLY; V5 physical keys live separately.
            download_sql = """SELECT 'working',count(*),count(DISTINCT procurement_id)
                FROM document_processing_queue
                WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY'
                  AND upper(status) IN ('PROCESSING','RUNNING','IN_PROGRESS')
                  AND lease_expires_at>now() AND heartbeat_at>now()-interval '5 minutes'
                UNION ALL SELECT 'unleased',count(*),count(DISTINCT procurement_id)
                FROM document_processing_queue
                WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY'
                  AND upper(status) IN ('PROCESSING','RUNNING','IN_PROGRESS')
                  AND NOT coalesce((lease_expires_at>now() AND heartbeat_at>now()-interval '5 minutes'),false)
                UNION ALL SELECT 'ready',count(*),count(DISTINCT procurement_id)
                FROM document_processing_queue
                WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY'
                  AND upper(status) IN ('PENDING','QUEUED','RETRY')
                  AND coalesce(next_attempt_at,'-infinity'::timestamptz)<=now()
                UNION ALL SELECT 'delayed_retry',count(*),count(DISTINCT procurement_id)
                FROM document_processing_queue
                WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY'
                  AND upper(status) IN ('PENDING','QUEUED','RETRY') AND next_attempt_at>now()
                UNION ALL SELECT 'failed',count(*),count(DISTINCT procurement_id)
                FROM document_processing_queue
                WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY'
                  AND upper(status) IN ('FAILED','ERROR','INVALID')"""
            try:
                rows = _rows("document_intelligence", download_sql, 10)
                counts = {r[0]: (int(r[1]), int(r[2])) for r in rows}
                accepted = {int(r[0]) for r in _rows("crm", """WITH latest AS (
                    SELECT DISTINCT ON (procurement_id) procurement_id,status,normalized_result
                    FROM procurement_ai_assessments
                    WHERE normalized_result->>'scope'='primary_qualification.v2'
                    ORDER BY procurement_id,started_at DESC)
                    SELECT l.procurement_id FROM latest l
                    JOIN crm_procurement_scope_authority s USING (procurement_id)
                    WHERE l.status='SUCCESS' AND l.normalized_result->>'accepted'='true'
                      AND s.admission_state='ELIGIBLE'
                      AND s.admission_policy_version='BUSINESS_RESEARCH_ADMISSION_V2'""", 10)}
                queued = {int(r[0]) for r in _rows("document_intelligence", """SELECT DISTINCT procurement_id
                    FROM document_processing_queue
                    WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY'""", 10)}
                working, ready, delayed, unleased, errors = (counts.get(k, (0, 0)) for k in ("working", "ready", "delayed_retry", "unleased", "failed"))
                awaiting_placement = len(accepted-queued)
                waiting = ready[0] + delayed[0] + awaiting_placement
                active_jobs = working[0] + waiting
                queue_rows = _rows("document_intelligence", """SELECT procurement_id,upper(status),
                    coalesce(next_attempt_at,'-infinity'::timestamptz)<=now(),
                    coalesce((lease_expires_at>now() AND heartbeat_at>now()-interval '5 minutes'),false)
                    FROM document_processing_queue
                    WHERE pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND research_action='DOWNLOAD_ONLY'""", 10)
                queue_ids = sorted({int(r[0]) for r in queue_rows})
                active_queue_ids = {int(r[0]) for r in queue_rows if r[1].upper() in ("PENDING","QUEUED","RETRY","PROCESSING","RUNNING","IN_PROGRESS")}
                medal_by_id = {}
                if queue_ids:
                    id_list = ",".join(map(str, queue_ids))
                    medal_rows = _rows("crm", f"""WITH latest AS (
                        SELECT DISTINCT ON (procurement_id) procurement_id,normalized_result
                        FROM procurement_ai_assessments
                        WHERE normalized_result->>'scope'='primary_qualification.v2'
                          AND procurement_id=ANY(ARRAY[{id_list}]::bigint[])
                        ORDER BY procurement_id,started_at DESC)
                        SELECT procurement_id,coalesce(normalized_result->>'original_medal','UNSCORED')
                        FROM latest""", 10)
                    medal_by_id = {int(r[0]):r[1].upper() for r in medal_rows}
                by_medal = {}
                for procurement_id, status, is_due, valid_lease in queue_rows:
                    medal = medal_by_id.get(int(procurement_id),"UNSCORED")
                    item = by_medal.setdefault(medal,{"ready":0,"delayed_retries":0,"working_valid_lease":0,"unleased_processing":0,"failed":0,"completed":0})
                    st = status.upper()
                    if st in ("PENDING","QUEUED","RETRY"):
                        item["ready" if str(is_due).lower() in ("t","true","1") else "delayed_retries"] += 1
                    elif st in ("PROCESSING","RUNNING","IN_PROGRESS"):
                        item["working_valid_lease" if str(valid_lease).lower() in ("t","true","1") else "unleased_processing"] += 1
                    elif st in ("FAILED","ERROR","INVALID"):
                        item["failed"] += 1
                    elif st in ("COMPLETED","SUCCESS"):
                        item["completed"] += 1
                payload = {"available":True,"signal_supported":True,"source":"document_processing_queue:S13_V2_DOWNLOAD_ONLY/DOWNLOAD_ONLY",
                    "queue_jobs":active_jobs,"unique_crm_ids":len(active_queue_ids | (accepted-queued)),"working":working[0],
                    "waiting":waiting,"ready_waiting":ready[0],"delayed_retries":delayed[0],
                    "awaiting_queue_placement":awaiting_placement,"by_medal":by_medal,"unleased_processing":unleased[0],
                    "errors":errors[0],"remaining":len(active_queue_ids | (accepted-queued)),"statuses":[
                      {"state":"PROCESSING_VALID_LEASE","jobs":working[0],"unique_crm_ids":working[1]},
                      {"state":"READY","jobs":ready[0],"unique_crm_ids":ready[1]},
                      {"state":"DELAYED_RETRY","jobs":delayed[0],"unique_crm_ids":delayed[1]},
                      {"state":"PROCESSING_WITHOUT_VALID_LEASE","jobs":unleased[0],"unique_crm_ids":unleased[1]},
                      {"state":"FAILED","jobs":errors[0],"unique_crm_ids":errors[1]}],
                    "observed_at":observed,"elapsed_ms":round((time.monotonic()-t)*1000)}
            except Exception as exc:
                payload={"available":False,"signal_supported":True,"source":"document_processing_queue:S13_V2_DOWNLOAD_ONLY/DOWNLOAD_ONLY","error":type(exc).__name__,"elapsed_ms":round((time.monotonic()-t)*1000)}
        elif stage == "parse":
            parse_sql = """SELECT 'working',count(*),count(DISTINCT procurement_id)
                FROM stage5_parse_jobs WHERE upper(status)='PROCESSING'
                  AND lease_until>now() AND heartbeat_at>now()-interval '5 minutes'
                UNION ALL SELECT 'unleased_processing',count(*),count(DISTINCT procurement_id)
                FROM stage5_parse_jobs WHERE upper(status)='PROCESSING'
                  AND NOT coalesce((lease_until>now() AND heartbeat_at>now()-interval '5 minutes'),false)
                UNION ALL SELECT 'ready',count(*),count(DISTINCT procurement_id)
                FROM stage5_parse_jobs WHERE upper(status)='QUEUED' AND available_at<=now()
                UNION ALL SELECT 'delayed_retry',count(*),count(DISTINCT procurement_id)
                FROM stage5_parse_jobs WHERE upper(status)='QUEUED' AND available_at>now()
                UNION ALL SELECT 'waiting',count(*),count(DISTINCT procurement_id)
                FROM stage5_parse_jobs WHERE upper(status)='QUEUED'
                UNION ALL SELECT 'failed',count(*),count(DISTINCT procurement_id)
                FROM stage5_parse_jobs WHERE upper(status)='FAILED'
                UNION ALL SELECT 'active_total',count(*),count(DISTINCT procurement_id)
                FROM stage5_parse_jobs WHERE upper(status) IN ('QUEUED','PROCESSING')
                UNION ALL SELECT 'active_ids',0,count(DISTINCT procurement_id)
                FROM stage5_parse_jobs WHERE upper(status) IN ('QUEUED','PROCESSING')"""
            try:
                rows=_rows("document_intelligence",parse_sql,12)
                counts={r[0]:(int(r[1]),int(r[2])) for r in rows}
                working=counts.get("working",(0,0)); unleased=counts.get("unleased_processing",(0,0))
                ready=counts.get("ready",(0,0)); delayed=counts.get("delayed_retry",(0,0)); failed=counts.get("failed",(0,0))
                total=counts.get("active_total",(0,0))
                waiting=counts.get("waiting",(0,0))[1]
                payload={"available":True,"signal_supported":True,
                    "source":"stage5_parse_jobs; queue jobs and distinct CRM IDs reported separately",
                    "queue_jobs":total[0],"unique_crm_ids":total[1],
                    "working":working[1],"working_jobs":working[0],
                    "waiting":waiting,"ready_jobs":ready[0],"ready_waiting":ready[1],
                    "delayed_retries":delayed[1],"delayed_retry_jobs":delayed[0],
                    "unleased_processing":unleased[0],"errors":failed[1],"failed_jobs":failed[0],
                    "remaining":total[1],
                    "statuses":[
                      {"state":"PROCESSING_VALID_LEASE","jobs":working[0],"unique_crm_ids":working[1]},
                      {"state":"PROCESSING_WITHOUT_VALID_LEASE","jobs":unleased[0],"unique_crm_ids":unleased[1]},
                      {"state":"READY","jobs":ready[0],"unique_crm_ids":ready[1]},
                      {"state":"DELAYED_RETRY","jobs":delayed[0],"unique_crm_ids":delayed[1]},
                      {"state":"FAILED","jobs":failed[0],"unique_crm_ids":failed[1]}],
                    "observed_at":observed,"elapsed_ms":round((time.monotonic()-t)*1000)}
            except Exception as exc:
                payload={"available":False,"signal_supported":True,"source":"stage5_parse_jobs","error":type(exc).__name__,"elapsed_ms":round((time.monotonic()-t)*1000)}
        elif q:
            try:
                rows=_rows(q[0],q[1],12)
                total=next((r for r in rows if r[0]=="__TOTAL__"),None)
                groups=[{"state":r[0],"jobs":int(r[1]),"unique_crm_ids":None if len(r)<3 or r[2] in ("", "NULL") else int(r[2])} for r in rows if r[0]!="__TOTAL__"]
                active_jobs=int(total[1]) if total else sum(x["jobs"] for x in groups if x["state"].upper() not in ERROR)
                unique_ids=None if not total or len(total)<3 or total[2] in ("", "NULL") else int(total[2])
                errors=sum(x["jobs"] for x in groups if x["state"].upper() in ERROR)
                # The first three CRM sources expose no lease/heartbeat fields.
                unleased=sum(x["jobs"] for x in groups if x["state"].upper() in WORKING)
                ready=sum(x["jobs"] for x in groups if x["state"].upper() in {"PENDING","QUEUED","RETRY"})
                payload={"available":True,"signal_supported":True,"source":q[1].split(" FROM ")[1].split(" WHERE ")[0],"queue_jobs":active_jobs,"unique_crm_ids":unique_ids,"working":0,"waiting":ready,"ready_waiting":ready,"delayed_retries":0,"awaiting_queue_placement":None,"unleased_processing":unleased,"errors":errors,"remaining":unique_ids,"statuses":groups,"elapsed_ms":round((time.monotonic()-t)*1000)}
            except Exception as exc:
                payload={"available":False,"signal_supported":True,"source":q[1],"error":type(exc).__name__,"elapsed_ms":round((time.monotonic()-t)*1000)}
        else:
            payload={"available":True,"signal_supported":False,"source":"existing read-model/status evidence only","reason":UNQUEUED[stage],"queue_jobs":None,"unique_crm_ids":None,"working":None,"waiting":None,"errors":None,"remaining":None,"elapsed_ms":round((time.monotonic()-t)*1000)}
        payload["active"]=bool(payload.get("available") and payload.get("signal_supported") and ((payload.get("working") or 0)+(payload.get("waiting") or 0))>0)
        payload["observed_at"]=observed
        result[stage]=payload
    # Keep daily stage arrivals/completions and generation totals current on every 15-minute discovery.
    try:
        daily_sql="""WITH bounds AS (SELECT date_trunc('day',now() AT TIME ZONE 'Europe/Moscow') AT TIME ZONE 'Europe/Moscow' AS start_at)
        SELECT 'created',count(*),count(DISTINCT procurement_id) FROM document_processing_queue,bounds WHERE created_at>=start_at AND created_at<start_at+interval '1 day'
        UNION ALL SELECT 'completed',count(*),count(DISTINCT procurement_id) FROM document_processing_queue,bounds WHERE completed_at>=start_at AND completed_at<start_at+interval '1 day' AND upper(status) IN ('COMPLETED','SUCCESS')"""
        daily={x[0]:{"jobs":int(x[1]),"procurements":int(x[2])} for x in _rows("document_intelligence",daily_sql,10)}
        by_generation={}
        for x in _rows("document_intelligence","SELECT coalesce(pipeline_generation,'UNKNOWN'),upper(status),count(*),count(DISTINCT procurement_id) FROM document_processing_queue GROUP BY pipeline_generation,upper(status)",10):
            by_generation.setdefault(x[0],{})[x[1]]={"jobs":int(x[2]),"procurements":int(x[3])}
        result["download"]["today"]={"created":daily.get("created",{"jobs":0,"procurements":0}),"completed":daily.get("completed",{"jobs":0,"procurements":0})}
        result["download"]["by_generation"]=by_generation
    except Exception as exc:
        result["download"]["daily_available"]=False
        result["download"]["daily_error"]=type(exc).__name__

    os.makedirs(os.path.dirname(EVENT_DB),exist_ok=True)
    with sqlite3.connect(EVENT_DB,timeout=5) as db:
        _init(db)
        for stage,payload in result.items():
            old=db.execute("SELECT active FROM kiosk_stage_activity WHERE stage=?",(stage,)).fetchone()
            was_active=bool(old[0]) if old else False; active=bool(payload["active"])
            payload["queue_drained_now"]=was_active and not active
            # A transition from active to idle is itself the final stage snapshot.
            payload["final_snapshot"]=payload["queue_drained_now"]
            last_active=observed if active else None
            db.execute("INSERT INTO kiosk_stage_poll(stage,observed_at,active,payload) VALUES(?,?,?,?)",(stage,observed,int(active),json.dumps(payload,ensure_ascii=False)))
            db.execute("INSERT INTO kiosk_stage_activity(stage,active,last_payload,last_seen,last_active_at,last_drained_at) VALUES(?,?,?,?,?,?) ON CONFLICT(stage) DO UPDATE SET active=excluded.active,last_payload=excluded.last_payload,last_seen=excluded.last_seen,last_active_at=coalesce(excluded.last_active_at,kiosk_stage_activity.last_active_at),last_drained_at=CASE WHEN excluded.active=0 AND kiosk_stage_activity.active=1 THEN excluded.last_seen ELSE kiosk_stage_activity.last_drained_at END",(stage,int(active),json.dumps(payload,ensure_ascii=False),observed,last_active,observed if payload["queue_drained_now"] else None))
        db.commit()
    return {"observed_at":observed,"timezone":"Europe/Moscow","discovery_elapsed_ms":round((time.monotonic()-started)*1000),"stages":result}

def load_last_snapshot():
    try:
        with open(SNAPSHOT_FILE,encoding="utf-8") as f:return json.load(f)
    except (OSError,ValueError):return None

def save_last_snapshot(data):
    os.makedirs(os.path.dirname(SNAPSHOT_FILE),exist_ok=True)
    tmp=SNAPSHOT_FILE+".tmp"
    with open(tmp,"w",encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,separators=(",",":"));f.flush();os.fsync(f.fileno())
    os.replace(tmp,SNAPSHOT_FILE)

def stage_freshness(data, discovery, metrics_module=None):
    old=data.get("monitoring") or {}; prior=old.get("stages") or {}
    stages=discovery.get("stages") or {}
    # Daily throughput uses operation timestamps and must refresh on discovery-only polls.
    # The metrics module resolves the date in Europe/Moscow; the live backlog is preserved.
    if metrics_module is not None:
        refresh_daily = getattr(metrics_module, "refresh_daily_operations", None)
        if callable(refresh_daily):
            data["daily_operations"] = refresh_daily()
        else:
            data["daily_operations"] = {
                "available": False,
                "reason": "daily operation source is unavailable",
                "stages": {},
            }
    # Freeze the opening backlog once per MSK day; current queue values continue to refresh.
    opening_day = (data.get("daily_operations") or {}).get("date") or datetime.now(TZ).date().isoformat()
    opening = freeze_daily_opening_balances(discovery, opening_day)
    daily_stages = (data.setdefault("daily_operations", {}).setdefault("stages", {}))
    for stage_name in STAGES:
        stage_daily = daily_stages.setdefault(stage_name, {})
        stage_daily["opening_balance"] = opening.get(stage_name)
        opening_count = stage_daily.get("opening_balance")
        new_today = stage_daily.get("incoming")
        if (isinstance(opening_count, int) and not isinstance(opening_count, bool)
                and isinstance(new_today, int) and not isinstance(new_today, bool)
                and opening_count >= 0 and new_today >= 0):
            stage_daily["incoming_total"] = opening_count + new_today
        else:
            stage_daily["incoming_total"] = None
    data["daily_operations"]["opening_balance_captured_for"] = opening_day

    # Refresh the cumulative pipeline workset from this same poll's source snapshot.
    # The selector is intentionally not rerun here; new memberships are admitted on full snapshots.
    if metrics_module is not None and data.get("stage_worksets",{}).get("available"):
        refreshed=metrics_module.refresh_stage_worksets(data["stage_worksets"])
        data["stage_worksets"]=refreshed
        if refreshed.get("available") and refreshed.get("refresh_available",True):
            pipeline_event=refreshed.get("events")
            if pipeline_event is not None:
                data.setdefault("events",{})["pipeline"]={**(data.get("events",{}).get("pipeline") or {}),"stages":pipeline_event,"scope":"main_pipeline"}
            data["stage_accumulated"]={k:v.get("passed") for k,v in refreshed.get("stages",{}).items()}
            if "primary" in data["stage_accumulated"]:
                data["stage_accumulated"]["primary"]=refreshed["stages"].get("primary",{}).get("accepted_results")
            data["primary"]["medals"]=refreshed["stages"].get("primary",{}).get("medals")
    # Feed the existing stage cards from authoritative live queue/status values.
    stage_counts=data.get("stages") or {}
    for name in ("sync","admission","primary","download"):
        live=stages.get(name) or {}; item=stage_counts.get(name)
        if item is not None and live.get("available") and live.get("signal_supported"):
            item["working"]=live.get("working",0)
            item["waiting"]=live.get("waiting",0)
            item["error"]=live.get("errors",0)
            item["waiting_breakdown"]={"ready":live.get("ready_waiting"),"delayed_retries":live.get("delayed_retries"),"awaiting_queue_placement":live.get("awaiting_queue_placement")}
            item["unleased_processing"]=live.get("unleased_processing",0)
    for name,p in stages.items():
        prior_item=prior.get(name,{})
        for key in ("arrived_today","completed_today","last_full_snapshot_at","last_successful_poll_at","last_successful_payload","analytical","last_analytical_poll_at"):
            p[key]=prior_item.get(key)
        p["delta_previous_snapshot"]={"queue_jobs":None if prior_item.get("queue_jobs") is None or p.get("queue_jobs") is None else p["queue_jobs"]-prior_item["queue_jobs"],"unique_crm_ids":None if prior_item.get("unique_crm_ids") is None or p.get("unique_crm_ids") is None else p["unique_crm_ids"]-prior_item["unique_crm_ids"]}
        if p.get("available") and p.get("signal_supported"):
            p["last_successful_poll_at"]=p.get("observed_at")
            p["last_analytical_poll_at"]=p.get("observed_at")
            p["analytical"]={k:p.get(k) for k in ("observed_at","queue_jobs","unique_crm_ids","working","waiting","errors","remaining","statuses","elapsed_ms")}
            p["last_successful_payload"]={k:v for k,v in p.items() if k not in ("last_successful_payload",)}
            p["state"]="PROCESSING" if p.get("working") else ("WAITING" if p.get("waiting") else ("UNLEASED" if p.get("unleased_processing") else ("ERROR" if p.get("errors") else "IDLE")))
        elif p.get("available") and not p.get("signal_supported"):
            p["state"]="NOT_EXPOSED"
        elif prior_item.get("last_successful_payload"):
            p["stale"]=True
            p["latest_error"]={"observed_at":p.get("observed_at"),"error":p.get("error")}
            p.update({k:v for k,v in prior_item["last_successful_payload"].items() if k not in ("error","available")})
            p["available"]=False
            p["analytical"]=prior_item.get("analytical")
            p["state"]="STALE"
        else:
            p["state"]="ERROR"
    download=stages.get("download",{})
    if data.get("documents_global") and download.get("today") is not None:
        docs=data["documents_global"]
        docs["today"]=download["today"]
        docs["by_generation"]=download.get("by_generation",{})
        # The existing kiosk template reads these summary keys for stage 4.
        # Project them from DOWNLOAD_ONLY so historical V4 PROCESSING rows do not leak in.
        status_counts={x.get("state"):x for x in download.get("statuses",[])}
        working=status_counts.get("PROCESSING_VALID_LEASE",{})
        unleased=status_counts.get("PROCESSING_WITHOUT_VALID_LEASE",{})
        ready=status_counts.get("READY",{})
        delayed=status_counts.get("DELAYED_RETRY",{})
        failed=status_counts.get("FAILED",{})
        docs["PROCESSING"]={"jobs":int(working.get("jobs",0))+int(unleased.get("jobs",0)),
            "procurements":int(working.get("unique_crm_ids",0) or 0)+int(unleased.get("unique_crm_ids",0) or 0),
            "valid_lease":int(working.get("jobs",0)),"fresh_heartbeat":int(working.get("jobs",0))}
        docs["FAILED"]={"jobs":int(failed.get("jobs",0)),"procurements":int(failed.get("unique_crm_ids",0) or 0),"valid_lease":0,"fresh_heartbeat":0}
        docs["__ACTIVE_TOTAL__"]={"jobs":int(working.get("jobs",0))+int(unleased.get("jobs",0))+int(ready.get("jobs",0))+int(delayed.get("jobs",0)),
            "procurements":int(working.get("unique_crm_ids",0) or 0)+int(unleased.get("unique_crm_ids",0) or 0)+int(ready.get("unique_crm_ids",0) or 0)+int(delayed.get("unique_crm_ids",0) or 0)}
    data["monitoring"]={**discovery,"stages":stages,"active_stage_poll_interval_minutes":15,"queue_discovery_interval_minutes":15}
    return data


def _opening_balance_key(day: str, stage: str) -> str:
    return f"daily_opening:{day}:{stage}"


def freeze_daily_opening_balances(discovery: dict, day: str | None = None) -> dict:
    """Persist each stage's first authoritative backlog count for an MSK day.

    Unsupported or failed sources remain unknown and are not frozen as zero. Existing
    values are immutable for that day, so later queue transitions cannot rewrite the
    opening balance.
    """
    day = day or datetime.now(TZ).date().isoformat()
    stages = discovery.get("stages") or {}
    result = {}
    os.makedirs(os.path.dirname(EVENT_DB), exist_ok=True)
    with sqlite3.connect(EVENT_DB, timeout=5) as db:
        _init(db)
        for stage in STAGES:
            key = _opening_balance_key(day, stage)
            row = db.execute("SELECT value FROM kiosk_monitor_meta WHERE key=?", (key,)).fetchone()
            next_day = (datetime.fromisoformat(day).date() + timedelta(days=1)).isoformat()
            first = db.execute(
                "SELECT observed_at,payload FROM kiosk_stage_poll "
                "WHERE stage=? AND observed_at>=? AND observed_at<? ORDER BY observed_at,id LIMIT 1",
                (stage, f"{day}T00:00:00", f"{next_day}T00:00:00"),
            ).fetchone()
            first_payload = {}
            if first:
                try:
                    first_payload = json.loads(first[1])
                except (TypeError, ValueError):
                    first_payload = {}
            first_count = first_payload.get("remaining")
            first_valid = (first_payload.get("available") and first_payload.get("signal_supported")
                           and isinstance(first_count, int) and first_count >= 0)
            if row:
                try:
                    previous = json.loads(row[0])
                except (TypeError, ValueError):
                    previous = {}
                # Correct the initial implementation's mid-day capture once, using the
                # earliest persisted authoritative observation for this MSK date.
                if first_valid and first[0] and first[0] < (previous.get("captured_at") or ""):
                    previous = {"count": first_count, "captured_at": first[0],
                                "source": first_payload.get("source")}
                    db.execute("UPDATE kiosk_monitor_meta SET value=? WHERE key=?",
                               (json.dumps(previous, ensure_ascii=False, separators=(",", ":")), key))
                result[stage] = previous.get("count")
                continue
            payload = first_payload if first_valid else (stages.get(stage) or {})
            count = payload.get("remaining")
            if (payload.get("available") and payload.get("signal_supported")
                    and isinstance(count, int) and count >= 0):
                captured_at = first[0] if first_valid else payload.get("observed_at")
                value = {"count": count, "captured_at": captured_at, "source": payload.get("source")}
                db.execute("INSERT INTO kiosk_monitor_meta(key,value) VALUES(?,?)",
                           (key, json.dumps(value, ensure_ascii=False, separators=(",", ":"))))
                result[stage] = count
            else:
                result[stage] = None
        db.commit()
    return result


def run_immediate_refresh(metrics_module, reason="startup"):
    """Refresh and persist a complete kiosk snapshot, ignoring timer slots/windows."""
    started = time.monotonic()
    now = datetime.now(TZ)
    data = metrics_module.collect_metrics(force=True)
    discovery = discover_and_poll(full_data=data)
    data = stage_freshness(data, discovery, metrics_module)
    stages = data.get("monitoring", {}).get("stages", {})
    for name in STAGES:
        stage_event = (data.get("events", {}).get("pipeline", {}).get("stages", {}).get(name) or {})
        if name in stages:
            stages[name]["last_full_snapshot_at"] = now.isoformat(timespec="seconds")
            stages[name]["arrived_today"] = stage_event.get("arrived_today")
            stages[name]["completed_today"] = stage_event.get("completed_today")
    data.setdefault("monitoring", {}).update({
        "last_full_snapshot_at": now.isoformat(timespec="seconds"),
        "full_snapshot_elapsed_ms": round((time.monotonic() - started) * 1000),
        "timezone": "Europe/Moscow", "refresh_trigger": reason,
    })
    save_last_snapshot(data)
    return {"kind": "immediate_full", "reason": reason,
            "elapsed_ms": data["monitoring"]["full_snapshot_elapsed_ms"],
            "captured_at": data.get("captured_at")}


def resume_gap_detected(previous_wall, previous_mono, current_wall, current_mono, threshold=60):
    """Detect suspend/resume when wall time advances materially more than monotonic time."""
    return ((current_wall - previous_wall) - (current_mono - previous_mono)) > threshold


def _slot_key(now):
    local=now.astimezone(TZ)
    minute=(local.minute//15)*15
    return local.strftime("%Y%m%dT%H")+f"{minute:02d}"


def _slot_seen(slot):
    os.makedirs(os.path.dirname(EVENT_DB),exist_ok=True)
    with sqlite3.connect(EVENT_DB,timeout=5) as db:
        _init(db)
        row=db.execute("SELECT value FROM kiosk_monitor_meta WHERE key='last_completed_slot'").fetchone()
        return bool(row and row[0]==slot)


def _mark_slot(slot):
    with sqlite3.connect(EVENT_DB,timeout=5) as db:
        _init(db)
        db.execute("INSERT INTO kiosk_monitor_meta(key,value) VALUES('last_completed_slot',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(slot,))
        db.commit()


def run_scheduled_refresh(metrics_module):
    """One bounded poll per 15-minute slot; full snapshot takes precedence at base slots."""
    now=datetime.now(TZ)
    slot=_slot_key(now)
    is_day_rollover=now.hour==0 and now.minute<15
    if not in_monitor_window(now) and not is_day_rollover:
        return {"kind":"outside_window","observed_at":now.isoformat(timespec="seconds")}
    if _slot_seen(slot):
        return {"kind":"duplicate_skipped","slot":slot,"observed_at":now.isoformat(timespec="seconds")}
    if is_base_snapshot_time(now) or is_day_rollover:
        started=time.monotonic()
        data=metrics_module.collect_metrics(force=True)
        discovery=discover_and_poll(full_data=data)
        elapsed=round((time.monotonic()-started)*1000)
        data=stage_freshness(data,discovery,metrics_module)
        stages=data["monitoring"]["stages"]
        for name in STAGES:
            stages[name]["last_full_snapshot_at"]=now.isoformat(timespec="seconds")
            stages[name]["arrived_today"]=(data.get("events",{}).get("pipeline",{}).get("stages",{}).get(name) or {}).get("arrived_today")
            stages[name]["completed_today"]=(data.get("events",{}).get("pipeline",{}).get("stages",{}).get(name) or {}).get("completed_today")
        data["monitoring"].update({"last_full_snapshot_at":now.isoformat(timespec="seconds"),"full_snapshot_elapsed_ms":elapsed,"timezone":"Europe/Moscow"})
        save_last_snapshot(data)
        _mark_slot(slot)
        return {"kind":"full","elapsed_ms":elapsed,"captured_at":data.get("captured_at")}
    discovery=discover_and_poll()
    data=load_last_snapshot() or {}
    if data:
        data=stage_freshness(data,discovery,metrics_module)
        save_last_snapshot(data)
    _mark_slot(slot)
    return {"kind":"discovery","elapsed_ms":discovery["discovery_elapsed_ms"],"observed_at":discovery["observed_at"],"stages":discovery["stages"]}
