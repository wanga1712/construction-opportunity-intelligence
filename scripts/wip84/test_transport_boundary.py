"""Strict transport-boundary regression: isolated PostgreSQL, no EIS network.
Reuse the prior lock/slot/fail-closed cases and add separate-process/crash/hop cases.
"""
import concurrent.futures as cf
import importlib.util
import io
import json
import multiprocessing as mp
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from context import ROOT, ART, initialize

iso, _, _ = initialize()
import psycopg2
from document_processor import concurrency_manager as cm, http_client as hc
BACKUP = ART / 'http-boundary-backup'
for module, name in [(cm, 'concurrency_manager.py'), (hc, 'http_client.py')]:
    exec(compile((BACKUP/(name+'.candidate')).read_text(), name, 'exec'), module.__dict__)
spec = importlib.util.spec_from_file_location('document_processor.http_start_boundary',
    ROOT/'tender_documents_research/document_processor/http_start_boundary.py')
helper = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = helper
spec.loader.exec_module(helper)
cm.DownloadCoordinator._get_connection = lambda self: psycopg2.connect(**iso)

class Guard:
    def ensure_request_allowed(self, *a, **k): pass
    def record_request_start(self, *a, **k): return 0
    def record_request_finish(self, *a, **k): pass
    def record_429(self, *a, **k): pass


def client():
    coordinator = cm.DownloadCoordinator()
    coordinator.guard = Guard()
    assert coordinator.max_downloads == 4 and coordinator.stagger_interval == 5
    c = hc.HttpFileClient('http://127.0.0.1/proxy', 'endpoint', coordinator.logger, guard=Guard())
    c.set_request_gate(coordinator.request_slot)
    return c, coordinator


def statement(sql, values=None):
    with psycopg2.connect(**iso) as conn, conn.cursor() as cur:
        cur.execute(sql, values)
        return cur.fetchall() if cur.description else []


def unlocked():
    assert statement("SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND database=(SELECT oid FROM pg_database WHERE datname=current_database()) AND objid BETWEEN 13000 AND 13004")[0][0] == 0


def response(prepared, status=200, location=None):
    import requests
    r = requests.Response()
    r.status_code = status
    r.url = prepared.url
    r.request = prepared
    r._content = b'test file'
    r.raw = io.BytesIO(r._content)
    r.headers['Content-Type'] = 'application/octet-stream'
    if location: r.headers['Location'] = location
    return r


def mock_transport(c, callback):
    for a in set(c.session.adapters.values()): a._eis_transport_send = callback


def process_request(index, barrier, events):
    c, _ = client()
    if index == 0:
        class Delayed(Guard):
            def record_request_start(self, *a, **k):
                time.sleep(6)  # Deliberately inside admission-to-transport window.
                return 0
        c.guard = Delayed()
    def send(prepared, **kwargs):
        events.put((index, time.monotonic()))
        return response(prepared)
    mock_transport(c, send)
    barrier.wait()
    c._request('GET', 'https://zakupki.gov.ru/process')


def crash_request(events):
    c, _ = client()
    def send(prepared, **kwargs):
        events.put(('crashed_start', time.monotonic()))
        time.sleep(100)  # Parent terminates while headers/row lock are outstanding.
    mock_transport(c, send)
    c._request('GET', 'https://zakupki.gov.ru/crash')


results = dict(status='RUNNING', eis_network_requests=0, production_writes=0, tests={})
started = time.monotonic()
assert statement('SELECT id FROM download_throttle') == [], 'Do not reset existing state'
statement("INSERT INTO download_throttle(id,last_start_at) VALUES(1,clock_timestamp()-interval '10 seconds')")
try:
    ctx = mp.get_context('fork')
    events = ctx.Queue()
    barrier = ctx.Barrier(3)
    workers = [ctx.Process(target=process_request, args=(i, barrier, events)) for i in range(3)]
    for p in workers: p.start()
    starts = sorted([events.get(timeout=70) for _ in workers], key=lambda x:x[1])
    for p in workers:
        p.join(15)
        assert p.exitcode == 0
    gaps = [b[1]-a[1] for a,b in zip(starts, starts[1:])]
    assert min(gaps) >= 5, gaps
    unlocked()
    results['tests']['processes_and_post_admission_delay'] = dict(gaps_seconds=gaps, starts=starts)
    print('PASS processes_and_post_admission_delay', flush=True)

    c, coord = client()
    for kind in ('advisory', 'row', 'slots'):
        holder = psycopg2.connect(**iso)
        holder.autocommit = kind != 'row'
        cur = holder.cursor()
        if kind == 'advisory': cur.execute('SELECT pg_advisory_lock(13000)')
        elif kind == 'row': cur.execute('SELECT * FROM download_throttle WHERE id=1 FOR UPDATE')
        else:
            for slot in range(13001,13005): cur.execute('SELECT pg_advisory_lock(%s)',(slot,))
        arrived = threading.Event()
        mock_transport(c, lambda prepared, **kw: (arrived.set(), response(prepared))[1])
        with cf.ThreadPoolExecutor(1) as pool:
            f = pool.submit(c._request, 'GET', 'https://zakupki.gov.ru/wait')
            time.sleep(1)
            assert not arrived.is_set()
            holder.close()
            f.result(timeout=15)
        unlocked()
        results['tests'][kind+'_wait'] = 'PASS'
    print('PASS advisory/row/slots waits', flush=True)

    starts = []
    def transport(prepared, **kw):
        starts.append((prepared.method, prepared.url, time.monotonic()))
        if prepared.url.endswith('/redirect'):
            return response(prepared, 302, 'http://127.0.0.1/redirect-target')
        if '/exception' in prepared.url: raise OSError('injected transport failure')
        return response(prepared)
    mock_transport(c, transport)
    c._request('GET','https://zakupki.gov.ru/direct')
    c._request('GET','http://127.0.0.1/proxy',eis_url='https://zakupki.gov.ru/proxy')
    c.request_head('https://zakupki.gov.ru/head')
    c._request('GET','https://zakupki.gov.ru/redirect')
    for _ in range(3):
        try: c._request('GET','https://zakupki.gov.ru/exception')
        except OSError: pass
    # Native proxy method and direct fallback use exactly this adapter boundary.
    directory = ART/'transport-test-files'
    directory.mkdir(exist_ok=True)
    assert c.try_download_with_proxy(directory,'https://zakupki.gov.ru/file','test-proxy.bin')
    assert c.try_download_direct(directory,'https://zakupki.gov.ru/file','test-direct.bin')
    gaps = [b[2]-a[2] for a,b in zip(starts,starts[1:])]
    assert min(gaps) >= 5, gaps
    unlocked()
    results['tests']['direct_proxy_head_redirect_fallback_retry_exception'] = dict(starts=starts,gaps_seconds=gaps)
    print('PASS HTTP hop paths and exceptions', flush=True)

    # Crash while actual transport is entered, before timestamp/COMMIT.
    crash_events = ctx.Queue()
    p = ctx.Process(target=crash_request,args=(crash_events,))
    p.start()
    _, crashed_at = crash_events.get(timeout=20)
    p.terminate(); p.join(10)
    after = []
    mock_transport(c, lambda prepared, **kw: (after.append(time.monotonic()),response(prepared))[1])
    c._request('GET','https://zakupki.gov.ru/after-crash')
    gap = after[0]-crashed_at
    assert gap >= 5, gap
    unlocked()
    results['tests']['crash_releases_row_and_slots'] = dict(gap_seconds=gap,exitcode=p.exitcode)
    print('PASS crash recovery', flush=True)

    attempts = []
    mock_transport(c,lambda *a,**k: attempts.append(time.monotonic()))
    def unavailable(): raise psycopg2.OperationalError('injected PostgreSQL unavailable')
    coord._get_connection = unavailable
    for endpoint, source in [('https://zakupki.gov.ru/test',None),('http://127.0.0.1/proxy','https://zakupki.gov.ru/test')]:
        for _ in range(3):
            try: c._request('GET',endpoint,eis_url=source)
            except psycopg2.OperationalError: pass
            else: raise AssertionError('Request admitted without PostgreSQL')
    c.set_request_gate(lambda kind: None)
    try: c._request('GET','https://zakupki.gov.ru/absent-limiter')
    except RuntimeError: pass
    else: raise AssertionError('Missing coordinator admitted transport')
    assert not attempts
    results['tests']['unavailable_pg_and_limiter_zero_requests'] = 'PASS'

    # Real HTTP transport to loopback only; arrival is measured by HTTP server.
    arrivals = []
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            arrivals.append(time.monotonic())
            self.send_response(200)
            self.send_header('Content-Length','4')
            self.end_headers()
            self.wfile.flush()
            time.sleep(7)  # Body stays open while another request receives headers.
            self.wfile.write(b'data')
        def log_message(self,*a): pass
    server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread = threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    c, _ = client()
    url = 'http://127.0.0.1:'+str(server.server_port)+'/stream'
    first = c._request('GET',url,eis_url='https://zakupki.gov.ru/test',stream=True)
    second = c._request('GET',url,eis_url='https://zakupki.gov.ru/test',stream=True)
    assert arrivals[1]-arrivals[0] >= 5
    assert arrivals[1]-arrivals[0] < 7, 'Lock held over streamed body'
    first.close();second.close();server.shutdown();server.server_close()
    results['tests']['real_loopback_http_and_parallel_bodies'] = dict(arrival_gap_seconds=arrivals[1]-arrivals[0])
    results['status'] = 'PASS'
finally:
    statement('DELETE FROM download_throttle WHERE id=1')
    unlocked()
    results['elapsed_seconds'] = time.monotonic()-started
    (ROOT/'docs/diagnostics/wip8_4/transport_boundary_tests.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results),flush=True)
