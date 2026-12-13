from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from typing import Any, BinaryIO, Iterable


@dataclass
class StreamState:
    started: float = field(default_factory=time.monotonic)
    last_event: float | None = None
    events: int = 0
    reasoning: str = ""
    content: str = ""
    usage: dict[str, Any] | None = None
    request_id: str | None = None
    finish_reasons: list[Any] = field(default_factory=list)
    done: bool = False
    connection: str = "CONNECTED"
    errors: list[str] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            now = time.monotonic()
            age = None if self.last_event is None else now - self.last_event
            return {
                "elapsed": now - self.started,
                "last_event_age": age,
                "events": self.events,
                "reasoning_chars": len(self.reasoning),
                "content_chars": len(self.content),
                "connection": self.connection,
                "request_id": self.request_id,
            }

    def absorb(self, event: dict[str, Any]) -> None:
        with self._lock:
            self.events += 1
            self.last_event = time.monotonic()
            self.request_id = event.get("id", self.request_id)
            if isinstance(event.get("usage"), dict):
                self.usage = event["usage"]
            choices = event.get("choices") or []
            for choice in choices:
                delta = choice.get("delta") or {}
                # Providers may expose the same reasoning in aliases; count one field only.
                reasoning = next((delta[k] for k in ("reasoning_content", "reasoning", "analysis") if isinstance(delta.get(k), str)), "")
                content = next((delta[k] for k in ("content", "text") if isinstance(delta.get(k), str)), "")
                self.reasoning += reasoning
                self.content += content
                finish = choice.get("finish_reason")
                if finish is not None:
                    self.finish_reasons.append(finish)
            if event.get("_done"):
                self.done = True


def consume_sse(lines: Iterable[bytes], raw: BinaryIO, state: StreamState) -> None:
    """Consume line-oriented SSE; each received byte line is persisted before parsing."""
    data_lines: list[bytes] = []
    for line in lines:
        if isinstance(line, str):
            line = line.encode("utf-8")
        raw.write(line)
        raw.flush()
        stripped = line.rstrip(b"\r\n")
        if not stripped:
            if data_lines:
                _dispatch(data_lines, state)
                data_lines = []
            continue
        if stripped.startswith(b"data:"):
            data_lines.append(stripped[5:].lstrip())
    if data_lines:
        _dispatch(data_lines, state)
    with state._lock:
        state.connection = "CLOSED"


def _dispatch(data_lines: list[bytes], state: StreamState) -> None:
    data = b"\n".join(data_lines).decode("utf-8", "replace")
    if data.strip() == "[DONE]":
        state.absorb({"_done": True})
        return
    try:
        event = json.loads(data)
    except (ValueError, TypeError) as exc:
        with state._lock:
            state.errors.append(f"invalid SSE JSON: {exc}")
        return
    if isinstance(event, dict):
        state.absorb(event)


def monitor(state: StreamState, source_id: int, stop: threading.Event, interval: float = 30.0, stalled_after: float = 60.0) -> None:
    """Read only counters/timestamps; never touches the transport or stops generation."""
    while not stop.wait(interval):
        snap = state.snapshot()
        age = snap["last_event_age"]
        stalled = age is not None and age >= stalled_after
        connection = "STALLED" if stalled and snap["connection"] == "CONNECTED" else snap["connection"]
        age_text = "-" if age is None else f"{age:.1f}s"
        print(f"{source_id} | {snap['elapsed']:.1f}s | {connection} | {age_text} | {snap['events']} | {snap['reasoning_chars']} | {snap['content_chars']}", flush=True)
