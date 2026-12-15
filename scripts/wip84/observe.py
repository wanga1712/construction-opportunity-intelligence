"""Timing observers; no scheduling or retry policy."""
import functools
import hashlib
import time
import threading
import socket
import ssl
from context import ART, STOP_NETWORK, event


def timed(obj, name, stage):
    original = getattr(obj, name)
    @functools.wraps(original)
    def call(*args, **kwargs):
        start = time.monotonic()
        error = None
        try:
            result = original(*args, **kwargs)
            if stage == 'claim':
                for task in result or []:
                    event('claimed', queue_id=task['id'], procurement_id=task['procurement_id'],
                          medal=task.get('current_effective_medal'), tier=task.get('work_tier'),
                          priority_score=task.get('priority_score'),
                          selected=task.get('selected_source_document_ids'))
            return result
        except BaseException as exc:
            error = type(exc).__name__
            raise
        finally:
            event(stage, seconds=time.monotonic()-start, error=error)
    setattr(obj, name, call)


def install_http(http, canary=False):
    from document_processor.eis_rate_limit_guard import EisRateLimitBlocked, EisGuardUnavailable
    transport_lock = threading.Lock()
    starts = []
    wire_starts = []
    active = threading.local()
    def observe_wire(original):
        def sendall(sock, data, *args, **kwargs):
            raw = bytes(data)
            if getattr(active, 'value', False) and raw.startswith((b'GET ', b'HEAD ', b'POST ', b'PUT ', b'DELETE ', b'OPTIONS ', b'PATCH ')):
                with transport_lock:
                    now = time.monotonic()
                    gap = now-wire_starts[-1] if wire_starts else None
                    if STOP_NETWORK.is_set() or (gap is not None and gap < 5):
                        STOP_NETWORK.set()
                        event('http_wire_interval_violation', gap_seconds=gap)
                        raise EisRateLimitBlocked()
                    wire_starts.append(now)
                    event('http_wire_start', monotonic=now, gap_seconds=gap,
                          method=raw.split(b' ',1)[0].decode('ascii'))
            return original(sock, data, *args, **kwargs)
        return sendall
    # Plain socket and TLS plaintext boundaries; no scheduling or admission here.
    socket.socket.sendall = observe_wire(socket.socket.sendall)
    ssl.SSLSocket.sendall = observe_wire(ssl.SSLSocket.sendall)
    def actual_request(transport, prepared, **kwargs):
        method, url = prepared.method, prepared.url
        # Observe the native transport boundary; never sleep or grant slots here.
        with transport_lock:
            now = time.monotonic()
            gap = now - starts[-1] if starts else None
            if canary and len(starts) >= 3:
                event('canary_transport_budget_reached', requests=len(starts))
                raise EisRateLimitBlocked()
            if STOP_NETWORK.is_set():
                raise EisRateLimitBlocked()
            if gap is not None and gap < 5.0:
                STOP_NETWORK.set()
                event('http_start_interval_violation', gap_seconds=gap)
                raise EisRateLimitBlocked()
            starts.append(now)
            event('http_transport_start', monotonic=now, gap_seconds=gap,
                  method=method, url_sha256=hashlib.sha256(url.encode()).hexdigest())
        active.value = True
        try:
            response = transport(prepared, **kwargs)
        finally:
            active.value = False
        event('http_transport_finish', status=response.status_code,
              url_sha256=hashlib.sha256(url.encode()).hexdigest())
        if response.status_code in (403, 429):
            STOP_NETWORK.set()
            raise EisRateLimitBlocked()
        return response
    for adapter in set(http.session.adapters.values()):
        assert adapter.max_retries.total == 0, 'Unobserved transport retries are forbidden'
        original_send = adapter._eis_transport_send
        def send(prepared, _send=original_send, **kwargs):
            return actual_request(_send, prepared, **kwargs)
        adapter._eis_transport_send = send
    original = http._request
    def request(method, url, **kwargs):
        if STOP_NETWORK.is_set():
            raise EisRateLimitBlocked()
        start = time.monotonic()
        status = error = None
        try:
            response = original(method, url, **kwargs)
            status = response.status_code
            if status in (403, 429):
                STOP_NETWORK.set()
                raise EisRateLimitBlocked()
            return response
        except Exception as exc:
            error = type(exc).__name__
            if isinstance(exc, (EisRateLimitBlocked, EisGuardUnavailable)) or error == 'EisRateLimited':
                STOP_NETWORK.set()
            raise
        finally:
            event('http', method=method, status=status, error=error,
                  url_sha256=hashlib.sha256(url.encode()).hexdigest(),
                  seconds=time.monotonic()-start,
                  timeout=kwargs.get('timeout'), proxy=bool(kwargs.get('eis_url')))
    http._request = request


def install_raw_extraction(iso):
    import psycopg2
    from document_processor import parse_extractors
    from document_processor.universal_estimate_rows import extract_universal_estimate_rows
    from document_processor.estimate_row_persistence import persist_estimate_rows, ensure_estimate_row_schema
    with psycopg2.connect(**iso) as conn:
        ensure_estimate_row_schema(conn)
    def raw(path, text, procurement_id, document_name, **kwargs):
        start = time.monotonic()
        try:
            rows = extract_universal_estimate_rows(path, procurement_id=procurement_id,
                document_name=document_name, source_document_id=kwargs.get('source_document_id'),
                text=text, line_meta=kwargs.get('line_meta'))
            extracted = time.monotonic()
            with psycopg2.connect(**iso) as conn:
                saved = persist_estimate_rows(conn, rows)
            event('raw_rows', procurement_id=procurement_id, document=document_name,
                  rows=saved, extract_seconds=extracted-start,
                  persist_seconds=time.monotonic()-extracted,
                  seconds=time.monotonic()-start)
        except Exception as exc:
            event('raw_rows_error', procurement_id=procurement_id,
                  document=document_name, error=type(exc).__name__, seconds=time.monotonic()-start)
            raise
    parse_extractors.extract_and_persist = raw
