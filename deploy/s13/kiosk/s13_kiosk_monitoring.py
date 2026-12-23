"""Scheduling and durable observations for the existing S13 kiosk analytics timer."""
from __future__ import annotations
import json, os, sqlite3, subprocess, time
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Moscow")
EVENT_DB = "/var/lib/crm-system-health/kiosk-stage-events.sqlite3"
SNAPSHOT_FILE = "/var/lib/crm-system-health/kiosk-analytics.json"
BASE_WEEKDAY = {(0,0),(7,0),(8,0),(9,0),(10,0),(11,0),(12,0),(14,0),(16,0),(22,0)}
BASE_WEEKEND = {(0,0),(10,0),(11,0),(12,0),(14,0),(16,0),(22,0)}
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
 "parse": "No separate parse queue exists in the inspected runtime; document results are terminal evidence, not an active queue.",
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
        if stage == "download" and full_data is not None and isinstance(full_data.get("documents_global"), dict) and full_data["documents_global"].get("available") is not False:
            # Reuse the authoritative document queue already queried by the full snapshot.
            global_docs=full_data["documents_global"]
            active_total=global_docs.get("__ACTIVE_TOTAL__") or {}
            groups=[]
            for state, item in global_docs.items():
                if state == "__ACTIVE_TOTAL__":
                    continue
                if not isinstance(item, dict) or not item.get("jobs") or state.upper() not in ACTIVE:
                    continue
                groups.append({"state":state.upper(),"jobs":int(item["jobs"]),"unique_crm_ids":int(item["procurements"]) if item.get("procurements") is not None else None})
            active_jobs=sum(x["jobs"] for x in groups)
            working=sum(x["jobs"] for x in groups if x["state"] in WORKING)
            errors=sum(x["jobs"] for x in groups if x["state"] in ERROR)
            unique_ids=active_total.get("procurements")
            payload={"available":True,"signal_supported":True,"source":"documents_global from full analytics snapshot","queue_jobs":int(active_total.get("jobs",active_jobs)),"unique_crm_ids":int(unique_ids) if unique_ids is not None else None,"working":working,"waiting":max(0,int(active_total.get("jobs",active_jobs))-working),"errors":errors,"remaining":int(active_total.get("jobs",active_jobs)),"statuses":groups,"elapsed_ms":0,"reused_full_snapshot":True}
        elif q:
            try:
                rows=_rows(q[0],q[1],12)
                total=next((r for r in rows if r[0]=="__TOTAL__"),None)
                groups=[{"state":r[0],"jobs":int(r[1]),"unique_crm_ids":None if len(r)<3 or r[2] in ("", "NULL") else int(r[2])} for r in rows if r[0]!="__TOTAL__"]
                active_jobs=int(total[1]) if total else sum(x["jobs"] for x in groups if x["state"].upper() not in ERROR)
                unique_ids=None if not total or len(total)<3 or total[2] in ("", "NULL") else int(total[2])
                working=sum(x["jobs"] for x in groups if x["state"].upper() in WORKING)
                errors=sum(x["jobs"] for x in groups if x["state"].upper() in ERROR)
                payload={"available":True,"signal_supported":True,"source":q[1].split(" FROM ")[1].split(" WHERE ")[0],"queue_jobs":active_jobs,"unique_crm_ids":unique_ids,"working":working,"waiting":max(0,active_jobs-working),"errors":errors,"remaining":active_jobs,"statuses":groups,"elapsed_ms":round((time.monotonic()-t)*1000)}
            except Exception as exc:
                payload={"available":False,"signal_supported":True,"source":q[1],"error":type(exc).__name__,"elapsed_ms":round((time.monotonic()-t)*1000)}
        else:
            payload={"available":True,"signal_supported":False,"source":"existing read-model/status evidence only","reason":UNQUEUED[stage],"queue_jobs":None,"unique_crm_ids":None,"working":None,"waiting":None,"errors":None,"remaining":None,"elapsed_ms":round((time.monotonic()-t)*1000)}
        payload["active"]=bool(payload.get("available") and payload.get("signal_supported") and (payload.get("queue_jobs") or 0)>0)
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

def stage_freshness(data, discovery):
    old=data.get("monitoring") or {}; prior=old.get("stages") or {}
    stages=discovery.get("stages") or {}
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
            p["state"]="PROCESSING" if p.get("working") else ("WAITING" if p.get("queue_jobs") else "IDLE")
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
        data["documents_global"]["today"]=download["today"]
        data["documents_global"]["by_generation"]=download.get("by_generation",{})
    data["monitoring"]={**discovery,"stages":stages,"active_stage_poll_interval_minutes":15,"queue_discovery_interval_minutes":15}
    return data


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
        data=stage_freshness(data,discovery)
        stages=data["monitoring"]["stages"]
        for name in STAGES:
            stages[name]["last_full_snapshot_at"]=now.isoformat(timespec="seconds")
            stages[name]["arrived_today"]=(data.get("events",{}).get("workset",{}).get("stages",{}).get(name) or {}).get("arrived_today")
            stages[name]["completed_today"]=(data.get("events",{}).get("workset",{}).get("stages",{}).get(name) or {}).get("completed_today")
        data["monitoring"].update({"last_full_snapshot_at":now.isoformat(timespec="seconds"),"full_snapshot_elapsed_ms":elapsed,"timezone":"Europe/Moscow"})
        save_last_snapshot(data)
        _mark_slot(slot)
        return {"kind":"full","elapsed_ms":elapsed,"captured_at":data.get("captured_at")}
    discovery=discover_and_poll()
    data=load_last_snapshot() or {}
    if data:
        data=stage_freshness(data,discovery)
        save_last_snapshot(data)
    _mark_slot(slot)
    return {"kind":"discovery","elapsed_ms":discovery["discovery_elapsed_ms"],"observed_at":discovery["observed_at"],"stages":discovery["stages"]}
