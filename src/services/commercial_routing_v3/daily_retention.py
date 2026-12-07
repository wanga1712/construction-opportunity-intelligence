"""Pure daily-existence predicate for CRM procurement projection cards."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Any


PREDICATE_VERSION = "CRM_DAILY_EXISTENCE_END_DATE_35D_V3_AWARDED_DATE_PRECEDENCE"
OBJECT_GRACE_DAYS = 35


class RetentionDecision(StrEnum):
    KEEP_VISIBLE = "KEEP_VISIBLE"
    KEEP_HIDDEN_GRACE = "KEEP_HIDDEN_GRACE"
    KEEP_EXECUTION_IN_FUTURE = "KEEP_EXECUTION_IN_FUTURE"
    REMOVE_DIRECT_AFTER_END = "REMOVE_DIRECT_AFTER_END"
    REMOVE_OBJECT_NO_AWARD_AFTER_35D = "REMOVE_OBJECT_NO_AWARD_AFTER_35D"
    REMOVE_COMPLETED = "REMOVE_COMPLETED"
    REMOVE_EXECUTION_DATE_PASSED = "REMOVE_EXECUTION_DATE_PASSED"
    AMBIGUOUS = "AMBIGUOUS"


@dataclass(frozen=True)
class DailyRetentionResult:
    decision: RetentionDecision
    should_remain: bool
    reason: str
    anchor_date: date | None
    execution_end_date: date | None
    grace_end_date: date | None


def _as_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = str(value).strip()
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def _norm(value: Any) -> str:
    return str(value or "").strip().casefold()


def decide_daily_retention(
    *,
    scope_type: Any,
    crm_stage: Any,
    award_status: Any,
    end_date: Any,
    execution_end_at: Any = None,
    delivery_end_date: Any = None,
    contract_signed_at: Any = None,
    source_lifecycle: Any = None,
    source_status: Any = None,
    as_of_date: date,
) -> DailyRetentionResult:
    """Apply the frozen retention rule using an explicit business-date anchor.

    The caller supplies PostgreSQL ``current_date`` so the projector and its
    read-only database predicate use the same Europe/Moscow date boundary.
    ``contract_signed_at`` is accepted for provenance but is not an execution
    end date or a substitute for an explicit award lifecycle state.
    """
    scope = str(scope_type or "").strip().upper()
    anchor = _as_date(end_date)
    execution_end = _as_date(execution_end_at)
    if execution_end is None:
        execution_end = _as_date(delivery_end_date)
    grace_end = anchor + timedelta(days=OBJECT_GRACE_DAYS) if anchor else None

    known_scopes = {"DIRECT_GOODS", "WORKS_WITH_EMBEDDED_PRODUCTS", "DESIGN_PROJECT"}
    if scope not in known_scopes:
        return DailyRetentionResult(
            RetentionDecision.AMBIGUOUS, True, "SCOPE_UNKNOWN", anchor,
            execution_end, grace_end,
        )

    states = {
        _norm(crm_stage), _norm(award_status), _norm(source_lifecycle),
        _norm(source_status),
    }
    if "completed" in states:
        return DailyRetentionResult(
            RetentionDecision.REMOVE_COMPLETED, False, "EXPLICIT_COMPLETED_STATUS",
            anchor, execution_end, grace_end,
        )
    if scope == "DIRECT_GOODS":
        if anchor is None:
            return DailyRetentionResult(
                RetentionDecision.AMBIGUOUS, True, "END_DATE_MISSING_OR_INVALID",
                None, execution_end, None,
            )
        if anchor >= as_of_date:
            return DailyRetentionResult(
                RetentionDecision.KEEP_VISIBLE, True, "DIRECT_END_DATE_CURRENT_OR_FUTURE",
                anchor, execution_end, None,
            )
        return DailyRetentionResult(
            RetentionDecision.REMOVE_DIRECT_AFTER_END, False, "DIRECT_END_DATE_PASSED",
            anchor, execution_end, None,
        )

    is_awarded = bool(states & {"awarded", "razygranye", "execution"})
    if is_awarded:
        if execution_end is None:
            return DailyRetentionResult(
                RetentionDecision.AMBIGUOUS, True, "AWARDED_EXECUTION_END_UNKNOWN",
                anchor, None, grace_end,
            )
        if execution_end >= as_of_date:
            return DailyRetentionResult(
                RetentionDecision.KEEP_EXECUTION_IN_FUTURE, True,
                "EXECUTION_END_CURRENT_OR_FUTURE", anchor, execution_end, grace_end,
            )
        return DailyRetentionResult(
            RetentionDecision.REMOVE_EXECUTION_DATE_PASSED, False,
            "EXECUTION_END_PASSED", anchor, execution_end, grace_end,
        )

    if anchor is None:
        return DailyRetentionResult(
            RetentionDecision.AMBIGUOUS, True, "END_DATE_MISSING_OR_INVALID",
            None, execution_end, None,
        )

    if anchor >= as_of_date:
        return DailyRetentionResult(
            RetentionDecision.KEEP_VISIBLE, True, "OBJECT_END_DATE_CURRENT_OR_FUTURE",
            anchor, execution_end, grace_end,
        )
    if as_of_date <= grace_end:
        return DailyRetentionResult(
            RetentionDecision.KEEP_HIDDEN_GRACE, True, "OBJECT_WITHIN_35_DAY_GRACE",
            anchor, execution_end, grace_end,
        )
    return DailyRetentionResult(
        RetentionDecision.REMOVE_OBJECT_NO_AWARD_AFTER_35D, False,
        "OBJECT_GRACE_EXPIRED_WITHOUT_AWARD", anchor, execution_end, grace_end,
    )
