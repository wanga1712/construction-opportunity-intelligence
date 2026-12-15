"""Historical cohort isolation; reuse installed S13 runtime, never deploy it."""
import hashlib
import json
import os
import threading
import time
from pathlib import Path

ROOT = Path('/opt/construction-opportunity-intelligence')
ART = Path('/data/tender-documents/wip84-20261215')
DB = 'crm_wip84_documents_20261215'
GEN = 'S13_V4_EXHAUSTIVE_CONTEXT'
MANIFEST = Path('/opt/CRM_Streamlit_wip34_s2/primary_qualification_staging/diagnostics/wip8_2/saved484.json')
LOCK = threading.Lock()
STOP_NETWORK = threading.Event()


def event(stage, **values):
    with LOCK, (ART / 'events.jsonl').open('a') as f:
        f.write(json.dumps(dict(stage=stage, at=time.time(), **values), default=str) + '\n')


def initialize():
    import sys
    os.environ.update(json.loads((ART / 'effective_env.private.json').read_text()))
    os.chdir(ART)
    sys.path[:0] = ['/opt/tender_documents_research', '/opt/CRM_Streamlit']
    from dotenv import load_dotenv
    load_dotenv('/opt/tender_documents_research/.env')
    load_dotenv('/opt/tender_documents_research/database_work/db_credintials.env')
    import psycopg2
    from document_processor.backends.factory import _load_s13_dsn
    prod = _load_s13_dsn()
    assert prod['dbname'] == 'document_intelligence'
    raw_connect = psycopg2.connect
    iso = dict(prod, dbname=DB)

    def isolated_connect(*args, **kwargs):
        conn = raw_connect(*args, **kwargs)
        if conn.info.dbname != DB:
            conn.set_session(readonly=True)
        return conn

    # Every incidental source/CRM connection is read-only, including reconnects.
    psycopg2.connect = isolated_connect
    from document_processor.concurrency_manager import DownloadCoordinator
    from document_processor.eis_rate_limit_store import PostgresEisStateStore
    from document_processor.eis_rate_limit_guard import get_eis_guard

    def coordinator_connection(self):
        return raw_connect(**prod)

    def guard_connection(self):
        conn = raw_connect(**prod)
        conn.autocommit = False
        return conn

    # Only existing coordination SQL may use writable production connections.
    DownloadCoordinator._get_connection = coordinator_connection
    PostgresEisStateStore._new_connection = guard_connection
    guard = get_eis_guard()  # Capture production DSN before switching data DB.
    guard.store.fetch_state(guard.host)  # Fail closed before any network work.
    os.environ['S13_DOCUMENT_DB_NAME'] = DB
    os.environ['DOCUMENT_PIPELINE_GENERATION'] = GEN
    os.environ['REQUEUE_ERRORS'] = '0'
    os.environ['POST_PARSE_CATEGORY_PROJECTION_ENABLED'] = '0'
    os.environ['DOCUMENT_DOWNLOAD_DIR'] = str(ART / 'downloads')
    os.environ['FAILED_UPLOADS_DIR'] = str(ART / 'failed_uploads')
    # Fixed authority identity, not current CRM statuses, for historical claims.
    manifest_bytes = MANIFEST.read_bytes()
    assert hashlib.sha256(manifest_bytes).hexdigest() == '2f3baf91c7121d3169f1a4f3cc27b94438f9f9d04ec495cbdc5b35fef5ebcb14'
    cohort = json.loads(manifest_bytes)
    assert len(cohort) == len({x['canonical']['id'] for x in cohort}) == 484
    from document_processor.backends import queue_repository
    queue_repository.load_current_actionable_procurement_ids = lambda: set()
    queue_repository.load_document_discovery_procurement_ids = lambda: {int(x['canonical']['id']) for x in cohort}
    # The existing source resolver must use approved runtime S7 credentials.
    import src.services.commercial_routing_v3.document_links as links
    links._s7_dsn = lambda: dict(
        host=os.environ['DB_HOST_TENDER'], port=os.environ['DB_PORT_TENDER'],
        dbname=os.environ['DB_DATABASE_TENDER'], user=os.environ['DB_USER_TENDER'],
        password=os.environ['DB_PASSWORD_TENDER'])
    return iso, prod, cohort
