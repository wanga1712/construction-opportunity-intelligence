"""Pre-persistence commercial gate for the V3 projection writer.

WIP-34.S1: move the commercial selection before the CRM write so that only
confirmed commercial procurements receive a full card, while every lifecycle
decision is preserved for review and replay.

This module is a pure, deterministic resolver. It never writes to any database;
the caller (projection_writer) records the gate decision in the sync result log.
    It composes the existing commercial evidence functions:

- ``classify_pre_research_scope`` (title + OKPD only, no DB);
- ``decide_admission`` (source lifecycle + scope);
- ``resolve_commercial_lifecycle_mode`` (post-award direct/object/works).

    WIP-34.S1 real-cohort fix: the production commercial selector does NOT
    materialise every ELIGIBLE+scope row into a working card. The decisive
    evidence is (a) an active OKPD prior match and (b) canonical S7 document
    links resolved pre-INSERT (contract_number / source_id are available
    before the CRM write). The gate therefore accepts two injected read-only
    evidence callbacks (``prior_evidence_fn``, ``document_evidence_fn``) so
    the resolver stays pure and deterministic; the caller (projection_writer)
    supplies the real S7/OKPD reads. Rows that are ELIGIBLE+scope but lack
    either evidence signal fail closed to REVIEW so they are never silently
    dropped and can be re-checked once documents/priors arrive.

Gate contract (fail-closed):

* ACCEPTED -> full CRM card (ready for commercial processing).
* REVIEW   -> compact review record with the S7 identity and a re-checkable
              opportunity to re-evaluate on change.
* REJECTED -> no commercial card; decision + cause preserved.
* WAITING  -> lifecycle not yet resolvable; preserved for re-check.

UNKNOWN / missing evidence is never ACCEPTED.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Callable, Dict, Optional, Sequence

from src.services.commercial_routing_v3.source_lifecycle import (
    normalize_source_lifecycle_event,
)

from src.services.commercial_routing_v3.business_research_admission import (
    ELIGIBLE,
    EXCLUDED,
    HOLD,
    decide_admission,
)
from src.services.commercial_routing_v3.commercial_lifecycle_mode import (
    DIRECT_SUPPLY,
    OBJECT_MODE,
    REVIEW_REQUIRED,
    resolve_commercial_lifecycle_mode,
)
from src.services.pre_research_scope_gate import (
    SCOPE_DESIGN,
    SCOPE_DIRECT_GOODS,
    SCOPE_WORKS_EMBEDDED,
    classify_pre_research_scope,
)

GATE_VERSION = "COMMERCIAL_PREADMISSION_GATE_V1"

ACCEPTED = "ACCEPTED"
REVIEW = "REVIEW"
REJECTED = "REJECTED"
WAITING = "WAITING"

# Scope types that map to a full commercial card.
_FULL_CARD_SCOPES = frozenset(
    {SCOPE_DIRECT_GOODS, SCOPE_WORKS_EMBEDDED, SCOPE_DESIGN}
)


@dataclass
class GateDecision:
    """A pre-persistence decision for one source lifecycle row."""

    status: str
    state_source: str
    admission_state: str
    admission_reason: str
    scope_type: str
    scope_method: str
    lifecycle: str
    lifecycle_mode: str
    lifecycle_mode_reason: str
    reason: str
    recheck_eligible: bool = False
    meta: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "gate_status": self.status,
            "state_source": self.state_source,
            "admission_state": self.admission_state,
            "admission_reason": self.admission_reason,
            "procurement_scope_type": self.scope_type,
            "scope_method": self.scope_method,
            "source_lifecycle": self.lifecycle,
            "lifecycle_mode": self.lifecycle_mode,
            "lifecycle_mode_reason": self.lifecycle_mode_reason,
            "gate_reason": self.reason,
            "recheck_eligible": self.recheck_eligible,
            "gate_version": GATE_VERSION,
        }


def _derive_lifecycle(row: Dict[str, Any], as_of: Optional[date] = None) -> str:
    """Derive the canonical lifecycle for a source row before persistence.

    This is the same normaliser the materialisation path uses
    (``normalize_source_lifecycle_event``), so the gate reproduces the
    persisted ``source_lifecycle`` value exactly: table pattern first
    (awarded / commission / completed), then a temporal deadline rule
    (open row with a missed or missing ``end_date`` is WAITING).
    An explicit ``source_lifecycle``/``crm_stage``/``award_status`` present on
    the source row is preferred only when the normaliser cannot decide.
    """
    source_table = str(row.get("source_table") or "")
    crm_stage = str(row.get("crm_stage") or "")
    award_status = str(row.get("award_status") or "")
    raw_lifecycle = str(
        row.get("source_lifecycle") or row.get("source_status") or ""
    ).strip()
    event = normalize_source_lifecycle_event(
        source_table=source_table,
        crm_stage=crm_stage,
        award_status=award_status,
        end_date=row.get("end_date"),
        as_of=as_of,
    )
    if event.value not in {"", "UNKNOWN"}:
        return event.value
    # Only engaged when the normaliser cannot resolve from table/stage/date:
    # raw source lifecycle (e.g. "AWARD"), never a synthetic guess.
    upper = str(raw_lifecycle or "").strip().upper()
    if upper in {"AWARD", "AWARDED"}:
        return "AWARDED"
    if upper in {"WAITING", "WAITING_AWARD", "COMMISSION"}:
        return "WAITING_SOURCE_OUTCOME"
    if upper in {"COMPLETED", "TERMINAL"}:
        return "TERMINAL"
    return upper or "UNKNOWN"


def resolve_gate_decision(
    row: Optional[Dict[str, Any]],
    *,
    lifecycle: Optional[str] = None,
    scope_type_override: Optional[str] = None,
    as_of: Optional[date] = None,
    prior_evidence_fn: Optional[
        Callable[[Dict[str, Any]], Any]
    ] = None,
    document_evidence_fn: Optional[
        Callable[[Dict[str, Any]], Any]
    ] = None,
) -> GateDecision:
    """Compute the pre-persistence gate decision for one row (pure).

    ``prior_evidence_fn`` is called only for ELIGIBLE + full-card-scope rows
    and must return a truthy value when an active OKPD prior matches. It may
    return e.g. the list of matching priors; the gate only checks truthiness.

    ``document_evidence_fn`` is called only for the same candidate set and
    must return a mapping with a positive ``unique_source_document_id_count``
    (or a dict with ``links``/``link_count``) to indicate canonical S7
    document links resolved before INSERT.
    """
    row = dict(row or {})
    title = row.get("auction_name") or row.get("title") or ""
    okpd_code = row.get("okpd_code")
    source_table = row.get("source_table")
    source_id = row.get("source_id")
    contract_number = row.get("contract_number")

    lifecycle = _derive_lifecycle(row, as_of=as_of) if lifecycle is None else str(lifecycle).strip().upper()
    scope_res = classify_pre_research_scope(title, okpd_code)
    scope_type = scope_res.get("procurement_scope_type") or "UNKNOWN"
    scope_method = scope_res.get("scope_method") or "pre_research_scope_gate"
    if scope_type_override:
        scope_type = str(scope_type_override).strip().upper()

    admission_state, admission_reason = decide_admission(lifecycle, scope_type)

    # Post-award lifecycle-mode resolver uses the same evidence set.
    lifecycle_mode_res = resolve_commercial_lifecycle_mode(
        row,
        scope_type=scope_type,
        scope_method=scope_method,
    )
    lifecycle_mode = lifecycle_mode_res.get("mode") or REVIEW_REQUIRED
    lifecycle_mode_reason = lifecycle_mode_res.get("reason") or "NO_EVIDENCE"

    # Awarded direct supply: business admission excludes these to avoid
    # re-opening a completed direct sale. Keep the row as a review/close trail.
    if admission_state == EXCLUDED:
        return GateDecision(
            status=REJECTED,
            state_source="business_research_admission",
            admission_state=admission_state,
            admission_reason=admission_reason,
            scope_type=scope_type,
            scope_method=scope_method,
            lifecycle=lifecycle,
            lifecycle_mode=lifecycle_mode,
            lifecycle_mode_reason=lifecycle_mode_reason,
            reason="AWARDED_DIRECT_GOODS_EXCLUDED",
            recheck_eligible=False,
        )

    if admission_state == HOLD:
        return GateDecision(
            status=REVIEW if lifecycle_mode == REVIEW_REQUIRED else WAITING,
            state_source="business_research_admission",
            admission_state=admission_state,
            admission_reason=admission_reason,
            scope_type=scope_type,
            scope_method=scope_method,
            lifecycle=lifecycle,
            lifecycle_mode=lifecycle_mode,
            lifecycle_mode_reason=lifecycle_mode_reason,
            reason=admission_reason,
            recheck_eligible=True,
        )

    if admission_state != ELIGIBLE:
        return GateDecision(
            status=REVIEW,
            state_source="business_research_admission",
            admission_state=admission_state,
            admission_reason=admission_reason,
            scope_type=scope_type,
            scope_method=scope_method,
            lifecycle=lifecycle,
            lifecycle_mode=lifecycle_mode,
            lifecycle_mode_reason=lifecycle_mode_reason,
            reason=f"UNEXPECTED_ADMISSION:{admission_state}",
            recheck_eligible=True,
        )

    # ELIGIBLE rows only: full card when scope is a genuine commercial scope
    # AND the decisive materialisation evidence is present (OKPD prior +
    # canonical S7 document links). Otherwise a deterministic review record
    # (never guessed ACCEPTED) that can be re-checked on new evidence.
    if scope_type in _FULL_CARD_SCOPES:
        if callable(prior_evidence_fn):
            prior_evidence = prior_evidence_fn(row)
        else:
            prior_evidence = None
        okpd_prior_check = bool(prior_evidence)
        if callable(document_evidence_fn):
            doc_evidence = document_evidence_fn(row) or {}
        else:
            doc_evidence = {}
        doc_links = (
            int(doc_evidence.get("unique_source_document_id_count") or 0)
            if isinstance(doc_evidence, dict)
            else 0
        )
        document_present = doc_links > 0
        if okpd_prior_check and document_present:
            return GateDecision(
                status=ACCEPTED,
                state_source="business_research_admission+scope+okpd_prior+doc_links",
                admission_state=admission_state,
                admission_reason=admission_reason,
                scope_type=scope_type,
                scope_method=scope_method,
                lifecycle=lifecycle,
                lifecycle_mode=lifecycle_mode,
                lifecycle_mode_reason=lifecycle_mode_reason,
                reason="ELIGIBLE_COMMERCIAL_SCOPE",
                recheck_eligible=True,
                meta={
                    "okpd_prior_present": True,
                    "s7_document_links": doc_links,
                },
            )
        return GateDecision(
            status=REVIEW,
            state_source="business_research_admission+scope",
            admission_state=admission_state,
            admission_reason=admission_reason,
            scope_type=scope_type,
            scope_method=scope_method,
            lifecycle=lifecycle,
            lifecycle_mode=lifecycle_mode,
            lifecycle_mode_reason=lifecycle_mode_reason,
            reason=(
                "ELIGIBLE_SCOPE_MISSING_MATERIALISATION_EVIDENCE"
                f":okpd_prior={int(okpd_prior_check)};s7_doc_links={document_present}"
            ),
            recheck_eligible=True,
            meta={
                "okpd_prior_present": okpd_prior_check,
                "s7_document_links": doc_links,
            },
        )
    return GateDecision(
        status=REVIEW,
        state_source="business_research_admission+scope",
        admission_state=admission_state,
        admission_reason=admission_reason,
        scope_type=scope_type,
        scope_method=scope_method,
        lifecycle=lifecycle,
        lifecycle_mode=lifecycle_mode,
        lifecycle_mode_reason=lifecycle_mode_reason,
        reason=f"ELIGIBLE_UNRESOLVED_SCOPE:{scope_type}",
        recheck_eligible=True,
    )


def score_cohort(
    rows: Sequence[Dict[str, Any]],
    *,
    lifecycle_of: Optional[Callable[[Dict[str, Any]], Any]] = None,
    scope_override_of: Optional[Callable[[Dict[str, Any]], Any]] = None,
    as_of: Optional[date] = None,
    prior_evidence_of: Optional[
        Callable[[Dict[str, Any]], Any]
    ] = None,
    document_evidence_of: Optional[
        Callable[[Dict[str, Any]], Any]
    ] = None,
) -> Counter:
    """Deterministic gate-score distribution for a cohort (pure summary)."""
    counts: Counter = Counter()
    for row in rows:
        decision = resolve_gate_decision(
            row,
            lifecycle=lifecycle_of(row) if callable(lifecycle_of) else None,
            scope_type_override=(
                scope_override_of(row) if callable(scope_override_of) else None
            ),
            as_of=as_of,
            prior_evidence_fn=(
                prior_evidence_of if callable(prior_evidence_of) else None
            ),
            document_evidence_fn=(
                document_evidence_of if callable(document_evidence_of) else None
            ),
        )
        counts[decision.status] += 1
        counts[f"admission:{decision.admission_state}"] += 1
    counts["total"] = len(rows)
    return counts


__all__ = [
    "ACCEPTED",
    "GATE_VERSION",
    "GateDecision",
    "REJECTED",
    "REVIEW",
    "WAITING",
    "resolve_gate_decision",
    "score_cohort",
]
