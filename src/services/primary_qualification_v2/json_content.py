"""Strict parser for plain JSON and one complete outer Markdown JSON fence."""
from __future__ import annotations
import json
import re
from typing import Any

_FENCE = re.compile(r"\A[ \t\r\n]*```(json)?[ \t]*\r?\n(.*?)\r?\n```[ \t\r\n]*\Z", re.S)

class DuplicateKeyError(ValueError):
    pass

def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise DuplicateKeyError(f"duplicate JSON key: {key}")
        out[key] = value
    return out

def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant: {value}")

def _loads(text: str) -> Any:
    return json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_constant)

def parse_json_content(content: str) -> tuple[dict[str, Any], str]:
    """Return object and operation; reject ambiguity and never repair content."""
    try:
        value = _loads(content)
        operation = "NONE"
    except (json.JSONDecodeError, DuplicateKeyError, ValueError) as direct_error:
        match = _FENCE.fullmatch(content)
        if not match:
            fences = content.count("```")
            reason = "UNTERMINATED_MARKDOWN_FENCE" if fences == 1 else ("MULTIPLE_OR_AMBIGUOUS_MARKDOWN_FENCES" if fences > 2 else ("TEXT_OUTSIDE_OR_INVALID_MARKDOWN_FENCE" if fences == 2 else "NOT_JSON_AND_NO_SINGLE_MARKDOWN_JSON_BLOCK"))
            raise ValueError(f"{reason}; direct parse: {type(direct_error).__name__}: {direct_error}") from direct_error
        lang, inner = match.groups()
        if lang not in (None, "json"):
            raise ValueError(f"UNSUPPORTED_MARKDOWN_FENCE_LANGUAGE: {lang}")
        try:
            value = _loads(inner)
        except (json.JSONDecodeError, DuplicateKeyError, ValueError) as exc:
            raise ValueError(f"invalid JSON in Markdown fence: {type(exc).__name__}: {exc}") from exc
        operation = "STRIPPED_SINGLE_MARKDOWN_JSON_FENCE"
    if not isinstance(value, dict):
        raise ValueError("JSON root must be an object")
    return value, operation
