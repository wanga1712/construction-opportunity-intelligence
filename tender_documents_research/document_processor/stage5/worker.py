"""Stage5 polling worker; deployment is separately gated by its schema."""
from __future__ import annotations
import os,socket,time,logging
from document_processor.backends.factory import _load_s13_dsn
from document_processor.stage5.producer import enqueue_ready
from document_processor.stage5.queue_repository import Stage5ParseQueueRepository
from document_processor.stage5.parser_service import Stage5Parser,process_claimed_job
def run_once(worker_id:str|None=None)->bool:
    wid=worker_id or f"{socket.gethostname()}:{os.getpid()}";dsn=_load_s13_dsn()
    enqueue_ready(dsn);repo=Stage5ParseQueueRepository(dsn);job=repo.claim_next(wid)
    return False if not job else process_claimed_job(repo,Stage5Parser(),job)
def main():
    interval=max(5,int(os.getenv("STAGE5_POLL_SECONDS","30")));wid=os.getenv("STAGE5_WORKER_ID") or f"{socket.gethostname()}:{os.getpid()}"
    while True:
        try:done=run_once(wid)
        except Exception:logging.exception("Stage5 iteration failed");done=False
        if not done:time.sleep(interval)
if __name__=="__main__":main()
