"""Enqueue only Stage4-ready procurements and completed V5 file artifacts."""
from __future__ import annotations
import hashlib,json
from collections import defaultdict
from typing import Any
import psycopg2,psycopg2.extras
from document_processor.backends.factory import _load_s13_dsn,STAGE4_ARTIFACT_GENERATION
from document_processor.stage5.queue_repository import Stage5ParseQueueRepository
from document_processor.stage5.parser_service import PARSER_VERSION
SQL="""SELECT DISTINCT ON(q.procurement_id,df.id) q.procurement_id,COALESCE(NULLIF(q.research_prior_band,''),NULLIF(q.category_context->>'primary_medal','')) AS research_prior_band,
 df.id AS document_file_id,df.physical_download_key,df.canonical_source_document_id,
 df.local_path,df.file_name,df.file_size_bytes,df.source_table,df.source_id,df.content_type
 FROM public.document_processing_queue q JOIN public.document_files df ON df.procurement_id=q.procurement_id
 WHERE q.pipeline_generation='S13_V2_DOWNLOAD_ONLY' AND q.status='COMPLETED'
 AND q.category_context->>'documents_ready_for_parsing'='true'
 AND df.pipeline_generation=%s AND df.download_status='COMPLETED'
 AND df.local_path IS NOT NULL AND df.local_deleted_at IS NULL AND df.physical_download_key IS NOT NULL
 AND NOT EXISTS (
   SELECT 1 FROM public.stage5_parse_results r
   WHERE r.document_file_id=df.id AND r.physical_download_key=df.physical_download_key
     AND r.parser_version=%s
 )
 ORDER BY q.procurement_id,df.id,(COALESCE(NULLIF(q.research_prior_band,''),NULLIF(q.category_context->>'primary_medal','')) IS NULL),q.id DESC"""
def collect_ready(dsn:dict[str,Any])->dict[int,dict]:
    grouped={}
    with psycopg2.connect(**dsn) as conn,conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(SQL,(STAGE4_ARTIFACT_GENERATION,PARSER_VERSION))
        for r in cur.fetchall():
            pid=int(r["procurement_id"]);g=grouped.setdefault(pid,{"medal":r["research_prior_band"],"files":[]})
            g["files"].append({"document_file_id":int(r["document_file_id"]),"physical_download_key":r["physical_download_key"],
             "canonical_source_document_id":r["canonical_source_document_id"],"local_path":r["local_path"],"file_name":r["file_name"],
             "file_size_bytes":r["file_size_bytes"],"source_table":r["source_table"],"source_id":r["source_id"],"content_type":r["content_type"]})
    return grouped
def manifest_fingerprint(manifest:list[dict], parser_version:str=PARSER_VERSION)->str:
    files=[{"id":x["document_file_id"],"physical_key":x["physical_download_key"],"size":x["file_size_bytes"]} for x in manifest]
    identity={"parser_version":parser_version,"files":files}
    return hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def enqueue_ready(dsn:dict[str,Any]|None=None)->dict[str,int]:
    dsn=dsn or _load_s13_dsn();groups=collect_ready(dsn);repo=Stage5ParseQueueRepository(dsn)
    out={"ready_procurements":len(groups),"ready_files":sum(len(g["files"]) for g in groups.values()),"created":0,"already_exists":0}
    for pid,g in groups.items():
        manifest=sorted(g["files"],key=lambda x:x["document_file_id"])
        fp=manifest_fingerprint(manifest)
        result=repo.enqueue(pid,fp,manifest,g.get("medal"));out["created" if result["result"]=="CREATED" else "already_exists"]+=1
    return out
