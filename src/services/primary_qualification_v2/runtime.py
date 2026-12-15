"""Callable primary v2 runtime adapter with append-only local persistence."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .adapter import PrimaryQualificationResult, parse_validate_and_gate
from .gonka_client import MODEL, call_deepseek
from .qualification_v2 import SYSTEM_PROMPT_V2


def build_primary_input_from_wip713(
    row: Mapping[str, Any], cohort_row: Mapping[str, Any]
) -> dict[str, Any]:
    """Use WIP-7.13 field mapping and exact-OKPD aggregates for today's run."""
    today = dt.datetime.now(dt.timezone.utc).date()

    def as_date(value: Any) -> dt.date | None:
        if value is None or value == "":
            return None
        return value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value)[:10])

    price = float(row["initial_price"]) if row.get("initial_price") is not None else None
    start, end = as_date(row.get("start_date")), as_date(row.get("end_date"))
    table = str(row["cohort_source_table"])
    contour = {"reestr_contract_44_fz": "PUBLIC_44FZ", "reestr_contract_223_fz": "CORPORATE_223FZ"}.get(table, "UNKNOWN")
    v3_input = cohort_row.get("v3_model_input") or {}

    def stats(name: str) -> dict[str, Any]:
        block = row[name]
        count = int(block.get("sample_size") or 0)
        median = float(block["median_price"]) if block.get("median_price") is not None else None
        percentile = float(block["price_percentile"]) if block.get("price_percentile") is not None else None
        return {
            "sample_size": count,
            "median_price": median,
            "price_ratio": price / median if price is not None and median else None,
            "price_percentile": percentile,
            "comparison_basis": ["exact_okpd_code"],
            "sample_sufficiency": "SUFFICIENT" if count >= 10 else "INSUFFICIENT",
            "as_of_date": today.isoformat(),
        }

    def factual_list(key: str, fallback: list[Any]) -> list[Any]:
        """Keep explicitly supplied canonical arrays; never infer extra codes."""
        value = row.get(key)
        return [item for item in value if item not in (None, "")] if isinstance(value, (list, tuple)) else fallback

    okpd = row.get("okpd_code")
    comparisons = {"historical": stats("historical"), "current": stats("current")}
    if okpd:
        comparisons["okpd_code_linkage"] = {
            "status": "VERIFIED",
            "method": "CRM PostgreSQL exact equality on okpd_code; historical end_date < assessed_at; current start_date <= assessed_at <= end_date; positive initial_price; target excluded.",
        }
    else:
        comparisons["okpd_code_linkage"] = {
            "status": "UNVERIFIED",
            "reason": "Canonical CRM row has no okpd_code; no price comparison is used as exact-code evidence.",
        }
    return {
        "contract_version": "primary_qualification.v2",
        "procurement": {
            "assessed_at": today.isoformat(),
            "source_id": int(row["cohort_source_id"]),
            "source_table": table,
            "procurement_number": row.get("contract_number"),
            "title": row.get("title"),
            "official_description": row.get("official_description") or v3_input.get("official_description"),
            "publication_at": row.get("publication_at"),
            "okpd_code": okpd,
            "okpd_name": row.get("okpd_name"),
            "okpd_codes": factual_list("okpd_codes", [okpd] if okpd else []),
            "okpd_names": factual_list("okpd_names", [row["okpd_name"]] if okpd and row.get("okpd_name") else []),
            "okpd_hierarchy": factual_list("okpd_hierarchy", v3_input.get("okpd_hierarchy", []) if okpd else []),
            "source_contour": contour,
            "customer_name": row.get("customer"),
            "customer_inn": row.get("customer_inn"),
            "initial_price": price,
            "normalized_lifecycle": row.get("crm_stage"),
            "procurement_start_at": start.isoformat() if start else None,
            "procurement_end_at": end.isoformat() if end else None,
            "procurement_age_days": (today - start).days if start else None,
            "remaining_days": (end - today).days if end else None,
            "stage_end_date": end.isoformat() if end else None,
            "stage_end_status": "OPEN" if end and end >= today else ("CLOSED" if end else "UNKNOWN"),
            "delivery_start_at": row.get("delivery_start_date"),
            "delivery_end_at": row.get("delivery_end_date"),
            "commercial_window_state": row.get("commercial_window_state"),
            "source_status": row.get("source_status"),
            "deadline_trust": row.get("deadline_trust"),
        },
        "comparative_price": comparisons,
    }


def qualify_primary_v2(
    source: Mapping[str, Any],
    *,
    endpoint: str | None = None,
    api_key: str | None = None,
    result_directory: str | Path | None = None,
) -> dict[str, Any]:
    """Qualify one canonical source record and preserve every attempt.

    `source` must be a freshly assembled WIP-7.13 v2 input whose price blocks
    were calculated for the current UTC assessment date. The function makes
    no database or CRM writes and never retries or invokes a fallback model.
    """
    procurement = source.get("procurement")
    if not isinstance(procurement, Mapping):
        raise ValueError("source.procurement is required")
    source_id = str(procurement.get("source_id", "")).strip()
    source_table = str(procurement.get("source_table", "")).strip()
    if not source_id or not source_table:
        raise ValueError("source_id and source_table are required for idempotent persistence")
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    if procurement.get("assessed_at") != today:
        raise ValueError(f"assessed_at must match current UTC date {today}")
    comparisons = source.get("comparative_price")
    if not isinstance(comparisons, Mapping) or not {"historical", "current"} <= set(comparisons):
        raise ValueError("historical and current WIP-7.13 comparisons are required")
    if any((comparisons[k] or {}).get("as_of_date") != today for k in ("historical", "current")):
        raise ValueError(f"both comparison windows must be refreshed as of {today}")

    endpoint = endpoint or os.environ.get("GONKA_OPENAI_COMPATIBLE_ENDPOINT")
    api_key = api_key or os.environ.get("GONKA_API_KEY")
    result_directory = result_directory or os.environ.get("PRIMARY_QUALIFICATION_RESULT_DIR")
    if not endpoint or not api_key:
        raise RuntimeError("DeepSeek endpoint or API credential is not configured")
    if not result_directory:
        raise RuntimeError("PRIMARY_QUALIFICATION_RESULT_DIR must point to durable result storage")

    payload_source = dict(source)
    user_content = json.dumps(payload_source, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    identity = f"{source_table}:{source_id}"
    input_sha = hashlib.sha256(user_content.encode("utf-8")).hexdigest()
    prompt_sha = hashlib.sha256(SYSTEM_PROMPT_V2.encode("utf-8")).hexdigest()
    fingerprint = hashlib.sha256(f"{input_sha}:{MODEL}:{prompt_sha}".encode()).hexdigest()
    root = Path(result_directory)
    root.mkdir(parents=True, exist_ok=True)
    os.chmod(root, 0o700)
    identity_slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{source_table}__{source_id}")
    record_dir = root / identity_slug
    record_dir.mkdir(mode=0o700, exist_ok=True)
    os.chmod(record_dir, 0o700)
    result_path = record_dir / f"{fingerprint}.json"
    if result_path.exists():
        return json.loads(result_path.read_text(encoding="utf-8"))

    raw_path = record_dir / f"{fingerprint}.sse"
    request_result = call_deepseek(
        endpoint,
        api_key,
        SYSTEM_PROMPT_V2,
        user_content,
        raw_path,
    )
    normalized = None
    gate = None
    normalization = "NONE"
    validation_error = None
    status = "TRANSPORT_ERROR"
    if request_result.get("http_status") is not None and request_result.get("http_status") != 200:
        status = "PROVIDER_ERROR"
    if request_result.get("http_status") == 200 and request_result.get("done") and request_result.get("content", "").strip():
        try:
            parsed = parse_validate_and_gate(payload_source, request_result["content"])
            normalized = parsed.qualification
            normalization = parsed.normalization
            gate = parsed.quality_gate
            status = "VALIDATED"
        except Exception as error:
            validation_error = f"{type(error).__name__}: {error}"
            status = "INVALID_JSON"
    elif request_result.get("http_status") == 200:
        status = "INCOMPLETE_STREAM"
    result = {
        "source_id": source_id,
        "source_table": source_table,
        "identity": identity,
        "assessed_at": today,
        "contract_version": "primary_qualification.v2",
        "model": MODEL,
        "system_prompt_sha256": prompt_sha,
        "input_sha256": input_sha,
        "fingerprint": fingerprint,
        "status": status,
        "normalization": normalization,
        "validation_error": validation_error,
        "qualification": normalized,
        "quality_gate": gate,
        "usage": request_result.get("usage"),
        "request": {k: v for k, v in request_result.items() if k != "content"},
        "raw_stream_file": str(raw_path),
    }
    _atomic_json(result_path, result)
    return result


def qualify_canonical_procurement(
    row: Mapping[str, Any],
    cohort_row: Mapping[str, Any],
    *,
    endpoint: str | None = None,
    api_key: str | None = None,
    result_directory: str | Path | None = None,
) -> dict[str, Any]:
    """Build today's tested WIP-7.13 input and qualify one canonical record."""
    source = build_primary_input_from_wip713(row, cohort_row)
    return qualify_primary_v2(
        source,
        endpoint=endpoint,
        api_key=api_key,
        result_directory=result_directory,
    )


def _atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
