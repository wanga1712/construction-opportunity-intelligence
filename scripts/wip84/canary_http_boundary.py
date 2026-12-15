"""Two existing cohort URLs through the installed native transport."""
from context import initialize, ART, event, STOP_NETWORK
from observe import install_http
iso, prod, cohort = initialize()
import psycopg2
from document_processor.http_client import HttpFileClient
from document_processor.concurrency_manager import DownloadCoordinator
# Resolve existing cohort file URLs, never modify originals or queue state.
with psycopg2.connect(**iso) as conn, conn.cursor() as cur:
    cur.execute("SELECT id,url FROM document_files WHERE queue_id=442 AND download_status='COMPLETED' ORDER BY id LIMIT 2")
    files = cur.fetchall()
assert len(files)==2
from document_processor.downloader import Downloader
client = Downloader(base_dir=ART/'downloads').http_client
coordinator = DownloadCoordinator()
client.set_request_gate(coordinator.request_slot)
install_http(client,canary=True)
folder = ART/'http-boundary-canary'
folder.mkdir(exist_ok=True)
for file_id,url in files:
    assert not STOP_NETWORK.is_set()
    result=client.try_download_direct(folder,url,suggested_filename=str(file_id)+'.bin')
    assert result is not None
    event('http_boundary_canary_file',file_id=file_id,bytes=result.stat().st_size)
event('http_boundary_canary_finished',requests=2)
