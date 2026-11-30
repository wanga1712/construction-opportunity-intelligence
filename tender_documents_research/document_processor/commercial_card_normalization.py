"""Parse-time commercial card proposals and replay-safe local model evidence.

Artifacts are deliberately separate from the production CRM writer. A document
proposal never claims to be the complete procurement and never replaces it.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

VERSION = "commercial_card_proposal_v1"


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _hash(value: Any) -> str:
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _save(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(_json(value), encoding="utf-8")
    temporary.replace(path)


class EvidenceJournal:
    """Reserve before dispatch; reuse an exact response, never retry uncertainty."""

    def __init__(self, rows: list[Any]):
        first = rows[0]
        self.source = {
            "procurement_id": first.procurement_id,
            "source_document_id": first.source_document_id,
            "document_name": first.document_name,
            "row_sources": [
                [r.sheet_or_page, r.row_ref, r.source_quote] for r in rows
            ],
        }
        root = Path(os.getenv(
            "COMMERCIAL_CARD_EVIDENCE_DIR", "data/commercial_card_evidence"
        )).resolve()
        self.directory = root / str(first.procurement_id) / _hash(self.source)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.references: dict[str, dict] = {}

    def call(self, request: dict, generate: Callable[[], dict]) -> str:
        identity = _hash([self.source, request])
        path = self.directory / f"qwen_{identity}.json"
        record = {
            "trace_id": identity, "source": self.source, "request": request,
            "status": "UNKNOWN_OUTCOME", "started_at": datetime.now(timezone.utc).isoformat(),
        }
        # Exclusive create also prevents two workers from dispatching this request.
        try:
            with path.open("x", encoding="utf-8") as handle:
                handle.write(_json(record))
        except FileExistsError:
            record = json.loads(path.read_text(encoding="utf-8"))
            if record.get("status") != "RESPONSE_RECEIVED":
                self.references[request["prompt"]] = {
                    "trace_id": identity, "path": str(path),
                    "status": record.get("status", "UNKNOWN_OUTCOME"),
                }
                raise RuntimeError("No automatic replay: " + record.get("status", "UNKNOWN_OUTCOME"))
        else:
            try:
                record["response"] = generate()
                record["status"] = "RESPONSE_RECEIVED"
            except Exception as exc:
                record["error"] = f"{type(exc).__name__}: {exc}"
                if isinstance(exc, TimeoutError) and str(exc) == "document gpu arbiter timeout":
                    record["status"] = "NOT_DISPATCHED_GPU_ARBITER_TIMEOUT"
                record["completed_at"] = datetime.now(timezone.utc).isoformat()
                _save(path, record)
                self.references[request["prompt"]] = {
                    "trace_id": identity, "path": str(path), "status": record["status"],
                }
                raise
            record["completed_at"] = datetime.now(timezone.utc).isoformat()
            _save(path, record)
        payload = record["response"]
        self.references[request["prompt"]] = {
            "trace_id": identity, "path": str(path), "status": record["status"],
            "model": payload.get("model") or "UNKNOWN",
            "done_reason": payload.get("done_reason") or "UNKNOWN",
            "usage": {key: payload.get(key) if payload.get(key) is not None else "UNKNOWN"
                      for key in ("prompt_eval_count", "eval_count", "load_duration",
                                  "prompt_eval_duration", "eval_duration", "total_duration")},
        }
        if payload.get("done") is not True or payload.get("done_reason") == "length":
            raise ValueError("Incomplete model response retained; no automatic replay")
        return str(payload.get("response") or "")

    def save_proposal(self, rows: list[Any]) -> Path:
        document = build_document_proposal(rows, list(self.references.values()))
        path = self.directory / ("proposal_" + _hash(document) + ".json")
        # Immutable revisions keep a later partial parse from erasing prior evidence.
        try:
            with path.open("x", encoding="utf-8") as handle:
                handle.write(_json(document))
        except FileExistsError:
            pass
        return path

    def save_card(self) -> Path:
        """Automatically assemble all available document proposals, without CRM writes.

        Different revisions of one document require explicit reconciliation; choosing
        a newer partial result silently could remove previously confirmed categories.
        """
        procurement_directory = self.directory.parent
        documents = {}
        for path in sorted(procurement_directory.glob("*/proposal_*.json")):
            document = json.loads(path.read_text(encoding="utf-8"))
            identity = (document["source_document_id"], document["document_name"])
            if identity in documents and documents[identity] != document:
                raise ValueError("Document revisions require reconciliation before card assembly")
            documents[identity] = document
        card = assemble_commercial_card(self.source["procurement_id"], list(documents.values()))
        path = procurement_directory / ("card_proposal_" + _hash(card) + ".json")
        try:
            with path.open("x", encoding="utf-8") as handle:
                handle.write(_json(card))
        except FileExistsError:
            pass
        return path


def build_document_proposal(rows: list[Any], traces: list[dict]) -> dict:
    if not rows:
        raise ValueError("Document proposal requires source rows")
    first = rows[0]
    if any((r.procurement_id, r.source_document_id, r.document_name) !=
           (first.procurement_id, first.source_document_id, first.document_name) for r in rows):
        raise ValueError("Mixed document scope")
    items = []
    for row in rows:
        if row.row_kind not in {"GOODS", "SPECIAL_WORK_REVIEW"}:
            continue
        source = {key: getattr(row, key) for key in (
            "procurement_id", "source_document_id", "document_name",
            "sheet_or_page", "row_ref", "source_quote",
        )}
        decision = row.category_decision or {}
        evidenced = bool(row.source_quote and row.row_ref and row.source_document_id is not None)

        def fact(value: Any, raw: Any) -> dict:
            return {"value": value, "raw": raw,
                    "status": "SOURCE_PARSED" if value is not None and evidenced else "UNKNOWN"}

        items.append({
            "evidence_id": _hash(source), "source": source,
            "technical_solution": fact(row.name_normalized or row.name_raw, row.name_raw),
            "technical_attributes": row.technical_attributes,
            "category_code": row.category_code, "subcategory_code": row.subcategory_code,
            "normalization": decision,
            "quantity": fact(row.quantity_value, row.quantity_raw),
            "unit": fact(row.unit_normalized or row.unit_raw, row.unit_raw),
            "estimate_unit_rate": fact(row.unit_price_value, row.unit_price_raw),
            "estimate_total": fact(row.total_value, row.total_raw),
            # A parsed estimate rate alone does not establish a product-only price.
            "product_unit_price": {"value": None, "status": "UNKNOWN"},
            "price_basis": "ESTIMATE_RATE_COMPOSITION_UNVERIFIED",
            "row_kind": row.row_kind, "layout_status": row.layout_status,
        })
    processed = sum(
        str(i["normalization"].get("decision_code", "")).startswith("AI_")
        and bool(i["normalization"].get("qwen_trace_id")) for i in items
    )
    normalized = sum(
        i["normalization"].get("decision_code") == "AI_EXISTING_CATEGORY"
        and bool(i["normalization"].get("qwen_trace_id")) for i in items
    )
    return {
        "version": VERSION, "scope": "DOCUMENT_PROPOSAL_BEFORE_CRM_WRITE",
        "procurement_id": first.procurement_id, "source_document_id": first.source_document_id,
        "document_name": first.document_name, "items": items, "qwen_traces": traces,
        "normalization_status": "QWEN_NORMALIZED" if items and normalized == len(items)
                                else ("PARTIAL" if processed else "NOT_QWEN_NORMALIZED"),
        "coverage": {"source_rows": len(rows), "commercial_rows": len(items),
                     "qwen_rows": processed, "qwen_resolved_rows": normalized},
    }


def assemble_commercial_card(procurement_id: int, documents: list[dict],
                             quote_information: list[dict] | None = None) -> dict:
    """Assemble every category; quote information has no item/supplier relation."""
    categories: dict[str, list] = {}
    unassigned, traces, seen = [], {}, set()
    for document in documents:
        if document["procurement_id"] != procurement_id:
            raise ValueError("Wrong procurement document")
        for trace in document.get("qwen_traces", []):
            traces[trace["trace_id"]] = trace
        for item in document.get("items", []):
            identity = item["evidence_id"]
            if identity in seen:
                raise ValueError("Duplicate source evidence; select one document revision")
            seen.add(identity)
            code = item.get("category_code")
            if code:
                categories.setdefault(code, []).append(item)
            else:
                unassigned.append(item)
    for offer in quote_information or []:
        if offer.get("source", {}).get("procurement_id") != procurement_id:
            raise ValueError("Wrong procurement quote information")
    items = [item for group in categories.values() for item in group] + unassigned
    resolved = sum(
        item.get("normalization", {}).get("decision_code") == "AI_EXISTING_CATEGORY"
        and bool(item.get("normalization", {}).get("qwen_trace_id"))
        for item in items
    )
    return {
        "version": VERSION, "procurement_id": procurement_id,
        "status": "PROPOSAL_BEFORE_CRM_WRITE", "categories": categories,
        "document_coverage_status": "AVAILABLE_PROPOSALS_ONLY_NOT_VERIFIED_COMPLETE",
        "normalization_status": "QWEN_NORMALIZED" if items and resolved == len(items)
                                else "PARTIAL_OR_UNRESOLVED",
        "documents": [{key: document[key] for key in (
            "source_document_id", "document_name", "normalization_status", "coverage"
        )} for document in documents],
        "unassigned_items": unassigned, "quote_information": quote_information or [],
        "qwen_traces": list(traces.values()),
        "coverage": {"documents": len(documents), "commercial_rows": len(seen),
                     "qwen_resolved_rows": resolved},
    }
