import json,subprocess,time
_CACHE={"at":0,"data":None}
Q=r"""
WITH a AS (SELECT DISTINCT ON(procurement_id) procurement_id,status,normalized_result,started_at,completed_at FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2' AND started_at>='2026-12-15 00:00+03'::timestamptz ORDER BY procurement_id,started_at DESC),
w AS (SELECT p.id FROM crm_procurements p JOIN crm_procurement_scope_authority s ON s.procurement_id=p.id WHERE s.admission_state='ELIGIBLE' AND s.admission_policy_version='BUSINESS_RESEARCH_ADMISSION_V2' AND p.source_table IN ('reestr_contract_44_fz','reestr_contract_223_fz') AND p.crm_stage='torgi' AND p.end_date>=current_date+interval '2 days' AND NOT coalesce(p.manual_override,false)),
m AS (SELECT jsonb_object_agg(coalesce(x,'UNKNOWN'),n) v FROM (SELECT normalized_result->>'original_medal' x,count(*) n FROM a WHERE status='SUCCESS' GROUP BY 1)t),
c AS (SELECT jsonb_object_agg(coalesce(x,'UNKNOWN'),n) v FROM (SELECT normalized_result->>'procurement_character' x,count(*) n FROM a WHERE status='SUCCESS' GROUP BY 1)t),
s AS (SELECT count(*) FILTER(WHERE status='SUCCESS') done,count(*) FILTER(WHERE status='FAILED') err,count(*) FILTER(WHERE normalized_result#>>'{quality_gate,quality_status}'='PASS') pass,count(*) FILTER(WHERE normalized_result#>>'{quality_gate,quality_status}'='REVIEW') review,count(*) FILTER(WHERE normalized_result#>>'{quality_gate,quality_status}'='INVALID') invalid,max(completed_at) FILTER(WHERE status='SUCCESS') last,avg(extract(epoch from completed_at-started_at)) FILTER(WHERE status='SUCCESS') avg_sec,sum((normalized_result#>>'{raw_result,usage,total_tokens}')::bigint) FILTER(WHERE status='SUCCESS') tokens FROM a),
l AS (SELECT jsonb_build_object('open',count(*) FILTER(WHERE crm_stage='torgi' AND award_status='submission_open'),'commission',count(*) FILTER(WHERE crm_stage='commission' AND award_status='commission'),'waiting',count(*) FILTER(WHERE award_status='submission_closed_waiting_award'),'awarded',count(*) FILTER(WHERE crm_stage='razygranye' OR award_status='awarded'),'closed',count(*) FILTER(WHERE award_status ILIKE '%cancel%' OR (award_status ILIKE '%closed%' AND award_status<>'submission_closed_waiting_award')),'unknown',count(*) FILTER(WHERE award_status='deadline_unknown' OR award_status IS NULL)) v FROM crm_procurements),
j AS (SELECT jsonb_build_object('eligible',(SELECT count(*) FROM w),'time',finished_at,'status',status,'errors',error_count,'processed',processed_count,'updated',updated_count,'type',job_type) v FROM crm_sync_jobs WHERE status='ok' ORDER BY finished_at DESC LIMIT 1)
SELECT jsonb_build_object('s7',(SELECT v FROM j),'life',(SELECT v FROM l),'primary',jsonb_build_object('workset',(SELECT count(*) FROM w),'done',(SELECT done FROM s),'remaining',(SELECT count(*) FROM w x WHERE NOT EXISTS(SELECT 1 FROM a WHERE a.procurement_id=x.id AND status='SUCCESS')),'errors',(SELECT count(*) FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2' AND started_at>='2026-12-15 00:00+03'::timestamptz AND status='FAILED'),'pass',(SELECT pass FROM s),'review',(SELECT review FROM s),'invalid',(SELECT invalid FROM s),'medals',(SELECT v FROM m),'characters',(SELECT v FROM c),'last',(SELECT last FROM s),'avg_sec',(SELECT avg_sec FROM s),'tokens',(SELECT tokens FROM s),'initial',236,'repeats',(SELECT count(*) FROM (SELECT procurement_id FROM procurement_ai_assessments WHERE normalized_result->>'scope'='primary_qualification.v2' AND started_at>='2026-12-15 00:00+03'::timestamptz GROUP BY 1 HAVING count(*)>1)q)))
"""
def collect_metrics():
 if _CACHE['data'] is not None and time.monotonic()-_CACHE['at']<30:return _CACHE['data']
 try:
  x=subprocess.run(["runuser","-u","postgres","--","psql","-X","-q","-A","-t","-d","crm","-v","ON_ERROR_STOP=1","-c",Q],capture_output=True,text=True,timeout=12,check=True)
  data=json.loads(x.stdout.strip())
  dq="SELECT status,count(*) FROM document_processing_queue GROUP BY status"
  dx=subprocess.run(['runuser','-u','postgres','--','psql','-X','-q','-A','-t','-F','|','-d','document_intelligence','-v','ON_ERROR_STOP=1','-c',dq],capture_output=True,text=True,timeout=8,check=True)
  counts={line.split('|',1)[0]:int(line.split('|',1)[1]) for line in dx.stdout.splitlines() if '|' in line}
  units=subprocess.run(['systemctl','list-unit-files','--type=service','--no-legend','tender-docs-*.service'],capture_output=True,text=True,timeout=4,check=True).stdout.splitlines()
  active=subprocess.run(['systemctl','list-units','--type=service','--state=active','--no-legend','tender-docs-*.service'],capture_output=True,text=True,timeout=4,check=True).stdout.splitlines()
  failed=subprocess.run(['systemctl','list-units','--type=service','--state=failed','--no-legend','tender-docs-*.service'],capture_output=True,text=True,timeout=4,check=True).stdout.splitlines()
  data['documents']={'ready':counts.get('PENDING',0),'processing':counts.get('PROCESSING',0),'failed':counts.get('FAILED',0),'workers_running':sum(bool(x.strip()) for x in active),'workers_total':sum(bool(x.strip()) for x in units),'workers_failed':sum(bool(x.strip()) for x in failed)}
  try:data['primary']['runner_state']=subprocess.run(['systemctl','is-active','crm-ai-assessment-runner.timer'],capture_output=True,text=True,timeout=3).stdout.strip() or 'unknown'
  except Exception:data['primary']['runner_state']='unknown'
  _CACHE.update({'at':time.monotonic(),'data':data})
  return data
 except Exception as e:return {"available":False,"error":type(e).__name__}
