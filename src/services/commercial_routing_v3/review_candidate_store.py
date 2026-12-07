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
import uuid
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

class ReviewCandidateStoreError(RuntimeError):
    """Raised when the REVIEW-candidate store is not usable."""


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
            claimed_by = NULL,
            claimed_at = NULL,
            claimed_until = NULL,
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
    lease_seconds: int = 600,
    worker_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Claim a bounded, starvation-avoiding batch of re-checkable candidates.

    The selection is independent of the S7 source watermark: only persisted
    REVIEW/WAITING candidates whose backoff has elapsed are returned.  The
    claim is atomic: a single ``UPDATE ... WHERE id IN (...) RETURNING`` takes
    row locks and stamps ``claimed_by/claimed_at/claimed_until`` so concurrent
    workers cannot double-claim the same candidate.  A lease that is not
    released (e.g. a crashed worker) naturally expires after ``lease_seconds``
    and becomes claimable again.
    """
    limit = max(1, min(int(limit), 500))
    now = now or datetime.now(timezone.utc)
    worker = str(worker_id) if worker_id else f"worker-{uuid.uuid4().hex}"
    rows = crm_db.execute_query(
        """
        UPDATE crm_v3_review_candidates SET
            claimed_by = %(worker)s,
            claimed_at = %(now)s,
            claimed_until = %(now)s + (%(lease_seconds)s * interval '1 second')
        WHERE id IN (
            SELECT id FROM crm_v3_review_candidates
            WHERE gate_status IN ('REVIEW','WAITING')
              AND (next_check_at IS NULL OR next_check_at <= %(now)s)
              AND (claimed_until IS NULL OR claimed_until <= %(now)s)
            ORDER BY next_check_at ASC NULLS FIRST, attempt_count ASC, id ASC
            LIMIT %(limit)s
            FOR UPDATE SKIP LOCKED
        )
        RETURNING id, source_table, source_id, contract_number, source_updated_at,
                  gate_status, gate_reason, recheck_eligible, evidence_meta,
                  admission_state, admission_reason, scope_type, lifecycle_mode,
                  attempt_count, next_check_at, gate_version, claimed_by,
                  claimed_at, claimed_until
        """,
        {
            "worker": worker,
            "now": now,
            "lease_seconds": int(lease_seconds),
            "limit": limit,
        },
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
                "claimed_by", "claimed_at", "claimed_until",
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
    worker_id: str,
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
            claimed_by = NULL,
            claimed_at = NULL,
            claimed_until = NULL,
            updated_at = %(now)s
        WHERE id = %(id)s AND claimed_by = %(worker_id)s
        """,
        {
            "id": int(candidate_id),
            "status": new_status,
            "attempts": int(attempt_count) + 1,
            "result": str(result),
            "now": now,
            "next_at": next_at,
            "worker_id": worker_id,
        },
    )


def promote_review_candidate(crm_db: Any, candidate_id: int, procurement_id: int, worker_id: str, now: Optional[datetime] = None) -> None:
    """Detailed promotion record: keeps last_check_result=ACCEPTED and id-side note."""
    now = now or datetime.now(timezone.utc)
    crm_db.execute_update(
        """
        UPDATE crm_v3_review_candidates SET
            gate_status = 'PROMOTED',
            last_check_result = %(result)s,
            last_check_at = %(now)s,
            claimed_by = NULL,
            claimed_at = NULL,
            claimed_until = NULL,
            updated_at = %(now)s
        WHERE id = %(id)s AND claimed_by = %(worker_id)s
        """,
        {"id": int(candidate_id), "result": "ACCEPTED", "now": now, "worker_id": worker_id},
    )

def count_active_review_candidates(crm_db: Any) -> int:
    rows = crm_db.execute_query(
        "SELECT count(*) AS n FROM crm_v3_review_candidates WHERE gate_status IN ('REVIEW','WAITING')"
    ) or []
    if not rows:
        return 0
    row = rows[0]
    return int(row["n"] if isinstance(row, dict) else row[0])

def drop_review_candidate(crm_db: Any, candidate_id: int, worker_id: str) -> None:
    """Remove a persisted REVIEW candidate (e.g. the S7 row no longer exists)."""
    crm_db.execute_update(
        "DELETE FROM crm_v3_review_candidates WHERE id = %(id)s AND claimed_by = %(worker_id)s",
        {"id": int(candidate_id), "worker_id": worker_id},
    )


def release_review_candidate(crm_db: Any, candidate_id: int, worker_id: str) -> None:
    """Release the claim lease without changing scheduling (used after a failed
    re-check so the candidate is retried once backoff allows it)."""
    crm_db.execute_update(
        "UPDATE crm_v3_review_candidates SET "
        "claimed_by = NULL, claimed_at = NULL, claimed_until = NULL "
        "WHERE id = %(id)s AND claimed_by = %(worker_id)s",
        {"id": int(candidate_id), "worker_id": worker_id},
    )


def clear_stale_review_leases(crm_db: Any, now: Optional[datetime] = None) -> int:
    """Clear expired leases left by crashed workers (defensive; the claim query
    already ignores expired leases).  Returns the number of expired leases."""
    now = now or datetime.now(timezone.utc)
    rows = crm_db.execute_query(
        "SELECT count(*) AS n FROM crm_v3_review_candidates "
        "WHERE claimed_until IS NOT NULL AND claimed_until <= %(now)s",
        {"now": now},
    ) or []
    if rows:
        n = rows[0]
        count = int(n["n"] if isinstance(n, dict) else n[0])
        if count:
            crm_db.execute_update(
                "UPDATE crm_v3_review_candidates SET "
                "claimed_by = NULL, claimed_at = NULL, claimed_until = NULL "
                "WHERE claimed_until IS NOT NULL AND claimed_until <= %(now)s",
                {"now": now},
            )
        return count
    return 0
