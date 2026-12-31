"""Stage5 parser path without MatchEngine, matcher or CRM projection."""
from __future__ import annotations
import hashlib
import threading
import re
from pathlib import Path
from typing import Any
from document_processor.parser_factory import ParserFactory
from document_processor.pdf_processor import parse_pdf_incremental
from document_processor.stage5.format_parsers import OdsParser,TsvParser,XlsParser
from document_processor.stage5.prefilter import classify_name,classify_content
from utils.logger_config import get_logger
PARSER_VERSION="stage5-v1"
class Stage5Parser:
    def __init__(self):
        self.factory=ParserFactory();self.optional={".xls":XlsParser,".ods":OdsParser,".tsv":TsvParser};self.logger=get_logger()
    def parse_file(self,procurement_id:int,item:dict[str,Any])->dict[str,Any]:
        path=Path(str(item.get("local_path") or ""));digest=hashlib.sha256()
        try:
            if not path.is_file():return self._result(procurement_id,item,"","MISSING_FILE",{"reason":"LOCAL_FILE_NOT_FOUND"})
            st=path.stat();expected=item.get("file_size_bytes")
            if expected is not None and int(expected)!=st.st_size:return self._result(procurement_id,item,"","DAMAGED_FILE",{"reason":"SIZE_MISMATCH","expected":int(expected),"actual":st.st_size})
            with path.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):digest.update(block)
            sha=digest.hexdigest();nameclass=classify_name(str(item.get("file_name") or path.name),item.get("archive_member_path"))
            if nameclass=="NON_TARGET_BY_NAME":return self._result(procurement_id,item,sha,"NON_TARGET",{"prefilter":nameclass})
            suffix=path.suffix.lower() or Path(str(item.get("file_name") or "")).suffix.lower();meta={};text="";parser_name=None
            if suffix in {".zip", ".rar", ".7z"} or suffix.startswith(".part") or re.fullmatch(r"\.(?:z\d{2,}|r\d{2,}|\d{3})", suffix):
                return self._result(procurement_id,item,sha,"CONTAINER_ONLY",{"reason":"ARCHIVE_CONTAINER_PROCESSED_BY_STAGE4"},parser_name="ArchiveContainer")
            if suffix==".pdf" and nameclass=="TARGET_BY_NAME":
                text,parsed,finished=parse_pdf_incremental(path,None,"",None,self.logger,lambda:False)
                if not finished:return self._result(procurement_id,item,sha,"PARSE_ERROR",{"reason":"PDF_INCOMPLETE"})
                meta=parsed or {};parser_name="PdfParserIncremental"
            else:
                parser=self.optional[suffix]() if suffix in self.optional else self.factory.get_parser(path)
                if parser is None:return self._result(procurement_id,item,sha,"UNSUPPORTED_FORMAT",{"suffix":suffix})
                parser_name=type(parser).__name__
                if hasattr(parser,"parse_with_meta"):text,meta=parser.parse_with_meta(path)
                else:text=parser.parse(path)
            cls,details=classify_content(text,meta)
            if cls=="TARGET_BY_CONTENT":
                outcome="TARGET_READY"
            elif suffix==".pdf" and (nameclass=="TARGET_BY_NAME" or cls=="UNDETERMINED"):
                outcome="NEEDS_OCR"
            elif nameclass=="TARGET_BY_NAME" and (text.strip() or meta):
                outcome="TARGET_READY"
            else:
                outcome="REVIEW_REQUIRED"
            extra={"prefilter":nameclass,**details}
            if suffix==".gsfx" and not (text.strip() or meta):
                extra["reason"]="GSFX_NATIVE_PARSER_NO_DATA"
            return self._result(procurement_id,item,sha,outcome,extra,text,meta,parser_name)
        except Exception as exc:return self._result(procurement_id,item,digest.hexdigest(),"PARSE_ERROR",{"error_type":type(exc).__name__,"error":str(exc)[:1000]})
    @staticmethod
    def _result(pid:int,item:dict,sha:str,outcome:str,metadata:dict,text:str="",meta:dict|None=None,parser_name:str|None=None)->dict:
        provenance={key:item[key] for key in ("source_table","source_id","canonical_source_document_id","archive_parent_document_file_id","archive_member_path") if item.get(key) is not None}
        return {"procurement_id":int(pid),"document_file_id":item.get("document_file_id"),"physical_download_key":item.get("physical_download_key"),
         "content_sha256":sha or hashlib.sha256(b"").hexdigest(),"parser_name":parser_name,"parser_version":PARSER_VERSION,"outcome":outcome,
         "text_content":text,"structured_data":meta or {},"source_path":item.get("local_path"),"archive_member_path":item.get("archive_member_path"),
         "metadata":{"provenance":provenance,**metadata}}
def process_claimed_job(repository,parser:Stage5Parser,job:dict)->bool:
    stopped=threading.Event(); lost=threading.Event()
    period=max(10,int(repository.lease_seconds/3))
    def renew()->None:
        while not stopped.wait(period):
            try:
                if not repository.heartbeat(job["id"],job["lease_token"]): lost.set(); return
            except Exception: parser.logger.exception("Stage5 lease heartbeat failed",extra={"job_id":job["id"]})
    thread=threading.Thread(target=renew,name=f"stage5-heartbeat-{job['id']}",daemon=True);thread.start()
    try:
        results=[]
        for item in (job.get("file_manifest") or []):
            if lost.is_set() or not repository.heartbeat(job["id"],job["lease_token"]): return False
            results.append(parser.parse_file(job["procurement_id"],item))
        if lost.is_set(): return False
        bad=[r for r in results if r["outcome"] in {"MISSING_FILE","DAMAGED_FILE","PARSE_ERROR"}]
        if bad:return repository.fail(job["id"],job["lease_token"],bad[0]["outcome"],str(bad[0]["metadata"]))
        return repository.complete(job["id"],job["lease_token"],results)
    finally:
        stopped.set();thread.join(timeout=2)
