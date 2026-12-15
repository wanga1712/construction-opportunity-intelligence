"""Shared HTTP adapter boundary; PostgreSQL lock ends at response headers."""
import contextvars
import time
from contextlib import contextmanager

from .concurrency_manager import get_current_eis_concurrency
from .eis_rate_limit_guard import (EisRateLimited, extract_xid, is_eis_url,
                                   parse_retry_after)

_REQUEST = contextvars.ContextVar("eis_http_request", default=("DOWNLOAD", None))


@contextmanager
def request_context(request_type, guarded_url):
    token = _REQUEST.set((request_type, guarded_url))
    try:
        yield
    finally:
        _REQUEST.reset(token)


def install_transport_boundary(client, session):
    for adapter in set(session.adapters.values()):
        if adapter.max_retries.total != 0:
            raise RuntimeError("EIS transport must not contain hidden retries")
        adapter._eis_transport_send = adapter.send

        def send(prepared, _adapter=adapter, **kwargs):
            request_type, source_url = _REQUEST.get()
            guarded_url = source_url if is_eis_url(source_url or "") else prepared.url
            if not is_eis_url(guarded_url):
                return _adapter._eis_transport_send(prepared, **kwargs)
            coordinator = getattr(client._request_gate, "__self__", None)
            if not callable(getattr(coordinator, "http_start_slot", None)):
                raise RuntimeError("Shared EIS transport coordinator unavailable")
            with client._request_gate(request_type):
                acquired = client._acquire_download_start(guarded_url)
                try:
                    with coordinator.http_start_slot():
                        # Re-check after every lock wait, for redirects/retries too.
                        client.guard.ensure_request_allowed(request_type)
                        event_id = client.guard.record_request_start(
                            request_type, guarded_url, get_current_eis_concurrency())
                        started = time.monotonic()
                        try:
                            response = _adapter._eis_transport_send(prepared, **kwargs)
                        except BaseException as exc:
                            client.guard.record_request_finish(event_id, None,
                                duration_ms=int((time.monotonic()-started)*1000),
                                error_class=type(exc).__name__)
                            raise
                        # HTTPAdapter.send returns at headers, before streamed body.
                        duration = int((time.monotonic()-started)*1000)
                        if response.status_code == 429:
                            retry_after = parse_retry_after(response.headers.get("Retry-After"))
                            # Never consume a potentially large streamed body under the lock.
                            xid = extract_xid(response.headers.get("X-Request-ID", ""))
                            client.guard.record_request_finish(event_id, 429,
                                duration_ms=duration, xid=xid, retry_after=retry_after)
                            client.guard.record_429(guarded_url, retry_after, xid,
                                                   get_current_eis_concurrency())
                            headers = dict(response.headers)
                            response.close()
                            raise EisRateLimited(guarded_url, retry_after, xid, headers)
                        client.guard.record_request_finish(event_id, response.status_code,
                                                          duration_ms=duration)
                        return response
                finally:
                    client._release_download_start(acquired)
        adapter.send = send
