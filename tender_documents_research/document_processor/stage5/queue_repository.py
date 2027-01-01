"""Isolated Stage5 PostgreSQL queue with token-fenced leases."""
from __future__ import annotations
import hashlib, json, uuid
import os
from pathlib import Path
from typing import Any
import psycopg2, psycopg2.extras

class Stage5ParseQueueRepository:
    def __init__(self, dsn: dict[str, Any], lease_seconds: int = 1800, max_attempts: int = 4, retry_base_seconds: int = 60):
        self.dsn = dict(dsn); self.lease_seconds = max(60, int(lease_seconds))
        self.max_attempts = max(1, int(max_attempts)); self.retry_base_seconds = max(1, int(retry_base_seconds))
        self._progress_column: bool | None = None
    def _connect(self): return psycopg2.connect(**self.dsn)
    def _has_progress_column(self, cur) -> bool:
        if self._progress_column is None:
            cur.execute("SELECT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name='stage5_parse_jobs' AND column_name='parse_progress')")
            self._progress_column = bool(cur.fetchone()[0])
        return self._progress_column
    def enqueue(self, procurement_id: int, fingerprint: str, manifest: list[dict], medal: str | None = None) -> dict:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT id,status FROM public.stage5_parse_jobs WHERE procurement_id=%s AND status IN ('QUEUED','PROCESSING') ORDER BY id DESC LIMIT 1", (int(procurement_id),))
            active = cur.fetchone()
            if active:
                return {"result":"ALREADY_EXISTS","job_id":active[0],"status":active[1]}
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
    def heartbeat_progress(self, job_id:int, token:str, progress:dict)->bool:
        with self._connect() as conn, conn.cursor() as cur:
            if not self._has_progress_column(cur): return self.heartbeat(job_id,token)
            cur.execute("""UPDATE public.stage5_parse_jobs SET heartbeat_at=clock_timestamp(),
              lease_until=clock_timestamp()+(%s*interval '1 second'),updated_at=clock_timestamp(),parse_progress=%s
              WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid""",
              (self.lease_seconds,psycopg2.extras.Json(progress),int(job_id),token))
            if cur.rowcount!=1:return False
            cur.execute("UPDATE public.stage5_parse_attempts SET heartbeat_at=clock_timestamp() WHERE job_id=%s AND lease_token=%s::uuid AND status='RUNNING'",(int(job_id),token))
            return True
    def save_document_progress(self, job_id:int, token:str, result:dict)->bool:
        """Persist one document result under the active lease, preserving partial work."""
        self._validate_results([result])
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT file_manifest FROM public.stage5_parse_jobs WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid FOR UPDATE", (int(job_id), token))
            row=cur.fetchone()
            if not row:
                return False
            manifest=row[0]
            if isinstance(manifest,str): manifest=json.loads(manifest)
            self._validate_results([result], [item for item in manifest if int(item.get("document_file_id",-1)) == int(result["document_file_id"])])
            self._save_results(cur,[result])
            cur.execute("""UPDATE public.stage5_parse_jobs SET heartbeat_at=clock_timestamp(),
              lease_until=clock_timestamp()+(%s*interval '1 second'),updated_at=clock_timestamp()
              WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid""", (self.lease_seconds,int(job_id),token))
            if cur.rowcount != 1:
                return False
            cur.execute("UPDATE public.stage5_parse_attempts SET heartbeat_at=clock_timestamp() WHERE job_id=%s AND lease_token=%s::uuid AND status='RUNNING'", (int(job_id),token))
            return True

    @staticmethod
    def _validate_results(results:list[dict], manifest:list[dict]|None=None)->None:
        try:
            ids=[int(r["document_file_id"]) for r in results]
        except (KeyError, TypeError, ValueError):
            raise ValueError("RESULT_MISSING_DOCUMENT_FILE_ID") from None
        if len(ids)!=len(set(ids)): raise ValueError("DUPLICATE_DOCUMENT_RESULT")
        if manifest is not None:
            try:
                expected=[int(x["document_file_id"]) for x in manifest]
            except (KeyError, TypeError, ValueError):
                raise ValueError("MANIFEST_MISSING_DOCUMENT_FILE_ID") from None
            if len(expected)!=len(set(expected)): raise ValueError("DUPLICATE_DOCUMENT_IN_MANIFEST")
            if set(ids)!=set(expected): raise ValueError("INCOMPLETE_DOCUMENT_RESULT_SET")
    def _save_results(self,cur,results:list[dict])->None:
        for r in results:
            cur.execute("""INSERT INTO public.stage5_parse_results
              (procurement_id,document_file_id,physical_download_key,content_sha256,parser_name,parser_version,
               outcome,text_content,structured_data,source_path,archive_member_path,metadata)
              VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
              ON CONFLICT (document_file_id,content_sha256,parser_version) DO UPDATE SET
               physical_download_key=EXCLUDED.physical_download_key,parser_name=EXCLUDED.parser_name,
               outcome=EXCLUDED.outcome,text_content=EXCLUDED.text_content,structured_data=EXCLUDED.structured_data,
               source_path=EXCLUDED.source_path,archive_member_path=EXCLUDED.archive_member_path,metadata=EXCLUDED.metadata,
               created_at=clock_timestamp()""",
              (r["procurement_id"],r.get("document_file_id"),r.get("physical_download_key"),r["content_sha256"],
               r.get("parser_name"),r.get("parser_version","stage5-v1"),r["outcome"],r.get("text_content",""),
               psycopg2.extras.Json(r.get("structured_data") or {}),r.get("source_path"),r.get("archive_member_path"),
               psycopg2.extras.Json(r.get("metadata") or {})))
    def complete(self, job_id:int, token:str, results:list[dict])->bool:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT file_manifest FROM public.stage5_parse_jobs WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid FOR UPDATE",(int(job_id),token))
            row=cur.fetchone()
            if not row:return False
            manifest=row[0]
            if isinstance(manifest,str):manifest=json.loads(manifest)
            self._validate_results(results,manifest)
            self._save_results(cur,results)
            cur.execute("""UPDATE public.stage5_parse_jobs SET status='COMPLETED',completed_at=clock_timestamp(),
              updated_at=clock_timestamp(),worker_id=NULL,lease_token=NULL,lease_until=NULL,last_error=NULL
              WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid""",(int(job_id),token))
            if cur.rowcount!=1:return False
            if self._has_progress_column(cur):
                cur.execute("UPDATE public.stage5_parse_jobs SET parse_progress=%s WHERE id=%s",(psycopg2.extras.Json({"status":"COMPLETED","completed":len(results),"total":len(manifest)}),int(job_id)))
            cur.execute("""UPDATE public.stage5_parse_attempts SET status='SUCCEEDED',finished_at=clock_timestamp(),
              heartbeat_at=clock_timestamp() WHERE job_id=%s AND lease_token=%s::uuid AND status='RUNNING'""",(int(job_id),token))
            return True
    def fail(self, job_id:int, token:str, error_code:str, message:str, results:list[dict]|None=None)->bool:
        safe=str(message)[:4000]
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT attempt_count,max_attempts,file_manifest FROM public.stage5_parse_jobs WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid FOR UPDATE",(int(job_id),token))
            row=cur.fetchone()
            if not row:return False
            attempt,maximum,manifest=row
            if isinstance(manifest,str):manifest=json.loads(manifest)
            current=list(results or [])
            self._validate_results(current)
            retry=attempt<maximum;delay=min(3600,self.retry_base_seconds*2**max(0,attempt-1))
            for result in current:
                result["metadata"]={**(result.get("metadata") or {}),"retry_state":"RETRY_SCHEDULED" if retry else "RETRIES_EXHAUSTED","job_error_code":str(error_code)[:100]}
            self._save_results(cur,current)
            cur.execute("""UPDATE public.stage5_parse_jobs SET status=%s,
              available_at=CASE WHEN %s THEN clock_timestamp()+(%s*interval '1 second') ELSE available_at END,
              worker_id=NULL,lease_token=NULL,lease_until=NULL,last_error=%s,updated_at=clock_timestamp(),
              completed_at=CASE WHEN %s THEN NULL ELSE clock_timestamp() END
              WHERE id=%s AND status='PROCESSING' AND lease_token=%s::uuid""",
              ('QUEUED' if retry else 'FAILED',retry,delay,f'{error_code}: {safe}'[:4000],retry,int(job_id),token))
            if self._has_progress_column(cur):
                cur.execute("UPDATE public.stage5_parse_jobs SET parse_progress=%s WHERE id=%s",(psycopg2.extras.Json({"status":"FAILED" if not retry else "RETRY_SCHEDULED","completed":len(current),"total":len(manifest)}),int(job_id)))
            cur.execute("""UPDATE public.stage5_parse_attempts SET status='FAILED',finished_at=clock_timestamp(),
              heartbeat_at=clock_timestamp(),error_code=%s,error_message=%s WHERE job_id=%s AND lease_token=%s::uuid AND status='RUNNING'""",
              (str(error_code)[:100],safe,int(job_id),token))
            return True
    def cleanup_persisted_file(self, result:dict, storage_root:str|None)->str:
        """Delete a resolved local artifact only after exact result persistence and identity checks."""
        if result.get("outcome") not in {"TARGET_READY","NON_TARGET","CONTAINER_ONLY"}:
            return "RETAIN_UNRESOLVED"
        raw_path=result.get("source_path")
        file_id=result.get("document_file_id")
        physical_key=result.get("physical_download_key")
        expected_sha=str(result.get("content_sha256") or "")
        if not raw_path or not file_id or not physical_key or not storage_root:
            return "RETAIN_MISSING_IDENTITY_OR_ROOT"
        candidate=Path(str(raw_path))
        root=Path(str(storage_root))
        try:
            if candidate.is_symlink() or not candidate.is_file():
                return "RETAIN_NOT_REGULAR_FILE"
            resolved_root=root.resolve(strict=True)
            resolved=candidate.resolve(strict=True)
            if os.path.commonpath((str(resolved_root),str(resolved))) != str(resolved_root):
                return "RETAIN_OUTSIDE_STORAGE_ROOT"
            digest=hashlib.sha256()
            with resolved.open("rb") as stream:
                for block in iter(lambda:stream.read(1024*1024),b""):
                    digest.update(block)
            if digest.hexdigest()!=expected_sha:
                return "RETAIN_SHA256_MISMATCH"
        except (OSError,ValueError) as exc:
            return "RETAIN_PATH_CHECK_FAILED:"+type(exc).__name__
        with self._connect() as conn, conn.cursor() as cur:
            try:
                file_stat=resolved.stat()
                bytes_freed=0 if file_stat.st_nlink > 1 else int(getattr(file_stat,"st_blocks",0) * 512)
            except OSError:
                return "RETAIN_PATH_CHECK_FAILED:OSError"
            cur.execute("SELECT has_column_privilege(current_user,'public.document_files','local_deleted_at','UPDATE')")
            if not cur.fetchone()[0]:
                self._record_cleanup(cur,result,"BLOCKED_NO_DOCUMENT_FILES_UPDATE")
                return "BLOCKED_NO_DOCUMENT_FILES_UPDATE"
            cur.execute("""SELECT 1 FROM public.stage5_parse_jobs j
              JOIN public.stage5_parse_results r ON r.procurement_id=j.procurement_id
              WHERE j.procurement_id=%s AND j.status='COMPLETED'
                AND r.document_file_id=%s AND r.physical_download_key=%s
                AND r.content_sha256=%s AND r.parser_version=%s
                AND r.outcome IN ('TARGET_READY','NON_TARGET','CONTAINER_ONLY')
              LIMIT 1""",(result["procurement_id"],file_id,physical_key,expected_sha,result.get("parser_version","stage5-v2")))
            if not cur.fetchone():
                return "RETAIN_RESULT_NOT_CONFIRMED"
            cur.execute("""SELECT 1 FROM public.stage5_parse_jobs j
              CROSS JOIN LATERAL jsonb_array_elements(j.file_manifest) fm
              WHERE j.status IN ('QUEUED','PROCESSING')
                AND fm->>'document_file_id'=%s
              LIMIT 1""",(str(file_id),))
            if cur.fetchone():
                self._record_cleanup(cur,result,"RETAIN_REFERENCED_BY_ACTIVE_JOB")
                return "RETAIN_REFERENCED_BY_ACTIVE_JOB"
            cur.execute("""UPDATE public.document_files SET local_deleted_at=clock_timestamp()
              WHERE id=%s AND physical_download_key=%s AND local_path=%s AND local_deleted_at IS NULL
              RETURNING local_deleted_at""",(file_id,physical_key,str(raw_path)))
            marked=cur.fetchone()
            if not marked:
                cur.execute("SELECT local_deleted_at FROM public.document_files WHERE id=%s AND physical_download_key=%s AND local_path=%s",(file_id,physical_key,str(raw_path)))
                existing=cur.fetchone()
                return "ALREADY_MARKED" if existing and existing[0] else "RETAIN_DOCUMENT_FILE_ROW_MISMATCH"
            mark_time=marked[0]
        try:
            resolved.unlink()
        except OSError as exc:
            with self._connect() as conn,conn.cursor() as cur:
                cur.execute("""UPDATE public.document_files SET local_deleted_at=NULL
                  WHERE id=%s AND physical_download_key=%s AND local_deleted_at=%s""",(file_id,physical_key,mark_time))
                self._record_cleanup(cur,result,"DELETE_FAILED:"+type(exc).__name__)
            return "RETAIN_DELETE_FAILED"
        with self._connect() as conn,conn.cursor() as cur:
            self._record_cleanup(cur,result,"DELETED",bytes_freed=bytes_freed)
        return "DELETED"

    @staticmethod
    def _record_cleanup(cur,result:dict,status:str,bytes_freed:int=0)->None:
        cur.execute("""UPDATE public.stage5_parse_results
          SET metadata=jsonb_set(coalesce(metadata,'{}'::jsonb),'{cleanup}',%s::jsonb,true)
          WHERE id=(SELECT id FROM public.stage5_parse_results
            WHERE document_file_id=%s AND physical_download_key=%s AND content_sha256=%s
              AND parser_version=%s ORDER BY created_at DESC,id DESC LIMIT 1)""",
          (json.dumps({"status":status,"bytes_freed":int(bytes_freed)},ensure_ascii=False),result.get("document_file_id"),
           result.get("physical_download_key"),result.get("content_sha256"),
           result.get("parser_version","stage5-v2")))

    def stats(self)->dict[str,int]:
        with self._connect() as conn,conn.cursor() as cur:
            cur.execute("SELECT status,count(*) FROM public.stage5_parse_jobs GROUP BY status")
            return {str(k):int(v) for k,v in cur.fetchall()}
