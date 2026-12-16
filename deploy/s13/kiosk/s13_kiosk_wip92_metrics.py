"""Read-only WIP-9.2.1 kiosk pipeline metrics with a durable observed-transition journal."""
from __future__ import annotations
import json, os, sqlite3, subprocess, time
from datetime import datetime
from zoneinfo import ZoneInfo

_CACHE = {"at": 0, "data": None}
TZ = ZoneInfo("Europe/Moscow")
EVENT_DB = "/var/lib/crm-system-health/kiosk-stage-events.sqlite3"
CRM_SQL = r"""
WITH cohort AS (
 SELECT p.id, CASE WHEN p.source_table LIKE '%44%' THEN 'LAW44' WHEN p.source_table LIKE '%223%' THEN 'LAW223' ELSE 'UNKNOWN' END law,
        coalesce(a.admission_state,'UNKNOWN') admission,
        coalesce(a.admission_policy_version,'') policy,
        coalesce(p.ai_assessment_status,'UNASSESSED') ai_state,
        coalesce(p.crm_stage,'UNKNOWN') crm_stage,
        coalesce(p.award_status,'UNKNOWN') award_status
 FROM crm_procurements p LEFT JOIN crm_procurement_scope_authority a ON a.procurement_id=p.id
 WHERE p.crm_created_at >= current_date AND p.crm_created_at < current_date + interval '1 day'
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
 SELECT DISTINCT ON(procurement_id) procurement_id,status,attempt_count,coalesce(completed_at,started_at,created_at) event_at,started_at,worker_id,lease_expires_at,heartbeat_at
 FROM document_processing_queue WHERE procurement_id=ANY(ARRAY[IDS]::bigint[]) ORDER BY procurement_id,coalesce(completed_at,started_at,created_at) DESC,id DESC
), parsed AS (SELECT procurement_id,count(*) rows FROM structured_estimate_rows WHERE procurement_id=ANY(ARRAY[IDS]::bigint[]) GROUP BY procurement_id),
 norm AS (SELECT DISTINCT ON(procurement_id) procurement_id,status,coverage_complete,updated_at FROM estimate_row_normalization_procurements WHERE procurement_id=ANY(ARRAY[IDS]::bigint[]) ORDER BY procurement_id,updated_at DESC,run_id DESC)
SELECT ids.id,coalesce(q.status,''),coalesce(q.attempt_count,0),coalesce(q.event_at::text,''),coalesce(q.started_at::text,''),coalesce(q.worker_id::text,''),coalesce(q.lease_expires_at::text,''),coalesce(q.heartbeat_at::text,''),coalesce(p.rows,0),coalesce(n.status,''),coalesce(n.coverage_complete,false),coalesce(n.updated_at::text,'')
FROM unnest(ARRAY[IDS]::bigint[]) ids(id) LEFT JOIN q ON q.procurement_id=ids.id LEFT JOIN parsed p ON p.procurement_id=ids.id LEFT JOIN norm n ON n.procurement_id=ids.id ORDER BY ids.id
"""

def _psql(db, sql, timeout=18):
    p = subprocess.run(["runuser","-u","postgres","--","psql","-X","-q","-A","-t","-F","|","-d",db,"-v","ON_ERROR_STOP=1","-c",sql],capture_output=True,text=True,timeout=timeout,check=True)
    return [line.split("|") for line in p.stdout.splitlines() if "|" in line]

def _event_journal(records):
    now = datetime.now(TZ).isoformat(timespec="seconds")
    os.makedirs(os.path.dirname(EVENT_DB),exist_ok=True)
    with sqlite3.connect(EVENT_DB,timeout=3) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE IF NOT EXISTS stage_state(procurement_id INTEGER,stage TEXT,state TEXT,law TEXT,first_seen TEXT,last_seen TEXT,PRIMARY KEY(procurement_id,stage))")
        db.execute("CREATE TABLE IF NOT EXISTS stage_event(id INTEGER PRIMARY KEY,procurement_id INTEGER,stage TEXT,old_state TEXT,new_state TEXT,observed_at TEXT,law TEXT,kind TEXT)")
        for r in records:
            for stage,state in r["stages"].items():
                old=db.execute("SELECT state FROM stage_state WHERE procurement_id=? AND stage=?",(r["id"],stage)).fetchone()
                if old is None:
                    db.execute("INSERT INTO stage_state VALUES(?,?,?,?,?,?)",(r["id"],stage,state,r["law"],now,now))
                    db.execute("INSERT INTO stage_event(procurement_id,stage,old_state,new_state,observed_at,law,kind) VALUES(?,?,?,?,?,?,?)",(r["id"],stage,"",state,now,r["law"],"BASELINE"))
                elif old[0] != state:
                    db.execute("UPDATE stage_state SET state=?,law=?,last_seen=? WHERE procurement_id=? AND stage=?",(state,r["law"],now,r["id"],stage))
                    db.execute("INSERT INTO stage_event(procurement_id,stage,old_state,new_state,observed_at,law,kind) VALUES(?,?,?,?,?,?,?)",(r["id"],stage,old[0],state,now,r["law"],"OBSERVED_TRANSITION"))
                else:
                    db.execute("UPDATE stage_state SET last_seen=?,law=? WHERE procurement_id=? AND stage=?",(now,r["law"],r["id"],stage))
        db.commit()
        counts=db.execute("SELECT stage,count(*) FROM stage_event WHERE kind='OBSERVED_TRANSITION' AND observed_at>=? GROUP BY stage",(now[:10]+"T00:00:00",)).fetchall()
        first=db.execute("SELECT min(observed_at) FROM stage_event").fetchone()[0]
    return {k:int(v) for k,v in counts},first

def collect_metrics():
    if _CACHE["data"] is not None and time.monotonic()-_CACHE["at"]<30: return _CACHE["data"]
    try:
        rows=_psql("crm",CRM_SQL,20)
        ids=[int(r[0]) for r in rows]
        docs={}
        if ids:
            drows=_psql("document_intelligence",DOC_SQL.replace("IDS",",".join(map(str,ids))),18)
            for x in drows:
                docs[int(x[0])] = {"queue":x[1].upper(),"attempts":int(x[2] or 0),"queue_updated":x[3],"started":x[4],"worker":x[5],"lease":x[6],"heartbeat":x[7],"rows":int(x[8] or 0),"normalization":x[9].upper(),"coverage":x[10].lower() in ("true","t","1"),"normalization_updated":x[11]}
        counts={}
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
            if d.get("rows",0)>0: parse_state="DONE"
            elif qstate in ("COMPLETED","SUCCESS","FAILED"): parse_state="ERROR"
            elif qstate in ("PROCESSING","RUNNING"): parse_state="RUNNING"
            else: parse_state="NOT_RECEIVED"
            cat_state="DONE" if current else ("NOT_RECEIVED" if not d.get("rows",0) else "DISABLED")
            norm=d.get("normalization","")
            norm_state=norm if norm else ("NOT_RECEIVED" if not d.get("rows",0) else "DISABLED")
            crm_state="ACTIVE" if active else ("NOT_RECEIVED" if not current else "WAITING")
            rdict={"id":pid,"law":law,"stages":{
              "sync":"PRESENT","admission":r[2].upper() if r[3]=="BUSINESS_RESEARCH_ADMISSION_V2" else "UNKNOWN",
              "primary":pstate,"download":qstate,"parse":parse_state,
              "category":cat_state,"normalization":norm_state,"crm":crm_state}}
            rdict["document"]=d; records_stage=rdict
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
        events,first=_event_journal([{
          "id":int(r[0]),"law":r[1] or "UNKNOWN","stages":{
           "sync":"PRESENT","admission":r[2].upper() if r[3]=="BUSINESS_RESEARCH_ADMISSION_V2" else "UNKNOWN",
           "primary":"INVALID" if r[9].upper()=="INVALID" else (r[7].upper() or "WAITING"),"download":docs.get(int(r[0]),{}).get("queue") or "WAITING",
           "parse":"DONE" if docs.get(int(r[0]),{}).get("rows",0)>0 else "WAITING",
           "category":"DONE" if int(r[11] or 0)>0 else "WAITING",
           "normalization":docs.get(int(r[0]),{}).get("normalization") or "WAITING",
           "crm":"ACTIVE" if int(r[12] or 0)>0 else "WAITING"}}
          for r in rows])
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
        data={"available":True,"captured_at":datetime.now(TZ).isoformat(timespec="seconds"),"source":"crm_procurements distinct canonical CRM IDs created today; current status snapshot","cohort":{"unique":len(rows),"laws":laws},"stages":counts,"primary":{"medals":medal,"quality_gate":gate,"review":gate.get("REVIEW",0),"working":working,"waiting":waiting,"errors":errors,"retries":retries,"done":len(rows)-working-waiting-errors},"events":{"observed_today":events,"history_from":first,"older_history":"UNKNOWN_BEFORE_MONITOR_ACTIVATION"},"records":rows,"documents":docs}
        try:
            with sqlite3.connect("file:/var/lib/crm-system-health/history.sqlite3?mode=ro",uri=True,timeout=2) as hdb:
                hdb.row_factory=sqlite3.Row
                points=hdb.execute("SELECT ts,value AS cpu_pct FROM metric_samples WHERE host_id='S13' AND metric='cpu_pct' AND ts>=strftime('%s','now')-900 ORDER BY ts").fetchall()
                data["cpu_history"]={"points":[[float(x["ts"]),float(x["cpu_pct"])] for x in points],"coverage_sec":max(0,int(time.time()-points[0]["ts"])) if points else 0,"source":"existing crm-system-health-collector history.sqlite3"}
        except Exception:
            data["cpu_history"]={"points":[],"coverage_sec":0,"available":False}
        try:
            data["documents_global"]={}
            for x in _psql("document_intelligence", "SELECT status,count(1),count(DISTINCT procurement_id),count(1) FILTER(WHERE lease_expires_at>now()),count(1) FILTER(WHERE heartbeat_at>now()-interval '5 minutes') FROM document_processing_queue GROUP BY status",10):
                data["documents_global"][x[0].upper()]={"jobs":int(x[1]),"procurements":int(x[2]),"valid_lease":int(x[3]),"fresh_heartbeat":int(x[4])}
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
        _CACHE.update({"at":time.monotonic(),"data":data}); return data
    except Exception as e:
        return {"available":False,"error":type(e).__name__}
