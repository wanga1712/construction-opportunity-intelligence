"""Targeted current backlog snapshot for the WIP-9.3 recovery manifest."""
import json, os, subprocess, time
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

MANIFEST = "/var/lib/crm-system-health/wip93/recovery-manifest-20261216.jsonl"
_CACHE = {"at": 0.0, "data": None}
_WORKSET_STAGE_RECORDS = []
TZ = ZoneInfo("Europe/Moscow")

def _rows(db, sql, timeout=30):
    p = subprocess.run(["runuser", "-u", "postgres", "--", "psql", "-X", "-q", "-A", "-t", "-F", "|", "-d", db, "-v", "ON_ERROR_STOP=1", "-c", sql], capture_output=True, text=True, timeout=timeout, check=True)
    return [x.split("|") for x in p.stdout.splitlines() if "|" in x]

def _manifest():
    records = []
    with open(MANIFEST, encoding="utf-8") as f:
        for line in f:
            try:
                x = json.loads(line)
                if isinstance(x.get("crm_id"), int): records.append(x)
            except (ValueError, TypeError):
                continue
    return records

def _groups():
    if _CACHE["data"] is not None and time.monotonic() - _CACHE["at"] < 900:
        return _CACHE["data"]
    started=time.monotonic()
    manifest = _manifest()
    by_id = {int(x["crm_id"]): x for x in manifest}
    ids = list(by_id)
    current = {}
    for i in range(0, len(ids), 2000):
        chunk = ids[i:i+2000]
        arr = ",".join(map(str, chunk))
        sql = "SELECT p.id,CASE WHEN p.source_table LIKE '%44%' THEN 'LAW44' WHEN p.source_table LIKE '%223%' THEN 'LAW223' ELSE 'UNKNOWN' END,coalesce(a.source_lifecycle,''),coalesce(p.award_status,''),coalesce(p.crm_stage,''),coalesce(p.end_date::text,''),coalesce(a.procurement_scope_type,''),coalesce(a.admission_state,''),coalesce(p.contract_signed_at::text,''),coalesce(p.delivery_end_date::text,'') FROM crm_procurements p LEFT JOIN crm_procurement_scope_authority a ON a.procurement_id=p.id WHERE p.id=ANY(ARRAY["+arr+"]::bigint[])"
        for r in _rows("crm", sql, 30):
            current[int(r[0])] = {"law":r[1],"lifecycle":r[2].upper(),"award":r[3].lower(),"stage":r[4].lower(),"end":r[5],"scope":r[6].upper(),"admission":r[7].upper(),"signed":r[8],"delivery_end":r[9]}
    docs = {}
    for i in range(0, len(ids), 2000):
        chunk = ids[i:i+2000]; arr = ",".join(map(str, chunk))
        sql = "WITH q AS (SELECT DISTINCT ON(procurement_id) procurement_id,status,coalesce(completed_at,started_at,created_at) ev,lease_expires_at,heartbeat_at FROM document_processing_queue WHERE procurement_id=ANY(ARRAY["+arr+"]::bigint[]) ORDER BY procurement_id,coalesce(completed_at,started_at,created_at) DESC,id DESC), r AS (SELECT procurement_id,count(*) n FROM structured_estimate_rows WHERE procurement_id=ANY(ARRAY["+arr+"]::bigint[]) GROUP BY procurement_id), n AS (SELECT DISTINCT ON(procurement_id) procurement_id,status,coverage_complete FROM estimate_row_normalization_procurements WHERE procurement_id=ANY(ARRAY["+arr+"]::bigint[]) ORDER BY procurement_id,updated_at DESC,run_id DESC) SELECT x.id,coalesce(q.status,''),coalesce(q.lease_expires_at::text,''),coalesce(q.heartbeat_at::text,''),coalesce(r.n,0),coalesce(n.status,''),coalesce(n.coverage_complete::text,'') FROM unnest(ARRAY["+arr+"]::bigint[]) x(id) LEFT JOIN q ON q.procurement_id=x.id LEFT JOIN r ON r.procurement_id=x.id LEFT JOIN n ON n.procurement_id=x.id"
        for r in _rows("document_intelligence", sql, 45):
            docs[int(r[0])] = {"q":r[1].upper(),"lease":r[2],"hb":r[3],"rows":int(r[4]),"norm":r[5].upper(),"coverage":r[6].lower() in ("true","t","1")}
    cats = set()
    projected = set()
    for i in range(0, len(ids), 2000):
        chunk=ids[i:i+2000]; arr=",".join(map(str,chunk))
        sql="SELECT DISTINCT procurement_id,'X' FROM crm_procurement_category_opportunities WHERE procurement_id=ANY(ARRAY["+arr+"]::bigint[]) AND status='CURRENT'"
        cats.update(int(r[0]) for r in _rows("crm",sql,25))
        sql="SELECT DISTINCT procurement_id,'X' FROM crm_procurement_category_opportunities WHERE procurement_id=ANY(ARRAY["+arr+"]::bigint[]) AND status='CURRENT' AND commercial_state='ACTIVE' AND confirmed_at IS NOT NULL AND commercial_category_code IS NOT NULL"
        projected.update(int(r[0]) for r in _rows("crm",sql,25))
    actual_ids=set()
    ready_sql="SELECT DISTINCT procurement_id,'X' FROM crm_procurement_category_opportunities WHERE status='CURRENT' AND commercial_state='ACTIVE' AND confirmed_at IS NOT NULL AND commercial_category_code IS NOT NULL"
    actual_ids.update(int(r[0]) for r in _rows("crm",ready_sql,30))
    extra=actual_ids-set(current)
    for i in range(0,len(extra),2000):
        chunk=list(extra)[i:i+2000]; arr=",".join(map(str,chunk))
        sql="SELECT p.id,CASE WHEN p.source_table LIKE '%44%' THEN 'LAW44' WHEN p.source_table LIKE '%223%' THEN 'LAW223' ELSE 'UNKNOWN' END,coalesce(a.source_lifecycle,''),coalesce(p.award_status,''),coalesce(p.crm_stage,''),coalesce(p.end_date::text,''),coalesce(a.procurement_scope_type,''),coalesce(a.admission_state,''),coalesce(p.contract_signed_at::text,''),coalesce(p.delivery_end_date::text,'') FROM crm_procurements p LEFT JOIN crm_procurement_scope_authority a ON a.procurement_id=p.id WHERE p.id=ANY(ARRAY["+arr+"]::bigint[])"
        for r in _rows("crm",sql,25): current[int(r[0])] = {"law":r[1],"lifecycle":r[2].upper(),"award":r[3].lower(),"stage":r[4].lower(),"end":r[5],"scope":r[6].upper(),"admission":r[7].upper(),"signed":r[8],"delivery_end":r[9]}
    for i in range(0,len(extra),2000):
        chunk=list(extra)[i:i+2000]; arr=",".join(map(str,chunk))
        sql="SELECT DISTINCT ON(procurement_id) procurement_id,status,coverage_complete FROM estimate_row_normalization_procurements WHERE procurement_id=ANY(ARRAY["+arr+"]::bigint[]) ORDER BY procurement_id,updated_at DESC,run_id DESC"
        for r in _rows("document_intelligence",sql,25): docs[int(r[0])] = {"q":"","lease":"","hb":"","rows":0,"norm":r[1].upper(),"coverage":r[2].lower() in ("true","t","1")}
    now = datetime.now(TZ)
    totals = {k:{"total":0,"by_law":{"LAW44":0,"LAW223":0,"UNKNOWN":0},"lifecycle":{"trading":0,"execution":0,"waiting_outcome":0,"expired":0,"unknown":0}} for k in ("download_parse_pending","parsed_estimate_rows","parsed_category_pending","category_normalization_pending","normalized_projection_pending","fully_ready")}
    totals["category_no_targets"]={"total":0,"by_law":{"LAW44":0,"LAW223":0,"UNKNOWN":0},"lifecycle":{"trading":0,"execution":0,"waiting_outcome":0,"expired":0,"unknown":0}}
    groups={"download_parse_pending":set(),"parsed_estimate_rows":set(),"parsed_category_pending":set(),"category_normalization_pending":set(),"normalized_projection_pending":set(),"fully_ready":set(),"category_no_targets":set()}
    workset_records=[]
    lifecycle_counts={"trading":0,"execution":0,"waiting_outcome":0,"expired":0,"unknown":0}
    for pid in set(by_id) | actual_ids:
        m=by_id.get(pid,{})
        if pid not in current: continue
        c=current[pid]; d=docs.get(pid,{"q":"","rows":0,"norm":"","coverage":False})
        law=c["law"] if c["law"] in ("LAW44","LAW223") else "UNKNOWN"
        award=c["award"]
        if c["lifecycle"] in ("WAITING_SOURCE_OUTCOME",) or award in ("submission_closed_waiting_award","waiting_source_outcome"):
            life="waiting_outcome"
        elif c["law"]=="LAW44" and c.get("signed") and c.get("delivery_end") and c["delivery_end"][:10] >= now.date().isoformat():
            life="execution"
        elif c["lifecycle"]=="AWARDED" or award=="awarded" or c["stage"]=="razygranye":
            life="unknown"
        elif c["end"] and award not in ("awarded","cancelled"):
            try:
                end_date=datetime.fromisoformat(c["end"]).date()
                life="expired" if end_date < now.date() else ("trading" if c["lifecycle"]=="OPEN" and award in ("submission_open","open") else "unknown")
            except ValueError: life="unknown"
        else: life="unknown"
        lifecycle_counts[life]+=1
        rec=m.get("last_successful_stage","").upper()
        downloaded=int(m.get("downloaded_files") or 0)>0
        row_count=d["rows"]
        stage_order={"COMMERCIAL_ADMISSION":1,"PRIMARY":2,"DOWNLOAD":3,"PARSE_ESTIMATE_ROWS":4,"CATEGORY":5,"NORMALIZATION":6,"ACTIVE_CRM_PROJECTION":7}
        rank=stage_order.get(rec,0)
        cat_done=rank>=5
        norm_done=d["norm"] in ("COMPLETED","SUCCESS") and d["coverage"]
        ready=pid in actual_ids and norm_done
        no_target=cat_done and pid not in cats and int(m.get("category_current") or 0)==0 and int(m.get("category_active") or 0)==0
        if ready: phase="fully_ready"
        elif norm_done and cat_done: phase="normalized_projection_pending"
        elif cat_done and not norm_done: phase="category_normalization_pending"
        elif row_count>0: phase="parsed_category_pending"
        elif downloaded and d["q"] not in ("COMPLETED","SUCCESS") and d["q"] not in ("SKIPPED_NOT_TARGET",): phase="download_parse_pending"
        else: phase=None
        if row_count>0: groups["parsed_estimate_rows"].add(pid)
        if no_target:
            groups["category_no_targets"].add(pid)
            phase=None
        if phase: groups[phase].add(pid)
        admission=c.get("admission","").upper()
        admission_state=admission if admission in ("ELIGIBLE","ADMITTED","PASS","ALLOW","PENDING","RUNNING","PROCESSING","REJECTED","OUT_OF_PROFILE","EXCLUDED","INVALID") else ("NOT_RECEIVED" if not admission else "UNKNOWN")
        primary_state="DONE" if rank>=2 else (str(m.get("primary_status") or "NOT_RECEIVED").upper())
        download_state="DONE" if rank>=3 else (d.get("q") or "NOT_RECEIVED")
        parse_state="DONE" if rank>=4 or row_count>0 else "NOT_RECEIVED"
        category_state="DONE" if cat_done else "NOT_RECEIVED"
        normalization_state="DONE" if norm_done else (d.get("norm") or "NOT_RECEIVED")
        crm_state="DONE" if ready else ("DONE" if rank>=7 else "NOT_RECEIVED")
        workset_records.append({"id":pid,"law":{"LAW44":"44-ФЗ","LAW223":"223-ФЗ"}.get(law,"UNKNOWN"),"stages":{"sync":"PRESENT","admission":admission_state,"primary":primary_state,"download":download_state,"parse":parse_state,"category":category_state,"normalization":normalization_state,"crm":crm_state}})
        for key in ([phase] if phase else []) + (["category_no_targets"] if no_target else []):
            t=totals[key]; t["total"]+=1; t["by_law"][law]+=1; t["lifecycle"][life]+=1
    for k, s in groups.items():
        totals[k]["unique_procurements"]=len(s)
        if k=="parsed_estimate_rows":
            for pid in s:
                c=current[pid]; d=docs.get(pid,{})
                life="waiting_outcome" if c["lifecycle"]=="WAITING_SOURCE_OUTCOME" or c["award"] in ("submission_closed_waiting_award","waiting_source_outcome") else ("execution" if c.get("signed") and c.get("delivery_end") and c["delivery_end"][:10]>=now.date().isoformat() and c["law"]=="LAW44" else "unknown" if c["lifecycle"]=="AWARDED" or c["award"]=="awarded" else "trading" if c["lifecycle"]=="OPEN" and c["award"] in ("submission_open","open") else "expired" if c["end"] and c["end"][:10]<now.date().isoformat() else "unknown")
                law=c["law"] if c["law"] in ("LAW44","LAW223") else "UNKNOWN"
                totals[k]["by_law"][law]+=1; totals[k]["lifecycle"][life]+=1
            totals[k]["total"]=len(s)
    global _WORKSET_STAGE_RECORDS
    _WORKSET_STAGE_RECORDS=workset_records
    result={"available":True,"source":"WIP-9.3 recovery manifest IDs refreshed against current CRM and document_intelligence; no archive-wide scan","manifest_as_of":"2026-12-16","captured_at":now.isoformat(timespec="seconds"),"manifest_ids":len(ids),"current_ids":len(current),"stage_member_ids":len(workset_records),"phases":totals,"lifecycle_population":lifecycle_counts,"category_search_not_run":totals["parsed_category_pending"],"ready_source":"current ACTIVE confirmed opportunity intersect latest complete normalization","refresh_seconds":round(time.monotonic()-started,1)}
    _CACHE.update(at=time.monotonic(),data=result)
    return result


def stage_member_records():
    """Return the latest manifest workset state rows; no additional DB scan."""
    return list(_WORKSET_STAGE_RECORDS)
