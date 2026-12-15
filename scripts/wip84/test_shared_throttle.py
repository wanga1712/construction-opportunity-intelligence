"""Concurrent PostgreSQL checks of the installed throttle candidate, without HTTP."""
import concurrent.futures as cf
import hashlib
from datetime import datetime
import json
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path('/opt/construction-opportunity-intelligence')
ART = Path('/data/tender-documents/wip84-20261215')
sys.path[:0] = ['/opt/tender_documents_research', '/opt/CRM_Streamlit']
import os
os.chdir(ROOT)
for key, value in json.loads((ART / 'effective_env.private.json').read_text()).items():
    os.environ[key] = str(value)
from dotenv import load_dotenv
load_dotenv('/opt/tender_documents_research/.env', override=False)
import psycopg2
from document_processor import concurrency_manager as installed
source = (ART / 'throttle-backup/original.py').read_bytes()
assert hashlib.sha256(Path(installed.__file__).read_bytes()).hexdigest() in ('e0c9a56aee219509843ac0e8720d43384ec51de4bddd06a66e91c6ef4af78534', 'ab6083040b8dcbb6a86a86d2d99890e5d154fa724f9ed570554cdcf9b4bf5f46')
assert hashlib.sha256(source).hexdigest() == 'e0c9a56aee219509843ac0e8720d43384ec51de4bddd06a66e91c6ef4af78534'
assert source.count(b'NOW()') == 2
candidate = source.replace(b'NOW()', b'clock_timestamp()')
module = SimpleNamespace(__name__='document_processor.throttle_candidate', __package__='document_processor')
exec(compile(candidate, str(installed.__file__), 'exec'), module.__dict__)
original_connect = installed.DownloadCoordinator._get_connection

def connect():
    connection = original_connect(installed.DownloadCoordinator())
    params = connection.get_dsn_parameters()
    connection.close()
    params['dbname'] = 'crm_wip84_documents_20261215'
    params['password'] = os.environ.get('S13_DOCUMENT_DB_PASSWORD', '')
    connection = psycopg2.connect(**params)
    assert connection.get_dsn_parameters()['dbname'] == 'crm_wip84_documents_20261215'
    return connection

module.DownloadCoordinator._get_connection = lambda self: connect()
c = module.DownloadCoordinator()
assert c.max_downloads == 4
assert c.stagger_interval == 5
class Guard:
    def ensure_request_allowed(self, *args, **kwargs): pass
    def record_request_start(self, *args, **kwargs): return 0
    def record_request_finish(self, *args, **kwargs): pass
c.guard = Guard()
results = {'production_writes': 0, 'http_requests': 0, 'tests': {}}

def statement(query, args=None):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, args)
            return cursor.fetchall() if cursor.description else []

def unlocked():
    rows = statement("SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND database=(SELECT oid FROM pg_database WHERE datname=current_database()) AND objid BETWEEN 13000 AND 13004")
    assert rows[0][0] == 0, rows

before = statement('SELECT id,last_start_at FROM download_throttle ORDER BY id')
assert before == [], 'Do not replace existing isolated limiter state'
statement("INSERT INTO download_throttle(id,last_start_at) VALUES (1,clock_timestamp()-interval '10 seconds')")
started = time.monotonic()
try:
    barrier = threading.Barrier(6)
    starts = []
    def execute(index):
        barrier.wait()
        with c.acquire_slot():
            starts.append((time.monotonic(), statement('SELECT last_start_at FROM download_throttle WHERE id=1')[0][0].isoformat()))
            if index == 2:
                raise ValueError('expected worker failure')
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(execute, index) for index in range(6)]
        errors = []
        for future in futures:
            try: future.result()
            except ValueError as error: errors.append(str(error))
    starts.sort()
    gaps = [b[0]-a[0] for a,b in zip(starts, starts[1:])]
    stored = [datetime.fromisoformat(item[1]) for item in starts]
    database_gaps = [(b-a).total_seconds() for a,b in zip(stored, stored[1:])]
    assert min(database_gaps) >= 5, database_gaps
    assert min(gaps) >= 4.99, gaps  # Post-admission Python scheduling jitter
    assert errors == ['expected worker failure']
    unlocked()
    results['tests']['six_workers_and_error_release'] = {'observed_admission_gaps_seconds': gaps, 'database_start_gaps_seconds': database_gaps, 'starts': starts}
    for kind in ('advisory', 'row', 'slots'):
        holder = connect()
        holder.autocommit = kind != 'row'
        cursor = holder.cursor()
        if kind == 'advisory': cursor.execute('SELECT pg_advisory_lock(13000)')
        elif kind == 'row': cursor.execute('SELECT * FROM download_throttle WHERE id=1 FOR UPDATE')
        else:
            for slot in range(13001,13005): cursor.execute('SELECT pg_advisory_lock(%s)', (slot,))
        admitted = threading.Event()
        def waiter():
            with c.acquire_slot(): admitted.set()
        with cf.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(waiter)
            time.sleep(2)
            assert not admitted.is_set(), kind
            if kind == 'row': holder.commit()
            holder.close()
            future.result(timeout=20)
        unlocked()
        results['tests'][kind + '_wait'] = 'PASS'
    original_throttle = c._throttle
    def fail(cursor): raise RuntimeError('injected throttle error')
    c._throttle = fail
    try:
        with c.acquire_slot(): raise AssertionError('admitted on throttle failure')
    except RuntimeError: pass
    c._throttle = original_throttle
    unlocked()
    results['tests']['throttle_error_release'] = 'PASS'
    from document_processor.http_client import HttpFileClient
    client = HttpFileClient(None, None, c.logger, guard=Guard())
    client.set_request_gate(c.request_slot)
    transport = Mock(side_effect=AssertionError('HTTP must not run'))
    client.session.request = transport
    def unavailable(): raise psycopg2.OperationalError('injected shared limiter unavailable')
    c._get_connection = unavailable
    for endpoint, original in [('https://zakupki.gov.ru/test', None), ('https://localhost/proxy', 'https://zakupki.gov.ru/test')]:
        for attempt in range(3):
            try:
                client._request('GET', endpoint, request_type='DOWNLOAD', eis_url=original)
                raise AssertionError('admitted without limiter')
            except psycopg2.OperationalError: pass
    assert transport.call_count == 0
    results['tests']['unavailable_direct_proxy_retries'] = 'PASS'
    c._get_connection = connect
    mixed_starts = []
    def fake_transport(*args, **kwargs):
        mixed_starts.append(time.monotonic())
        return SimpleNamespace(status_code=200)
    client.session.request = fake_transport
    for endpoint, original in [('https://zakupki.gov.ru/test', None),
                               ('https://localhost/proxy', 'https://zakupki.gov.ru/test'),
                               ('https://zakupki.gov.ru/test', None)]:
        client._request('GET', endpoint, request_type='DOWNLOAD', eis_url=original)
    mixed_gaps = [b-a for a,b in zip(mixed_starts,mixed_starts[1:])]
    results['tests']['direct_proxy_repeated_transport_starts'] = dict(
        network=False, starts=len(mixed_starts), gaps_seconds=mixed_gaps)
    assert min(mixed_gaps) >= 5, mixed_gaps

    results['status'] = 'PASS'
except BaseException as exc:
    results['status'] = 'FAIL'
    results['error'] = type(exc).__name__
    raise
finally:
    statement('DELETE FROM download_throttle WHERE id=1')
    assert statement('SELECT id,last_start_at FROM download_throttle ORDER BY id') == before
    results['elapsed_seconds'] = time.monotonic()-started
    results['original_sha256'] = hashlib.sha256(source).hexdigest()
    results['candidate_sha256'] = hashlib.sha256(candidate).hexdigest()
    destination = ROOT / 'docs/diagnostics/wip8_4/throttle_tests.json'
    destination.write_text(json.dumps(results, indent=2)+'\n')
    print(json.dumps(results, indent=2))
