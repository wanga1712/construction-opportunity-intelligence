"""Procurement-level projection, separate from category medals and raw semantics."""
from __future__ import annotations

import copy
import hashlib
import json

from .gonka_client import MODEL
from .qualification_v2 import SYSTEM_PROMPT_V2

SCOPE = "primary_qualification.v2"
PROMPT_SHA = hashlib.sha256(SYSTEM_PROMPT_V2.encode()).hexdigest()


def canonical_fingerprint(row):
    """Only source facts: sync timestamps and the assessment clock are not changes."""
    # Procurement id and commercial facts survive a physical source-partition
    # move. Keep source_table/source_id in provenance, never in the identity
    # fingerprint, so an unchanged procurement cannot trigger another paid call.
    fields = (
        "id", "contract_number", "auction_name", "initial_price", "customer",
        "customer_inn", "okpd_code", "okpd_name", "okpd_codes", "okpd_names",
        "okpd_hierarchy", "start_date", "end_date", "delivery_start_date",
        "delivery_end_date", "crm_stage", "source_status", "deadline_trust",
        "commercial_window_state", "official_description",
    )
    facts = {key: row.get(key) for key in fields}
    facts.update(model=MODEL, prompt=PROMPT_SHA, contract=SCOPE)
    return hashlib.sha256(json.dumps(facts, sort_keys=True, default=str).encode()).hexdigest()


def project_result(result, procurement_id):
    """Never infer a numeric score from a categorical medal."""
    raw = copy.deepcopy(result)
    q = raw.get("qualification") or {}
    gate = raw.get("quality_gate") or {}
    valid = raw.get("status") == "VALIDATED" and bool(q)
    gate_status = gate.get("quality_status", "NOT_RUN")
    return {
        "scope": SCOPE,
        "procurement_id": procurement_id,
        "source_table": raw.get("source_table"),
        "source_id": str(raw.get("source_id")),
        "assessment_date": raw.get("assessed_at"),
        "model": MODEL, "prompt_sha256": PROMPT_SHA,
        "parameters": {"reasoning_effort": "none", "stream": True, "temperature": 0.1},
        "technical_status": raw.get("status"),
        "accepted": valid and gate_status in {"PASS", "REVIEW"},
        "requires_review": gate_status == "REVIEW",
        "normalized_title": q.get("normalized_title"),
        "rationale": copy.deepcopy(q.get("rationale")),
        "missing_data": copy.deepcopy(q.get("missing_data")),
        "insufficient_data": q.get("insufficient_data"),
        "cluster": copy.deepcopy(q.get("object_classification")),
        "procurement_character": q.get("procurement_character"),
        "work_type": q.get("work_type"),
        "original_medal": q.get("preliminary_medal"),
        "final_preliminary_medal": q.get("preliminary_medal"),
        "commercial_priority": None,
        "adjustments": [],
        "priority_status": "NOT_APPLICABLE_PRIMARY_QUALIFICATION",
        "priority_reason": "Primary qualification preserves the model medal; numeric priority and direct-supply advantage belong to separate commercial ranking.",
        "quality_gate": gate,
        "raw_result": raw,
    }
