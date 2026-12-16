#!/usr/bin/env python3
"""Build a protected point-in-time recovery manifest from S13 CRM/document state."""
import json, os, subprocess
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
OUT=Path('/var/lib/crm-system-health/wip93/recovery-manifest-20261216.jsonl')
META=Path('/var/lib/crm-system-health/wip93/recovery-manifest-20261216.meta.json')
CRM_SQL=r"""
WITH primary_latest AS (
 SELECT DISTINCT ON(procurement_id) procurement_id,status,normalized_result,completed_at,started_at
 FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2'
 ORDER BY procurement_id,started_at DESC
), opportunities AS (
 SELECT procurement_id,count(*) FILTER(WHERE status='CURRENT') current_count,
 count(*) FILTER(WHERE status='CURRENT' AND commercial_state='ACTIVE') active_count
 FROM crm_procurement_category_opportunities GROUP BY procurement_id
)
SELECT jsonb_build_object(
 'crm_id',p.id,'law',CASE WHEN p.source_table LIKE '%44%' THEN '44-ФЗ' WHEN p.source_table LIKE '%223%' THEN '223-ФЗ' ELSE 'UNKNOWN' END,
 'source_table',p.source_table,'source_id',p.source_id,'contract_number',p.contract_number,
 'crm_created_at',p.crm_created_at,'crm_updated_at',p.crm_updated_at,'lifecycle_stage',p.crm_stage,
 'award_status',p.award_status,'admission_state',a.admission_state,'admission_policy',a.admission_policy_version,
 'primary_status',pl.status,'primary_accepted',pl.normalized_result->>'accepted','primary_completed_at',pl.completed_at,
 'primary_medal',pl.normalized_result->>'original_medal','primary_quality',pl.normalized_result#>>'{quality_gate,quality_status}',
 'category_current',coalesce(o.current_count,0),'category_active',coalesce(o.active_count,0)
)::text
FROM crm_procurements p
LEFT JOIN crm_procurement_scope_authority a ON a.procurement_id=p.id
LEFT JOIN primary_latest pl ON pl.procurement_id=p.id
LEFT JOIN opportunities o ON o.procurement_id=p.id
ORDER BY p.id
"""
DOC_SQL=r"""
WITH q AS (SELECT DISTINCT ON(procurement_id) procurement_id,status,attempt_count,completed_at,started_at,created_at,worker_id,lease_expires_at,heartbeat_at,pipeline_generation,document_plan_version,selected_source_document_ids,selected_physical_keys,source_lifecycle
 FROM document_processing_queue ORDER BY procurement_id,coalesce(completed_at,started_at,created_at) DESC,id DESC),
e AS (SELECT procurement_id,count(*) AS estimate_rows,count(DISTINCT source_document_id) AS estimate_source_docs,count(DISTINCT extractor_version) AS extractor_versions FROM structured_estimate_rows GROUP BY procurement_id),
n AS (SELECT DISTINCT ON(procurement_id) procurement_id,status,coverage_complete,updated_at,run_id FROM estimate_row_normalization_procurements ORDER BY procurement_id,updated_at DESC,run_id DESC),
f AS (SELECT procurement_id,count(*) AS file_count,count(*) FILTER(WHERE download_status='COMPLETED') AS downloaded_files,count(*) FILTER(WHERE download_status='FAILED') AS failed_files,count(*) FILTER(WHERE url_hash IS NOT NULL) AS url_hash_count,count(*) FILTER(WHERE physical_download_key IS NOT NULL) AS physical_key_count,count(*) FILTER(WHERE canonical_source_document_id IS NOT NULL) AS canonical_document_id_count,max(downloaded_at) AS latest_download_at FROM document_files GROUP BY procurement_id),
r AS (SELECT procurement_id,count(*) AS processing_result_count,count(*) FILTER(WHERE status='COMPLETED') AS completed_results,count(*) FILTER(WHERE status='FAILED') AS failed_results,count(DISTINCT pipeline_generation) AS result_generations,max(completed_at) AS latest_parse_at FROM document_processing_results GROUP BY procurement_id)
SELECT jsonb_build_object('crm_id',p.id,'document_status',q.status,'attempts',q.attempt_count,
 'document_event_at',coalesce(q.completed_at,q.started_at,q.created_at),'worker_id',q.worker_id,
 'lease_expires_at',q.lease_expires_at,'heartbeat_at',q.heartbeat_at,'queue_generation',q.pipeline_generation,
 'document_plan_version',q.document_plan_version,'selected_source_document_ids',q.selected_source_document_ids,
 'selected_physical_keys',q.selected_physical_keys,'source_lifecycle',q.source_lifecycle,
 'estimate_rows',coalesce(e.estimate_rows,0),'estimate_source_docs',coalesce(e.estimate_source_docs,0),'extractor_versions',coalesce(e.extractor_versions,0),
 'normalization_status',n.status,'normalization_coverage',n.coverage_complete,'normalization_updated_at',n.updated_at,'normalization_run_id',n.run_id,
 'file_count',coalesce(f.file_count,0),'downloaded_files',coalesce(f.downloaded_files,0),'failed_files',coalesce(f.failed_files,0),
 'files_with_url_hash',coalesce(f.url_hash_count,0),'files_with_physical_key',coalesce(f.physical_key_count,0),
 'files_with_canonical_source_id',coalesce(f.canonical_document_id_count,0),'latest_download_at',f.latest_download_at,
 'processing_result_count',coalesce(r.processing_result_count,0),'completed_results',coalesce(r.completed_results,0),'failed_results',coalesce(r.failed_results,0),
 'result_generations',coalesce(r.result_generations,0),'latest_parse_at',r.latest_parse_at)::text
FROM (SELECT DISTINCT procurement_id AS id FROM document_processing_queue UNION SELECT DISTINCT procurement_id FROM structured_estimate_rows UNION SELECT DISTINCT procurement_id FROM estimate_row_normalization_procurements UNION SELECT DISTINCT procurement_id FROM document_files UNION SELECT DISTINCT procurement_id FROM document_processing_results) p
LEFT JOIN q ON q.procurement_id=p.id LEFT JOIN e ON e.procurement_id=p.id LEFT JOIN n ON n.procurement_id=p.id LEFT JOIN f ON f.procurement_id=p.id LEFT JOIN r ON r.procurement_id=p.id ORDER BY p.id
"""
def query(db, sql):
 p=subprocess.run(['runuser','-u','postgres','--','psql','-X','-q','-A','-t','-d',db,'-v','ON_ERROR_STOP=1','-c',sql],check=True,capture_output=True,text=True,timeout=300)
 return [json.loads(x) for x in p.stdout.splitlines() if x.strip()]
OUT.parent.mkdir(mode=0o700,parents=True,exist_ok=True); os.chmod(OUT.parent,0o700)
crm=query('crm',CRM_SQL); docs={int(x['crm_id']):x for x in query('document_intelligence',DOC_SQL)}
counts={}; last_stage={}; next_action={}
with OUT.open('w',encoding='utf-8') as f:
 for r in crm:
  pid=int(r['crm_id']); d=docs.get(pid,{})
  stages=['CANONICAL_SYNC']
  adm=(r.get('admission_state') or '').upper()
  if adm in ('ELIGIBLE','SCOPE_UNKNOWN'): stages.append('COMMERCIAL_ADMISSION')
  ps=(r.get('primary_status') or '').upper(); qg=(r.get('primary_quality') or '').upper()
  if ps in ('SUCCESS','COMPLETED') and r.get('primary_accepted')=='true' and qg!='INVALID': stages.append('PRIMARY')
  ds=(d.get('document_status') or '').upper()
  if ds=='COMPLETED': stages.append('DOWNLOAD')
  if int(d.get('estimate_rows') or 0)>0: stages.append('PARSE_ESTIMATE_ROWS')
  if int(r.get('category_current') or 0)>0: stages.append('CATEGORY')
  if (d.get('normalization_status') or '').upper() in ('COMPLETED','DONE','SUCCESS'): stages.append('NORMALIZATION')
  if int(r.get('category_active') or 0)>0: stages.append('ACTIVE_CRM_PROJECTION')
  r.update(d); r['identity_evidence']='CRM_ID_PLUS_PHYSICAL_SOURCE_REFERENCE; S7_REGISTRY_CROSSWALK_NOT_VERIFIED_IN_THIS_SNAPSHOT'
  r['last_successful_stage']=stages[-1]
  stage=(r.get('lifecycle_stage') or '').lower(); award=(r.get('award_status') or '').lower()
  is_open=stage=='torgi' and award=='submission_open'
  if qg=='INVALID' or ds=='FAILED' or ps in ('FAILED','INVALID'): action='REVIEW_ERROR_NO_AUTOMATIC_RETRY'
  elif stage=='commission' or award=='submission_closed_waiting_award': action='WAITING_FOR_SOURCE_OUTCOME'
  elif stage=='razygranye' or award=='awarded': action='PRESERVE_OBJECT_FOR_POST_AWARD_REVIEW'
  elif not is_open: action='LIFECYCLE_UNKNOWN_OR_NOT_OPEN'
  elif adm!='ELIGIBLE': action='RECHECK_COMMERCIAL_ADMISSION'
  elif not (ps in ('SUCCESS','COMPLETED') and r.get('primary_accepted')=='true' and qg not in ('INVALID','')): action='PRIMARY_RESULT_CHECK'
  elif ds!='COMPLETED': action='DOCUMENT_QUEUE_RECONCILIATION_REQUIRED'
  elif not d.get('estimate_rows'): action='PARSER_RESULT_CHECK'
  elif not int(r.get('category_current') or 0): action='CATEGORY_STAGE_NOT_CONFIRMED'
  elif (d.get('normalization_status') or '').upper() not in ('COMPLETED','DONE','SUCCESS'): action='NORMALIZATION_NOT_RUN_OR_UNKNOWN'
  elif not int(r.get('category_active') or 0): action='ACTIVE_CRM_PROJECTION_NOT_CONFIRMED'
  else: action='NO_FOLLOWUP_STAGE_IDENTIFIED'
  r['next_action']=action
  counts[action]=counts.get(action,0)+1
  f.write(json.dumps(r,ensure_ascii=False,default=str,separators=(',',':'))+'\n')
os.chmod(OUT,0o600)
meta={'captured_at':datetime.now(ZoneInfo('Europe/Moscow')).isoformat(timespec='seconds'),'crm_unique_records':len(crm),'document_ids_with_records':len(docs),'next_action_counts':counts,
 'limitations':['publication timestamp/lifecycle history absent from S7 snapshot','document_files has URL hash and physical/source IDs but no authoritative content SHA-256 column; do not treat URL hash as content hash','S7 registry crosswalk not verified per row','snapshot is current S13 state, not reconstructed historical midnight state','PRIMARY assessment history may include multiple attempts; rows are keyed by CRM procurement id']}
META.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.chmod(META,0o600)
print(json.dumps({'manifest':str(OUT),'crm_unique_records':len(crm),'document_ids_with_records':len(docs),'next_action_counts':counts},ensure_ascii=False))
