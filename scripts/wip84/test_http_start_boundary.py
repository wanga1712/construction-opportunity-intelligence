"""Deterministic regression: post-throttle delay can collapse actual HTTP spacing.
No network calls. Isolated PostgreSQL only. Expected safety finding is FAIL.
"""
import json
import time
from context import ROOT, initialize

iso, _, _ = initialize()
import psycopg2
from document_processor.concurrency_manager import DownloadCoordinator
from document_processor.http_client import HttpFileClient
from types import SimpleNamespace
DownloadCoordinator._get_connection = lambda self: psycopg2.connect(**iso)
c = DownloadCoordinator()
class Guard:
    def ensure_request_allowed(self, *args, **kwargs): pass
    def record_request_start(self, *args, **kwargs):
        if not starts:
            time.sleep(6)  # Simulate latency after admission, before transport.
        return 0
    def record_request_finish(self, *args, **kwargs): pass
c.guard = Guard()
client = HttpFileClient(None, None, c.logger, guard=Guard())
client.set_request_gate(c.request_slot)
starts = []
def transport(*args, **kwargs):
    starts.append(time.monotonic())
    return SimpleNamespace(status_code=200)
client.session.request = transport
with psycopg2.connect(**iso) as conn, conn.cursor() as cur:
    cur.execute('SELECT count(*) FROM download_throttle')
    assert cur.fetchone()[0] == 0
    cur.execute("INSERT INTO download_throttle(id,last_start_at) VALUES(1,clock_timestamp()-interval '10 seconds')")
try:
    client._request('GET', 'https://zakupki.gov.ru/test', request_type='DOWNLOAD')
    client._request('GET', 'https://localhost/proxy', request_type='DOWNLOAD', eis_url='https://zakupki.gov.ru/test')
    gap = starts[1] - starts[0]
    assert gap < 5, 'Expected reproduction did not occur'
    result = dict(reproduction='CONFIRMED', safety_requirement='FAIL', network_requests=0,
                  actual_mock_transport_gap_seconds=gap,
                  explanation='Delay after throttle commit does not reserve the eventual HTTP start')
    (ROOT / 'docs/diagnostics/wip8_4/http_start_boundary.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))
finally:
    with psycopg2.connect(**iso) as conn, conn.cursor() as cur:
        cur.execute('DELETE FROM download_throttle WHERE id=1')
