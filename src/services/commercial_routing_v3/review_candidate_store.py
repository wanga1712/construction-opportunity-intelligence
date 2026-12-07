"""Persistent compact REVIEW-candidate store for the commercial pre-persistence gate.

WIP-34.S1-F defect-3: a REVIEW gate decision must survive as a compact, durable
record so a later projection run can re-check it independently of the S7
``source_updated_at`` watermark (an unchanged S7 row would otherwise never be
re-evaluated after document links / OKPD priors arrive).  No full
``crm_procurements`` card is created for a REVIEW decision; promotion only
happens through the normal admission + retention path when a later gate returns
ACCEPTED.

Scheduling is deliberately bounded and starvation-free: a candidate is only
picked when ``next_check_at <= now`` (or not yet set), at most the configured
batch is claimed, ``attempt_count`` grows with each check, and a simple backoff
pushes ``next_check_at`` forward so a repeatedly-REVIEW row does not monopolize
the batch while still being re-tried regularly.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from src.services.commercial_routing_v3.commercial_preadmission_gate import (
    ACCEPTED,
    GATE_VERSION,
    REJECTED,
    REVIEW,
    WAITING,
)

_TABLE = "crm_v3_review_candidates"

# Bounded, starvation-avoiding scheduling policy.
REVIEW_BACKOFF_FIRST = timedelta(minutes=15)
REVIEW_BACKOFF_STEP = timedelta(minutes=15)
REVIEW_MAX_BACKOFF = timedelta(hours=6)
DEFAULT_BATCH_LIMIT = 50

_ENSURE_SQL = """
CREATE TABLE IF NOT EXISTS crm_v3_review_candidates (
    id BIGSERIAL PRIMARY KEY,
    source_table TEXT NOT NULL,
    source_id BIGINT NOT NULL,
    contract_number TEXT,
    source_updated_at TIMESTAMPTZ,
    gate_status TEXT NOT NULL DEFAULT 'REVIEW',
    gate_reason TEXT NOT NULL,
    recheck_eligible BOOLEAN NOT NULL DEFAULT TRUE,
    evidence_meta JSONB NOT NULL DEFAULT '{}'::jsonb,
    admission_state TEXT,
    admission_reason TEXT,
    scope_type TEXT,
    lifecycle_mode TEXT,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    next_check_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_check_at TIMESTAMPTZ,
    last_check_result TEXT,
    gate_version TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT crm_v3_review_candidates_status_ck
      CHECK (gate_status IN ('REVIEW','WAITING','REJECTED','PROMOTED')),
    CONSTRAINT crm_v3_review_candidates_attempts_ck
      CHECK (attempt_count >= 0),
    UNIQUE (source_table, source_id)
);
CREATE INDEX IF NOT EXISTS ix_crm_v3_review_candidates_claim
ON crm_v3_review_candidates (gate_status, next_check_at, attempt_count, id)
WHERE gate_status IN ('REVIEW','WAITING');
"""


class ReviewCandidateStoreError(RuntimeError):
    """Raised when the REVIEW-candidate store is not usable."""


def ensure_review_candidate_table(crm_db: Any) -> None:
    """Idempotently create the compact REVIEW-candidate table on the CRM DB."""
    try:
        crm_db.execute_update(_ENSURE_SQL)
    except Exception as exc:  # noqa: BLE001
        raise ReviewCandidateStoreError(
            "Review candidate table unavailable: %s" % (exc,)
        ) from exc


def _as_json(meta: Optional[Dict[str, Any]]) -> str:
    return json.dumps(meta or {}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def persist_review_candidate(
    crm_db: Any,
    *,
    source_table: str,
    source_id: int,
    contract_number: Optional[str],
    source_updated_at: Any,
    gate_status: str,
    gate_reason: str,
    recheck_eligible: bool,
    evidence_meta: Optional[Dict[str, Any]],
    admission_state: Optional[str] = None,
    admission_reason: Optional[str] = None,
    scope_type: Optional[str] = None,
    lifecycle_mode: Optional[str] = None,
    first_check_in_seconds: Optional[int] = None,
) -> int:
    """Upsert one compact REVIEW/WAITING candidate. Returns candidate id."""
    status = gate_status if gate_status in {"REVIEW", "WAITING"} else REVIEW
    crm_db.execute_update(
        """
        INSERT INTO crm_v3_review_candidates
            (source_table, source_id, contract_number, source_updated_at,
             gate_status, gate_reason, recheck_eligible, evidence_meta,
             admission_state, admission_reason, scope_type, lifecycle_mode,
             next_check_at, gate_version, updated_at)
        VALUES (%(source_table)s, %(source_id)s, %(contract_number)s,
                %(source_updated_at)s, %(gate_status)s, %(gate_reason)s,
                %(recheck_eligible)s, %(evidence_meta)s::jsonb,
                %(admission_state)s, %(admission_reason)s, %(scope_type)s,
                %(lifecycle_mode)s, NOW() + (%(first_delay)s * interval '1 second'), %(gate_version)s, NOW())
        ON CONFLICT (source_table, source_id)
        DO UPDATE SET
            gate_status = EXCLUDED.gate_status,
            gate_reason = EXCLUDED.gate_reason,
            recheck_eligible = EXCLUDED.recheck_eligible,
            evidence_meta = EXCLUDED.evidence_meta,
            admission_state = EXCLUDED.admission_state,
            admission_reason = EXCLUDED.admission_reason,
            scope_type = EXCLUDED.scope_type,
            lifecycle_mode = EXCLUDED.lifecycle_mode,
            contract_number = EXCLUDED.contract_number,
            source_updated_at = EXCLUDED.source_updated_at,
            next_check_at = LEAST(next_check_at, NOW()),
            updated_at = NOW()
        """,
        {
            "source_table": source_table,
            "source_id": int(source_id),
            "contract_number": contract_number,
            "source_updated_at": source_updated_at,
            "gate_status": status,
            "gate_reason": gate_reason,
            "recheck_eligible": bool(recheck_eligible),
            "evidence_meta": _as_json(evidence_meta),
            "admission_state": admission_state,
            "admission_reason": admission_reason,
            "scope_type": scope_type,
            "lifecycle_mode": lifecycle_mode,
            "gate_version": GATE_VERSION,
            "first_delay": (
                first_check_in_seconds
                if first_check_in_seconds is not None
                else int(REVIEW_BACKOFF_FIRST.total_seconds())
            ),
        },
    )
    rows = crm_db.execute_query(
        """
        SELECT id FROM crm_v3_review_candidates
        WHERE source_table = %(st)s AND source_id = %(sid)s
        ORDER BY id DESC LIMIT 1
        """,
        {"st": source_table, "sid": int(source_id)},
    )
    if not rows:
        raise ReviewCandidateStoreError("review candidate not found after upsert")
    row = rows[0]
    return int(row["id"] if isinstance(row, dict) else row[0])


def claim_review_batch(
    crm_db: Any,
    *,
    now: Optional[datetime] = None,
    limit: int = DEFAULT_BATCH_LIMIT,
) -> List[Dict[str, Any]]:
    """Claim a bounded, starvation-avoiding batch of re-checkable candidates.

    The selection is independent of the S7 source watermark: only persisted
    REVIEW/WAITING candidates whose backoff has elapsed are returned.
    """
    limit = max(1, min(int(limit), 500))
    now = now or datetime.now(timezone.utc)
    rows = crm_db.execute_query(
        """
        SELECT id, source_table, source_id, contract_number, source_updated_at,
               gate_status, gate_reason, recheck_eligible, evidence_meta,
               admission_state, admission_reason, scope_type, lifecycle_mode,
               attempt_count, next_check_at, gate_version
        FROM crm_v3_review_candidates
        WHERE gate_status IN ('REVIEW','WAITING')
          AND (next_check_at IS NULL OR next_check_at <= %(now)s)
        ORDER BY next_check_at ASC NULLS FIRST, attempt_count ASC, id ASC
        LIMIT %(limit)s
        """,
        {"now": now, "limit": limit},
    ) or []
    out: List[Dict[str, Any]] = []
    for r in rows:
        if isinstance(r, dict):
            out.append(dict(r))
        else:
            keys = (
                "id", "source_table", "source_id", "contract_number",
                "source_updated_at", "gate_status", "gate_reason",
                "recheck_eligible", "evidence_meta", "admission_state",
                "admission_reason", "scope_type", "lifecycle_mode",
                "attempt_count", "next_check_at", "gate_version",
            )
            out.append(dict(zip(keys, r)))
    return out


def _backoff_for(attempt_count: int) -> timedelta:
    step = REVIEW_BACKOFF_FIRST + REVIEW_BACKOFF_STEP * max(0, attempt_count)
    if step > REVIEW_MAX_BACKOFF:
        return REVIEW_MAX_BACKOFF
    return step


def record_review_check(
    crm_db: Any,
    candidate_id: int,
    *,
    result: str,
    attempt_count: int,
    now: Optional[datetime] = None,
) -> None:
    """Advance scheduling after one re-check of a REVIEW candidate.

    ``result`` is ACCEPTED / REVIEW / WAITING / REJECTED. On ACCEPTED the row
    is promoted (status=PROMOTED) so the candidate is no longer re-checked and,
    crucially, cannot double-insert a CRM card.  Repeated REVIEW/WAITING keeps
    the candidate in the pool with a growing backoff (no starvation).
    """
    now = now or datetime.now(timezone.utc)
    next_at = now + _backoff_for(attempt_count)
    if result == ACCEPTED:
        new_status = "PROMOTED"
    elif result == REJECTED:
        new_status = "REJECTED"
    else:
        new_status = result if result in {"REVIEW", "WAITING"} else "REVIEW"
    crm_db.execute_update(
        """
        UPDATE crm_v3_review_candidates SET
            gate_status = %(status)s,
            attempt_count = %(attempts)s,
            last_check_at = %(now)s,
            last_check_result = %(result)s,
            next_check_at = %(next_at)s,
            updated_at = %(now)s
        WHERE id = %(id)s
        """,
        {
            "id": int(candidate_id),
            "status": new_status,
            "attempts": int(attempt_count) + 1,
            "result": str(result),
            "now": now,
            "next_at": next_at,
        },
    )


def promote_review_candidate(crm_db: Any, candidate_id: int, procurement_id: int, now: Optional[datetime] = None) -> None:
    """Detailed promotion record: keeps last_check_result=ACCEPTED and id-side note."""
    now = now or datetime.now(timezone.utc)
    crm_db.execute_update(
        """
        UPDATE crm_v3_review_candidates SET
            gate_status = 'PROMOTED',
            last_check_result = %(result)s,
            last_check_at = %(now)s,
            updated_at = %(now)s
        WHERE id = %(id)s
        """,
        {"id": int(candidate_id), "result": "ACCEPTED", "now": now},
    )


def count_active_review_candidates(crm_db: Any) -> int:
    rows = crm_db.execute_query(
        "SELECT count(*) AS n FROM crm_v3_review_candidates WHERE gate_status IN ('REVIEW','WAITING')"
    ) or []
    if not rows:
        return 0
    row = rows[0]
    return int(row["n"] if isinstance(row, dict) else row[0])

def drop_review_candidate(crm_db: Any, candidate_id: int) -> None:
    """Remove a persisted REVIEW candidate (e.g. the S7 row no longer exists)."""
    crm_db.execute_update(
        "DELETE FROM crm_v3_review_candidates WHERE id = %(id)s",
        {"id": int(candidate_id)},
    )
