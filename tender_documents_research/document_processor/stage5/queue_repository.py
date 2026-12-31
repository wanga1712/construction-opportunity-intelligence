"""Isolated Stage5 PostgreSQL queue with token-fenced leases."""
from __future__ import annotations
import json, uuid
from typing import Any
import psycopg2, psycopg2.extras

class Stage5ParseQueueRepository:
    def __init__(self, dsn: dict[str, Any], lease_seconds: int = 1800, max_attempts: int = 4, retry_base_seconds: int = 60):
        self.dsn = dict(dsn); self.lease_seconds = max(60, int(lease_seconds))
        self.max_attempts = max(1, int(max_attempts)); self.retry_base_seconds = max(1, int(retry_base_seconds))
    def _connect(self): return psycopg2.connect(**self.dsn)
    def enqueue(self, procurement_id: int, fingerprint: str, manifest: list[dict], medal: str | None = None) -> dict:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("""INSERT INTO public.stage5_parse_jobs
              (procurement_id,input_fingerprint,file_manifest,medal,max_attempts)
              VALUES (%s,%s,%s,%s,%s) ON CONFLICT (procurement_id,input_fingerprint) DO NOTHING
              RETURNING id,status""", (int(procurement_id), fingerprint, psycopg2.extras.Json(manifest), medal, self.max_attempts))
            row = cur.fetchone()
            if row: return {"result":"CREATED","job_id":row[0],"status":row[1]}
            cur.execute("SELECT id,status FROM public.stage5_parse_jobs WHERE procurement_id=%s AND input_fingerprint=%s", (int(procurement_id),fingerprint))
            row=cur.fetchone()
            if not row: raise RuntimeError("Stage5 enqueue conflict row disappeared")
            return {"result":"ALREADY_EXISTS","job_id":row[0],"status":row[1]}
    def claim_next(self, worker_id: str) -> dict | None:
        token=str(uuid.uuid4())
        with self._connect() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""WITH stale AS (
              UPDATE public.stage5_parse_jobs SET
                status=CASE WHEN attempt_count<max_attempts THEN 'QUEUED' ELSE 'FAILED' END,
                available_at=CASE WHEN attempt_count<max_attempts THEN clock_timestamp()+interval '30 seconds' ELSE available_at END,
                worker_id=NULL,lease_token=NULL,lease_until=NULL,last_error='LEASE_EXPIRED',updated_at=clock_timestamp()
              WHERE status='PROCESSING' AND lease_until<clock_timestamp()
              RETURNING id,attempt_count)
              UPDATE public.stage5_parse_attempts a SET status='LEASE_EXPIRED',finished_at=clock_timestamp(),
                error_code='LEASE_EXPIRED',error_message='Worker lease expired'
              FROM stale s WHERE a.job_id=s.id AND a.attempt_number=s.attempt_count AND a.status='RUNNING'""")
            cur.execute("""SELECT id FROM public.stage5_parse_jobs WHERE status='QUEUED' AND available_at<=clock_timestamp()
              ORDER BY CASE medal WHEN 'GOLD' THEN 1 WHEN 'SILVER' THEN 2 WHEN 'BRONZE' THEN 3 WHEN 'WOOD' THEN 4 ELSE 5 END,
              available_at,created_at,id FOR UPDATE SKIP LOCKED LIMIT 1""")
            picked=cur.fetchone()
            if not picked: return None
            cur.execute("""UPDATE public.stage5_parse_jobs SET status='PROCESSING',worker_id=%s,lease_token=%s::uuid,
              lease_until=clock_timestamp()+(%s*interval '1 second'),heartbeat_at=clock_timestamp(),
              started_at=COALESCE(started_at,clock_timestamp()),attempt_count=attempt_count+1,updated_at=clock_timestamp()
              WHERE id=%s AND status='QUEUED'
              RETURNING id,procurement_id,input_fingerprint,file_manifest,medal,attempt_count,max_attempts,lease_token""",
              (worker_id,token,self.lease_seconds,picked["id"]))
            job=cur.fetchone()
            if not job: return None
            cur.execute("""INSERT INTO public.stage5_parse_attempts
              (job_id,attempt_number,worker_id,lease_token,status,started_at,heartbeat_at)
              VALUES (%s,%s,%s,%s::uuid,'RUNNING',clock_timestamp(),clock_timestamp())""",
              (job["id"],job["attempt_count"],worker_id,token))
            job=dict(job); job["lease_token"]=str(job["lease_token"])
            if isinstance(job["file_manifest"],str): job["file_manifest"]=json.loads(job["file_manifest"])
            return job
    def heartbeat(self, job_id:int, token:str)->bool:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("""UPDATE public.stage5_parse_jobs SET heartbeat_at=clock_timestamp(),
              lease_until=clock_timestamp()+(%s*interval '1 second'),updated_at=clock_timestamp()
              WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid""",(self.lease_seconds,int(job_id),token))
            if cur.rowcount!=1:return False
            cur.execute("""UPDATE public.stage5_parse_attempts SET heartbeat_at=clock_timestamp()
              WHERE job_id=%s AND lease_token=%s::uuid AND status='RUNNING'""",(int(job_id),token))
            return True
    def complete(self, job_id:int, token:str, results:list[dict])->bool:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("""UPDATE public.stage5_parse_jobs SET status='COMPLETED',completed_at=clock_timestamp(),
              updated_at=clock_timestamp(),worker_id=NULL,lease_token=NULL,lease_until=NULL,last_error=NULL
              WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid""",(int(job_id),token))
            if cur.rowcount!=1:return False
            for r in results:
                cur.execute("""INSERT INTO public.stage5_parse_results
                  (procurement_id,document_file_id,physical_download_key,content_sha256,parser_name,parser_version,
                   outcome,text_content,structured_data,source_path,archive_member_path,metadata)
                  VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                  ON CONFLICT (document_file_id,content_sha256,parser_version) DO NOTHING""",
                  (r["procurement_id"],r.get("document_file_id"),r.get("physical_download_key"),r["content_sha256"],
                   r.get("parser_name"),r.get("parser_version","stage5-v1"),r["outcome"],r.get("text_content",""),
                   psycopg2.extras.Json(r.get("structured_data") or {}),r.get("source_path"),r.get("archive_member_path"),
                   psycopg2.extras.Json(r.get("metadata") or {})))
            cur.execute("""UPDATE public.stage5_parse_attempts SET status='SUCCEEDED',finished_at=clock_timestamp(),
              heartbeat_at=clock_timestamp() WHERE job_id=%s AND lease_token=%s::uuid AND status='RUNNING'""",(int(job_id),token))
            return True
    def fail(self, job_id:int, token:str, error_code:str, message:str)->bool:
        safe=str(message)[:4000]
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT attempt_count,max_attempts FROM public.stage5_parse_jobs WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid FOR UPDATE",(int(job_id),token))
            row=cur.fetchone()
            if not row:return False
            attempt,maximum=row; retry=attempt<maximum; delay=min(3600,self.retry_base_seconds*2**max(0,attempt-1))
            cur.execute("""UPDATE public.stage5_parse_jobs SET status=%s,
              available_at=CASE WHEN %s THEN clock_timestamp()+(%s*interval '1 second') ELSE available_at END,
              worker_id=NULL,lease_token=NULL,lease_until=NULL,last_error=%s,updated_at=clock_timestamp(),
              completed_at=CASE WHEN %s THEN NULL ELSE clock_timestamp() END
              WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid""",
              ('QUEUED' if retry else 'FAILED',retry,delay,f'{error_code}: {safe}'[:4000],retry,int(job_id),token))
            cur.execute("""UPDATE public.stage5_parse_attempts SET status='FAILED',finished_at=clock_timestamp(),
              heartbeat_at=clock_timestamp(),error_code=%s,error_message=%s WHERE job_id=%s AND lease_token=%s::uuid AND status='RUNNING'""",
              (str(error_code)[:100],safe,int(job_id),token))
            return True
    def stats(self)->dict[str,int]:
        with self._connect() as conn,conn.cursor() as cur:
            cur.execute("SELECT status,count(*) FROM public.stage5_parse_jobs GROUP BY status")
            return {str(k):int(v) for k,v in cur.fetchall()}
