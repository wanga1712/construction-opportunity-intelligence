"""Native daemon execution with isolated data and observational telemetry."""
import hashlib
import json
import os
import time
import sys
from pathlib import Path
from context import ART, GEN, ROOT, STOP_NETWORK, event, initialize
from observe import install_http, install_raw_extraction, timed


def main():
    iso, prod, cohort = initialize()
    import psycopg2
    import document_processor.pipelines.s13_v2_pipeline as pipeline_module
    # The installed runtime is read-only. Apply the same one-line PDF fix in RAM.
    source = Path(pipeline_module.__file__).read_text()
    needle = '                use_pdf_ocr = ('
    assert source.count(needle) == 1
    source = source.replace(needle, '                parse_path = path\n' + needle)
    exec(compile(source, pipeline_module.__file__, 'exec'), pipeline_module.__dict__)
    install_raw_extraction(iso)
    from document_processor.daemon import DocumentProcessorDaemon
    from document_processor.downloader import Downloader
    from document_processor.parser_factory import ParserFactory
    from document_processor.daemon_maintenance import DaemonMaintenance
    from document_processor.task_pipeline import TaskPipeline
    from document_processor.backends.factory import create_processing_backend
    from document_processor.backends.s13_persistence import S13V2TaskPersistenceService
    from database_work.database_connection import DatabaseManager
    from utils.logger_config import get_logger

    class NoCategoryScoring:
        def process_text(self, *args, **kwargs):
            return []
        def for_categories(self, *args, **kwargs):
            return self

    daemon = DocumentProcessorDaemon.__new__(DocumentProcessorDaemon)
    daemon.logger = get_logger()
    tender = {key: os.environ['DB_' + suffix + '_TENDER'] for key, suffix in
              [('host', 'HOST'), ('port', 'PORT'), ('name', 'DATABASE'),
               ('user', 'USER'), ('password', 'PASSWORD')]}
    db_cfg = dict(iso)
    db_cfg['name'] = db_cfg.pop('dbname')
    daemon.db = DatabaseManager({'tender_monitor': tender, 'document_intelligence': db_cfg})
    daemon.s13_backend = create_processing_backend(os.environ['PROCESSING_BACKEND'], daemon.db)
    daemon.downloader = Downloader(base_dir=ART / 'downloads', db=daemon.db,
        db_alias='tender_monitor', state_repo=daemon.s13_backend.state)
    daemon.parser_factory = ParserFactory()
    daemon.worker_id = int(os.environ['WORKER_ID'])
    daemon.batch_size = int(os.environ['BATCH_SIZE'])
    daemon.sleep_seconds = int(os.getenv('DAEMON_SLEEP_SECONDS', '5'))
    daemon._last_eis_report_at = 0.0
    daemon.memory_limit_bytes = int(os.environ['MEMORY_LIMIT_BYTES'])
    daemon.failed_uploads_dir = ART / 'failed_uploads'
    daemon.failed_uploads_dir.mkdir(exist_ok=True)
    daemon.maintenance = DaemonMaintenance(daemon.s13_backend, daemon.db,
        daemon.worker_id, daemon.memory_limit_bytes, daemon.logger)
    daemon.maintenance.set_downloader(daemon.downloader)
    daemon.match_engine = NoCategoryScoring()
    daemon._scoped_engine = lambda pid: daemon.match_engine
    daemon.pipeline = TaskPipeline(db=daemon.db, downloader=daemon.downloader,
        parser_factory=daemon.parser_factory, matcher=daemon.match_engine, enhancer=None,
        worker_id=daemon.worker_id, failed_uploads_dir=daemon.failed_uploads_dir,
        logger=daemon.logger, is_over_memory_limit=daemon.maintenance.over_memory_limit)
    daemon.s13_pipeline = pipeline_module.S13V2Pipeline(daemon.parser_factory,
        daemon.downloader, daemon.logger, daemon.maintenance.over_memory_limit)
    daemon.s13_persistence = S13V2TaskPersistenceService(daemon.db, pipeline_generation=GEN)
    canary = '--canary' in sys.argv
    install_http(daemon.downloader.http_client, canary=canary)
    timed(daemon.s13_backend.queue, 'claim_batch', 'claim')
    timed(daemon.downloader.archive_extractor, 'extract_recursive', 'unpack')
    timed(daemon.pipeline, 'prefetch_task', 'download_and_unpack')
    timed(daemon.s13_pipeline, 'process_task', 'parse_and_extract')
    timed(daemon.s13_persistence, 'persist_task_result', 'result_persist')
    timed(daemon, '_process_s13v2_task', 'task')
    original_cycle = daemon.run_once
    started = time.monotonic()
    def observed_cycle():
        for name in ('WIP', 'WIP.md', 'docs/WIP', 'docs/WIP.md'):
            p = ROOT / name
            if p.exists() and 'STOP' in [x.strip() for x in p.read_text().splitlines()]:
                raise SystemExit('STOP')
        if STOP_NETWORK.is_set():
            event('run_stopped', reason='EIS_ACCESS_OR_COORDINATION', seconds=time.monotonic()-started)
            raise SystemExit('EIS_ACCESS_OR_COORDINATION')
        # Fail closed, including cycles that only observe a busy coordinator.
        guard = daemon.downloader.eis_guard
        try:
            guard.store.fetch_state(guard.host)
            blocked = guard.is_blocked()
        except Exception:
            STOP_NETWORK.set()
            raise SystemExit('COORDINATION_UNAVAILABLE')
        if blocked:
            event('run_stopped', reason='SHARED_EIS_BLOCKED', seconds=time.monotonic()-started)
            raise SystemExit('SHARED_EIS_BLOCKED')
        with psycopg2.connect(**iso) as conn, conn.cursor() as cur:
            cur.execute('SELECT status, count(*) FROM document_processing_queue GROUP BY status')
            statuses = dict(cur.fetchall())
        event('cycle', statuses=statuses, elapsed_seconds=time.monotonic()-started)
        active = sum(n for s, n in statuses.items() if s in
                     ('PENDING', 'PRE_RESEARCH_WAITING', 'CLAIMED', 'PROCESSING', 'RESEARCHING'))
        if not active:
            event('run_finished', statuses=statuses, seconds=time.monotonic()-started)
            raise SystemExit(0)
        return original_cycle()
    daemon.run_once = observed_cycle
    files = ['daemon.py', 'downloader.py', 'http_client.py', 'concurrency_manager.py',
             'daemon_maintenance.py', 'archive_extractor.py', 'pipelines/s13_v2_pipeline.py',
             'backends/queue_repository.py']
    hashes = {f: hashlib.sha256((Path('/opt/tender_documents_research/document_processor') / f).read_bytes()).hexdigest()
              for f in files}
    (ART / 'runtime_hashes.json').write_text(json.dumps(hashes, indent=2))
    keys = ['MAX_ACTIVE_DOWNLOADS', 'DOWNLOAD_STAGGER_INTERVAL_MS', 'DOWNLOAD_PARALLEL',
            'DOWNLOAD_START_PARALLEL', 'DOWNLOAD_DELAY_SECONDS', 'MAX_DOWNLOAD_RETRIES',
            'BATCH_SIZE', 'DAEMON_SLEEP_SECONDS', 'MEMORY_LIMIT_BYTES', 'QUEUE_LANES',
            'ENABLE_OCR', 'ENABLE_OCR_PAGED', 'DOCUMENT_PROXY_MODE', 'PREFER_STUNNEL_PROXY',
            'BYPASS_PROXY_FOR_LARGE_FILES', 'DIRECT_DOWNLOAD_TIMEOUT', 'HTTP_429_RETRIES']
    event('run_started', effective={k: os.getenv(k) for k in keys},
          shared_coordination_db=prod['dbname'], data_db=iso['dbname'])
    if canary:
        tasks = daemon.s13_backend.queue.claim_batch(worker_id=daemon.worker_id,
            batch_size=daemon.batch_size,
            queue_lanes=[x.strip() for x in os.environ.get('QUEUE_LANES', '').split(',') if x.strip()] or None)
        assert len(tasks) == 1, 'Canary requires one native claim'
        task = tasks[0]
        try:
            daemon.pipeline.prefetch_task(task['id'], task['contract_reg_number'],
                task['table_source'], procurement_id=task['procurement_id'],
                source_id=task.get('source_id'),
                selected_source_document_ids=task.get('selected_source_document_ids'))
        finally:
            daemon.s13_backend.queue.mark_pending(task['id'], 'WIP84_CANARY_NATIVE_RESUME')
            event('canary_prefetch_finished', queue_id=task['id'], stopped=STOP_NETWORK.is_set())
        return
    daemon.run_forever()


if __name__ == '__main__':
    main()
