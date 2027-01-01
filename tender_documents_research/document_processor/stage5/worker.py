"""Stage5 polling worker; deployment is separately gated by its schema."""
from __future__ import annotations
import os,socket,time,logging
from document_processor.backends.factory import _load_s13_dsn
from document_processor.stage5.producer import enqueue_ready
from document_processor.stage5.queue_repository import Stage5ParseQueueRepository
from document_processor.stage5.parser_service import Stage5Parser,process_claimed_job
def run_once(worker_id:str|None=None,enqueue:bool=True)->bool:
    wid=worker_id or f"{socket.gethostname()}:{os.getpid()}";dsn=_load_s13_dsn()
    if enqueue: enqueue_ready(dsn)
    repo=Stage5ParseQueueRepository(dsn);job=repo.claim_next(wid)
    return False if not job else process_claimed_job(repo,Stage5Parser(),job)
def main():
    interval=max(5,int(os.getenv("STAGE5_POLL_SECONDS","30")));wid=os.getenv("STAGE5_WORKER_ID") or f"{socket.gethostname()}:{os.getpid()}"
    enqueue_interval=max(60,int(os.getenv("STAGE5_ENQUEUE_INTERVAL_SECONDS","300")))
    next_enqueue=0.0
    while True:
        now=time.monotonic();should_enqueue=now>=next_enqueue
        try:
            done=run_once(wid,enqueue=should_enqueue)
            if should_enqueue: next_enqueue=time.monotonic()+enqueue_interval
        except Exception:
            logging.exception("Stage5 iteration failed");done=False
            if should_enqueue: next_enqueue=time.monotonic()+min(enqueue_interval,60)
        if not done:time.sleep(interval)
if __name__=="__main__":main()
