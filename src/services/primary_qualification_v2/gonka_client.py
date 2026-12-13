"""Verified WIP-7.11 line-oriented SSE transport for DeepSeek V4 Flash."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Mapping

from .sse_client import StreamState, consume_sse

MODEL = "deepseek-ai/DeepSeek-V4-Flash-0731"


def call_deepseek(
    endpoint: str,
    api_key: str,
    system_prompt: str,
    user_content: str,
    raw_stream_path: str | Path,
) -> dict[str, Any]:
    """Make one streaming request; do not retry or fall back on any error."""
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "stream": True,
        "temperature": 0.1,
        "reasoning_effort": "none",
    }
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    request = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
        method="POST",
    )
    raw_path = Path(raw_stream_path)
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(raw_path.parent, 0o700)
    state = StreamState()
    started = time.monotonic()
    started_at = dt.datetime.now(dt.timezone.utc).isoformat()
    result: dict[str, Any] = {
        "started_at_utc": started_at,
        "model": MODEL,
        "parameters": {"stream": True, "temperature": 0.1, "reasoning_effort": "none"},
        "request_body_bytes": len(body),
        "request_body_sha256": hashlib.sha256(body).hexdigest(),
        "http_status": None,
        "provider_request_id": None,
        "usage": None,
        "reasoning": "",
        "content": "",
        "finish_reasons": [],
        "done": False,
        "transport_error": None,
        "raw_stream_file": str(raw_path),
    }
    try:
        try:
            response = urllib.request.urlopen(request)
        except urllib.error.HTTPError as error:
            result["http_status"] = error.code
            result["provider_request_id"] = _request_id(error.headers)
            with raw_path.open("wb") as raw:
                raw.write(error.read())
                raw.flush()
                os.fsync(raw.fileno())
            return result
        result["http_status"] = response.status
        result["provider_request_id"] = _request_id(response.headers)
        with response, raw_path.open("wb") as raw:
            consume_sse(response, raw, state)
            raw.flush()
            os.fsync(raw.fileno())
        result["provider_request_id"] = result["provider_request_id"] or state.request_id
        result["usage"] = state.usage
        result["reasoning"] = state.reasoning
        result["content"] = state.content
        result["finish_reasons"] = state.finish_reasons
        result["done"] = state.done
        if state.errors:
            result["sse_errors"] = state.errors
    except Exception as error:  # provider and stream failures are data, not control flow
        result["transport_error"] = f"{type(error).__name__}: {error}"
    finally:
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        result["raw_body_bytes"] = raw_path.stat().st_size if raw_path.exists() else 0
    return result


def _request_id(headers: Mapping[str, Any] | None) -> str | None:
    if not headers:
        return None
    return next(
        (value for key, value in headers.items() if key.lower() in ("x-request-id", "request-id")),
        None,
    )
