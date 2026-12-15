"""Production V3 projection writer: S7 READ → S13 crm_procurements UPSERT.

Replaces legacy sync_all_processed as the production admission path.
Does not run AI routing or opportunity generation.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.domain.commercial_routing_v3 import SourceContour
from src.services.commercial_routing_v3.projection import (
    FULL_AWARDED_HISTORY_IMPORTED,
    LEGACY_COMMERCIAL_FILTER_BEFORE_V3,
    OPEN_REQUIRES_DOCS_PROCESSED,
    OPEN_REQUIRES_KEYWORD_MATCH,
    OPEN_REQUIRES_USER_OKPD,
    RAW_PROJECTED_PROCUREMENT_IS_ACTIVE_LEAD,
    TARGET_PROJECTION_USES_S7_PROCESSED_DOCUMENTS,
    V3_PROJECTION_PARALLEL_LEGACY_WRITER,
    LifecycleIdentity,
    NotProjectedReason,
    SourceStage,
    admit_source_row,
    normalize_contract_number,
    resolve_lifecycle_identity,
    stage_from_source_table,
)
from src.services.commercial_routing_v3.source_contour import resolve_source_contour
from src.services.commercial_routing_v3.daily_retention import (
    DailyRetentionResult,
    PREDICATE_VERSION as DAILY_RETENTION_PREDICATE_VERSION,
    RetentionDecision,
    decide_daily_retention,
)
from src.services.commercial_routing_v3.source_lifecycle import (
    lifecycle_crm_stage_status,
    normalize_source_lifecycle_event,
)
from src.services.pre_research_scope_gate import (
    SCOPE_DESIGN,
    SCOPE_DIRECT_GOODS,
    SCOPE_WORKS_EMBEDDED,
    classify_pre_research_scope,
)

from src.services.commercial_routing_v3.commercial_preadmission_gate import (
    ACCEPTED,
    REJECTED,
    REVIEW,
    WAITING,
    resolve_gate_decision,
)

from src.services.commercial_routing_v3.business_research_admission import (
    ADMISSION_POLICY_VERSION,
    decide_admission,
)

from src.services.commercial_routing_v3.okpd_priors import (
    load_okpd_priors_from_db,
    match_okpd_priors,
)
from src.services.commercial_routing_v3.document_links import (
    resolve_document_links,
)
from src.services.commercial_routing_v3.review_candidate_store import (
    DEFAULT_BATCH_LIMIT as REVIEW_CANDIDATE_BATCH_LIMIT,
    claim_review_batch,
    count_active_review_candidates,
    persist_review_candidate,
    promote_review_candidate,
    release_review_candidate,
    record_review_check,
)


logger = logging.getLogger(__name__)

PRODUCTION_PROJECTION_WRITER = "V3"
LEGACY_SYNC_ALL_PROCESSED_PRODUCTION_PATH = False
PARALLEL_LEGACY_PROJECTION_WRITER = V3_PROJECTION_PARALLEL_LEGACY_WRITER
PROJECTED_ROW_ACTIVE_LEAD = RAW_PROJECTED_PROCUREMENT_IS_ACTIVE_LEAD
CROSS_CONTOUR_FALSE_DEDUPE = False

assert PRODUCTION_PROJECTION_WRITER == "V3"
assert LEGACY_SYNC_ALL_PROCESSED_PRODUCTION_PATH is False
assert PARALLEL_LEGACY_PROJECTION_WRITER is False
assert TARGET_PROJECTION_USES_S7_PROCESSED_DOCUMENTS is False
assert OPEN_REQUIRES_DOCS_PROCESSED is False
assert OPEN_REQUIRES_USER_OKPD is False
assert OPEN_REQUIRES_KEYWORD_MATCH is False
assert LEGACY_COMMERCIAL_FILTER_BEFORE_V3 is False
assert FULL_AWARDED_HISTORY_IMPORTED is False
assert PROJECTED_ROW_ACTIVE_LEAD is False

# Canonical S7 OKPD truth: okpd_id → collection_codes_okpd.sub_code (+ name).
# NOT main_code. V3 projection must never drop these fields.
_OKPD_SELECT = """
                    c.okpd_id AS source_okpd_id,
                    o.sub_code AS okpd_code,
                    o.name AS okpd_name
"""
_OKPD_JOIN = "LEFT JOIN collection_codes_okpd o ON o.id = c.okpd_id"
_REGION_SELECT = """
                    c.region_id,
                    COALESCE(NULLIF(btrim(c.delivery_region), ''), r.name) AS delivery_region,
                    c.delivery_address
"""
_REGION_JOIN = "LEFT JOIN region r ON r.id = c.region_id"
_CONTRACTOR_SELECT = """
                    c.contractor_id AS source_contractor_id,
                    COALESCE(ct.short_name, ct.full_name) AS winner_name,
                    ct.inn AS winner_inn,
                    ct.kpp AS winner_kpp
"""
_CONTRACTOR_JOIN = "LEFT JOIN contractor ct ON ct.id = c.contractor_id"

# (table, customer_expr, stage label for CRM storage)
_SOURCE_PULLS: Tuple[Tuple[str, str, SourceStage], ...] = (
    ("reestr_contract_44_fz", "customer", SourceStage.OPEN),
    ("reestr_contract_223_fz", "placer", SourceStage.OPEN),
    ("reestr_contract_44_fz_commission_work", "customer", SourceStage.WAITING_SOURCE_OUTCOME),
    ("reestr_contract_223_fz_commission_work", "placer", SourceStage.WAITING_SOURCE_OUTCOME),
    ("reestr_contract_44_fz_awarded", "customer", SourceStage.AWARDED),
    ("reestr_contract_223_fz_awarded", "placer", SourceStage.AWARDED),
    ("reestr_contract_44_fz_completed", "customer", SourceStage.TERMINAL),
    ("reestr_contract_44_fz_unclear", "customer", SourceStage.TERMINAL),
    ("reestr_contract_44_fz_unknown", "customer", SourceStage.TERMINAL),
    ("reestr_contract_223_fz_completed", "placer", SourceStage.TERMINAL),
    ("reestr_contract_223_fz_unclear", "placer", SourceStage.TERMINAL),
)

_STAGE_CRM = {
    SourceStage.OPEN: ("torgi", "submission_open"),
    SourceStage.WAITING_SOURCE_OUTCOME: ("commission", "commission"),
    SourceStage.AWARDED: ("razygranye", "awarded"),
    SourceStage.TERMINAL: ("commission", "terminal_no_result"),
}


@dataclass
class ProjectionSyncResult:
    dry_run: bool = False
    source_open_44: int = 0
    source_open_223: int = 0
    source_waiting_44: int = 0
    source_waiting_223: int = 0
    awarded_relevant: int = 0
    awarded_full_ignored: int = 0
    v3_eligible_unique: int = 0
    s13_crm_before: int = 0
    s13_crm_after: int = 0
    to_insert: int = 0
    to_update: int = 0
    to_reconcile: int = 0
    to_unchanged: int = 0
    review_candidates_persisted: int = 0
    review_candidates_rechecked: int = 0
    review_candidates_promoted: int = 0
    to_preserve_legacy: int = 0
    inserted: int = 0
    updated: int = 0
    stage_reconciled: int = 0
    duplicates_suppressed: int = 0
    legacy_preserved: int = 0
    full_awarded_ignored: int = 0
    pre_admission_skipped: int = 0
    pre_admission_skip_reasons: Dict[str, int] = field(default_factory=dict)
    awarded_direct_removed: int = 0
    retention_keep_visible: int = 0
    retention_keep_hidden_grace: int = 0
    retention_keep_execution_future: int = 0
    retention_remove_direct: int = 0
    retention_remove_object_grace_expired: int = 0
    retention_remove_completed: int = 0
    retention_remove_execution_expired: int = 0
    retention_ambiguous: int = 0
    existing_card_bypasses: int = 0
    existing_remove_candidates_updated: int = 0
    removed_candidates_scheduled_for_insert: int = 0
    keep_cards_allowed: bool = False
    ambiguous_cards_preserved: bool = False
    gate_accepted: int = 0
    gate_review: int = 0
    gate_waiting: int = 0
    gate_rejected: int = 0
    gate_decisions: Dict[str, int] = field(default_factory=dict)
    gate_skipped: List[Dict[str, Any]] = field(default_factory=list)
    write_actions: int = 0
    errors: int = 0
    pending_routing_count: int = 0
    skipped_lock: int = 0
    local_expired: int = 0
    local_deadline_unknown: int = 0
    runtime_seconds: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "writer": PRODUCTION_PROJECTION_WRITER,
            "dry_run": self.dry_run,
            "source_open_44": self.source_open_44,
            "source_open_223": self.source_open_223,
            "source_waiting_44": self.source_waiting_44,
            "source_waiting_223": self.source_waiting_223,
            "awarded_relevant": self.awarded_relevant,
            "awarded_full_ignored": self.awarded_full_ignored,
            "v3_eligible_unique": self.v3_eligible_unique,
            "s13_crm_before": self.s13_crm_before,
            "s13_crm_after": self.s13_crm_after,
            "to_insert": self.to_insert,
            "to_update": self.to_update,
            "to_reconcile": self.to_reconcile,
            "to_unchanged": self.to_unchanged,
            "review_candidates_persisted": self.review_candidates_persisted,
            "review_candidates_rechecked": self.review_candidates_rechecked,
            "review_candidates_promoted": self.review_candidates_promoted,
            "to_preserve_legacy": self.to_preserve_legacy,
            "inserted": self.inserted,
            "updated": self.updated,
            "stage_reconciled": self.stage_reconciled,
            "duplicates_suppressed": self.duplicates_suppressed,
            "legacy_preserved": self.legacy_preserved,
            "full_awarded_ignored": self.full_awarded_ignored,
            "pre_admission_skipped": self.pre_admission_skipped,
            "pre_admission_skip_reasons": self.pre_admission_skip_reasons,
            "awarded_direct_removed": self.awarded_direct_removed,
            "retention_predicate_version": DAILY_RETENTION_PREDICATE_VERSION,
            "retention_keep_visible": self.retention_keep_visible,
            "retention_keep_hidden_grace": self.retention_keep_hidden_grace,
            "retention_keep_execution_future": self.retention_keep_execution_future,
            "retention_remove_direct": self.retention_remove_direct,
            "retention_remove_object_grace_expired": self.retention_remove_object_grace_expired,
            "retention_remove_completed": self.retention_remove_completed,
            "retention_remove_execution_expired": self.retention_remove_execution_expired,
            "retention_ambiguous": self.retention_ambiguous,
            "existing_card_bypasses": self.existing_card_bypasses,
            "existing_remove_candidates_updated": self.existing_remove_candidates_updated,
            "removed_candidates_scheduled_for_insert": self.removed_candidates_scheduled_for_insert,
            "keep_cards_allowed": self.keep_cards_allowed,
            "ambiguous_cards_preserved": self.ambiguous_cards_preserved,
            "gate_accepted": self.gate_accepted,
            "gate_review": self.gate_review,
            "gate_waiting": self.gate_waiting,
            "gate_rejected": self.gate_rejected,
            "gate_decisions": self.gate_decisions,
            "gate_skipped": self.gate_skipped,
            "write_actions": self.write_actions,
            "errors": self.errors,
            "pending_routing_count": self.pending_routing_count,
            "skipped_lock": self.skipped_lock,
            "local_expired": self.local_expired,
            "local_deadline_unknown": self.local_deadline_unknown,
            "runtime_seconds": self.runtime_seconds,
            "PROJECTED_ROW_ACTIVE_LEAD": PROJECTED_ROW_ACTIVE_LEAD,
            "LEGACY_SYNC_ALL_PROCESSED_PRODUCTION_PATH": LEGACY_SYNC_ALL_PROCESSED_PRODUCTION_PATH,
        }


def _tender_dicts(tender_db, sql: str, params: Optional[dict] = None) -> List[Dict[str, Any]]:
    import psycopg2.extras

    conn = tender_db.get_connection()
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]


def _crm_current_date(crm_db) -> date:
    rows = crm_db.execute_query("SELECT current_date AS as_of_date") or []
    if not rows:
        raise RuntimeError("CRM_CURRENT_DATE_UNAVAILABLE")
    row = rows[0]
    value = row.get("as_of_date") if isinstance(row, dict) else row[0]
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _source_datetime(value: Any) -> Optional[datetime]:
    if isinstance(value, str):
        try:
            if " " in value:
                return datetime.strptime(value.split(".")[0], "%Y-%m-%d %H:%M:%S")
            return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    return None


def _effective_source_deadline(row: Dict[str, Any]) -> Tuple[Any, str, bool]:
    effective_end = row.get("end_date")
    if not str(row.get("source_table") or "").startswith("reestr_contract_223_fz"):
        return effective_end, "TRUSTED", False
    source_created = _source_datetime(row.get("source_created_at"))
    is_stale_source = bool(source_created and source_created < datetime(2026, 8, 16))
    if not is_stale_source:
        return effective_end, "TRUSTED", False
    source_updated = _source_datetime(row.get("source_updated_at"))
    is_repaired = bool(source_updated and source_updated >= datetime(2026, 8, 16))
    if is_repaired:
        return effective_end, "RECOVERED", True
    return None, "UNRECOVERABLE_LEGACY", True


def _pre_admit_new_card(
    row: Dict[str, Any],
    existing: Optional[Dict[str, Any]],
    *,
    as_of_date: date,
) -> Tuple[bool, str, DailyRetentionResult]:
    """Apply retention to existing cards and admission+retention to new rows."""
    source_table = str(row.get("source_table") or "")
    raw_stage = stage_from_source_table(source_table)
    effective_end, deadline_trust, _ = _effective_source_deadline(row)
    end_date = effective_end or (existing or {}).get("end_date")
    if deadline_trust == "UNRECOVERABLE_LEGACY":
        end_date = None
    projected_stage, projected_status = _crm_stage_for(
        source_table, end_date, raw_stage
    )
    stage = normalize_source_lifecycle_event(
        source_table=source_table,
        crm_stage=projected_stage,
        award_status=projected_status,
        end_date=row.get("end_date"),
    )
    scope = classify_pre_research_scope(row.get("auction_name"), row.get("okpd_code"))
    scope_type = str((existing or {}).get("procurement_scope_type") or "").strip().upper()
    if scope_type not in {SCOPE_DIRECT_GOODS, SCOPE_WORKS_EMBEDDED, SCOPE_DESIGN}:
        scope_type = str(scope.get("procurement_scope_type") or "UNKNOWN").strip().upper()

    prior = existing or {}
    prior_completed = any(
        str(prior.get(key) or "").strip().casefold() == "completed"
        for key in ("crm_stage", "award_status", "source_status", "source_lifecycle")
    )
    prior_awarded = (
        str(prior.get("crm_stage") or "").strip().casefold() in {"razygranye", "awarded"}
        or str(prior.get("award_status") or "").strip().casefold() in {"razygranye", "awarded"}
        or str(prior.get("source_lifecycle") or "").strip().casefold() == "awarded"
    )
    projected_awarded = str(stage).strip().casefold() in {"razygranye", "awarded"} or str(
        projected_status
    ).strip().casefold() == "awarded"
    if "completed" in source_table.casefold():
        stage_value, status_value = "completed", "completed"
    elif prior_completed or (prior_awarded and not projected_awarded):
        stage_value, status_value = prior.get("crm_stage"), prior.get("award_status")
    else:
        stage_value, status_value = stage, projected_status

    retention = decide_daily_retention(
        scope_type=scope_type,
        crm_stage=stage_value,
        award_status=status_value,
        source_lifecycle=prior.get("source_lifecycle"),
        source_status=prior.get("source_status"),
        end_date=end_date,
        execution_end_at=row.get("execution_end_at") or prior.get("execution_end_at"),
        delivery_end_date=row.get("delivery_end_date") or prior.get("delivery_end_date"),
        contract_signed_at=row.get("contract_signed_at") or prior.get("contract_signed_at"),
        as_of_date=as_of_date,
    )
    if existing is not None:
        return retention.should_remain, retention.reason, retention
    # Route uncertainty is not a commercial rejection.  Preserve a real,
    # current OPEN source row for document discovery only when its source
    # deadline is trusted and still valid; missing/expired deadlines remain
    # excluded by the lifecycle authority above.
    if (
        stage == SourceStage.OPEN
        and scope_type == "UNKNOWN"
        and deadline_trust in {"TRUSTED", "RECOVERED"}
        and end_date is not None
        and end_date >= as_of_date
    ):
        return True, "OPEN:REVIEW_REQUIRED:SCOPE_UNKNOWN_DOCUMENT_DISCOVERY", retention
    if retention.decision == RetentionDecision.AMBIGUOUS or not retention.should_remain:
        return False, retention.reason, retention

    if stage in {SourceStage.OPEN, SourceStage.WAITING_SOURCE_OUTCOME} and scope_type in {SCOPE_DIRECT_GOODS, SCOPE_WORKS_EMBEDDED, SCOPE_DESIGN}:
        return True, f"{stage.value}:{scope_type}", retention
    if stage == SourceStage.AWARDED and scope_type in {SCOPE_WORKS_EMBEDDED, SCOPE_DESIGN}:
        return True, f"{stage.value}:{scope_type}", retention
    return False, f"{stage.value}:{scope_type}:{scope.get('scope_method') or 'unknown'}", retention


def _crm_scalar(crm_db, sql: str, params: Optional[dict] = None) -> int:
    rows = crm_db.execute_query(sql, params) if params is not None else crm_db.execute_query(sql)
    if not rows:
        return 0
    row = rows[0]
    if isinstance(row, dict):
        return int(next(iter(row.values())))
    return int(row[0])


def _crm_stage_for(source_table: str, end_date: Any, stage: Optional[SourceStage] = None) -> Tuple[str, str]:
    """ONE canonical temporal lifecycle → crm_stage/award_status."""
    table = str(source_table or "")
    # Physical awarded/commission still win via normalizer; end_date drives open→waiting.
    if stage == SourceStage.AWARDED or "awarded" in table.lower():
        seed_stage, seed_status = "razygranye", "awarded"
    elif stage == SourceStage.WAITING_SOURCE_OUTCOME or "commission" in table.lower():
        seed_stage, seed_status = "commission", "commission"
    else:
        seed_stage, seed_status = "torgi", "submission_open"
    event = normalize_source_lifecycle_event(
        source_table=table,
        crm_stage=seed_stage,
        award_status=seed_status,
        end_date=end_date,
    )
    crm_stage, award_status = lifecycle_crm_stage_status(event, source_table=table)
    # WIP=S7-S13-LIFECYCLE-SYNC-1 section 3: a missing deadline is recorded
    # explicitly instead of masquerading as an open/waiting submission.
    if crm_stage == "torgi" and (
        end_date is None or (isinstance(end_date, str) and not end_date.strip())
    ):
        award_status = "deadline_unknown"
    return crm_stage, award_status


def _contour_match_sql(contour: SourceContour) -> str:
    # Escape %% for psycopg2 pyformat (ILIKE wildcards).
    if contour == SourceContour.CORPORATE_223FZ:
        return "source_table ILIKE '%%223_fz%%'"
    return "(source_table ILIKE '%%44_fz%%' OR source_table ILIKE '%%615%%')"


# --- lifecycle bookkeeping + bounded temporal reconciliation -----------------

V3_SYNC_JOB_TYPE = "v3_projection_sync"
OPEN_PULL_WATERMARK_OVERLAP = timedelta(minutes=10)
RUNNING_SYNC_STALE_AFTER = timedelta(minutes=30)


def _resolve_open_watermark(crm_db, now: datetime) -> Optional[datetime]:
    """Start of the previous successful V3 run (minus overlap), or None (bootstrap).

    Used to pull only source rows changed since the last completed cycle instead
    of re-reading the whole open surface (301k + 124k rows) every 5 minutes.
    """
    rows = crm_db.execute_query(
        "SELECT started_at FROM crm_sync_jobs "
        "WHERE job_type = %s AND status = 'ok' ORDER BY id DESC LIMIT 1",
        (V3_SYNC_JOB_TYPE,),
    )
    if not rows:
        return None
    value = rows[0]["started_at"] if isinstance(rows[0], dict) else rows[0][0]
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value - OPEN_PULL_WATERMARK_OVERLAP


def _start_sync_job(crm_db, started_at: datetime) -> Optional[int]:
    try:
        crm_db.execute_update(
            "INSERT INTO crm_sync_jobs "
            "(job_type, trigger_type, requested_by, status, started_at, created_at) "
            "VALUES (%s, 'scheduled', 'run_crm_sync', 'running', %s, now())",
            (V3_SYNC_JOB_TYPE, started_at),
        )
        return int(_crm_scalar(
            crm_db,
            "SELECT id FROM crm_sync_jobs WHERE job_type = %s ORDER BY id DESC LIMIT 1",
            (V3_SYNC_JOB_TYPE,),
        ))
    except Exception as exc:  # noqa: BLE001
        logger.warning("v3 sync job start failed: %s", exc)
        return None


def _finish_sync_job(crm_db, job_id: Optional[int], payload: Dict[str, Any], error: Optional[str] = None) -> None:
    if job_id is None:
        return
    try:
        crm_db.execute_update(
            "UPDATE crm_sync_jobs SET status = %s, finished_at = now(), "
            "processed_count = %s, updated_count = %s, awarded_count = %s, "
            "not_found_count = 0, error_count = %s, error_message = %s WHERE id = %s",
            (
                "error" if error else "ok",
                int(payload.get("v3_eligible_unique") or 0),
                int(payload.get("updated") or 0),
                int(payload.get("stage_reconciled") or 0) + int(payload.get("local_expired") or 0),
                int(payload.get("errors") or 0),
                error,
                job_id,
            ),
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("v3 sync job finish failed: %s", exc)


def _rederive_local_lifecycle(crm_db, dry_run: bool) -> Dict[str, int]:
    """Bounded temporal re-derivation of S13 lifecycle state without reading S7.

    Only physical 'torgi' rows are touched; awarded/commission/manual_hold rows
    are never modified, so no state regression is possible here.
    """
    counts = {
        "expired": int(_crm_scalar(
            crm_db,
            "SELECT count(*) FROM crm_procurements WHERE crm_stage = 'torgi' "
            "AND end_date IS NOT NULL AND end_date < current_date "
            "AND award_status = 'submission_open'",
        )),
        "deadline_unknown": int(_crm_scalar(
            crm_db,
            "SELECT count(*) FROM crm_procurements WHERE crm_stage = 'torgi' "
            "AND end_date IS NULL AND award_status IS DISTINCT FROM 'deadline_unknown'",
        )),
    }
    if dry_run:
        return counts
    if counts["expired"]:
        crm_db.execute_update(
            "UPDATE crm_procurements SET award_status = 'submission_closed_waiting_award', "
            "crm_updated_at = now() WHERE crm_stage = 'torgi' AND end_date IS NOT NULL "
            "AND end_date < current_date AND award_status = 'submission_open'"
        )
    if counts["deadline_unknown"]:
        crm_db.execute_update(
            "UPDATE crm_procurements SET award_status = 'deadline_unknown', "
            "crm_updated_at = now() WHERE crm_stage = 'torgi' AND end_date IS NULL "
            "AND award_status IS DISTINCT FROM 'deadline_unknown'"
        )
    return counts


def _build_crm_index(crm_db) -> Dict[str, Any]:
    """In-memory lifecycle index to avoid N+1 lookups."""
    rows = crm_db.execute_query(
        "SELECT p.id, p.source_table, p.source_id, p.contract_number, p.crm_stage, "
        "p.award_status, p.source_status, p.start_date, p.end_date, "
        "p.delivery_start_date, p.delivery_end_date, "
        "p.initial_price, p.final_price, p.auction_name, p.okpd_code, p.okpd_name, "
        "p.customer, p.source_customer_id, p.delivery_region, p.tender_link, "
        "p.winner_name, p.winner_inn, p.final_contract_price, "
        "p.contract_signed_at, p.execution_end_at, p.deadline_trust, "
        "p.source_awarded_table, p.source_awarded_id, p.ai_assessment_status, "
        "a.source_lifecycle, a.procurement_scope_type, a.admission_state, "
        "a.admission_policy_version "
        "FROM crm_procurements p "
        "LEFT JOIN crm_procurement_scope_authority a ON a.procurement_id = p.id"
    ) or []
    by_stable: Dict[Tuple, Dict[str, Any]] = {}
    by_prov: Dict[Tuple, Dict[str, Any]] = {}
    by_awarded: Dict[Tuple, Dict[str, Any]] = {}
    for r in rows:
        d = dict(r) if not isinstance(r, dict) else r
        st = str(d.get("source_table") or "")
        contour = resolve_source_contour(source_table=st)
        cn = normalize_contract_number(d.get("contract_number"))
        if cn and contour != SourceContour.UNKNOWN:
            key = ("stable", contour.value, cn)
            by_stable.setdefault(key, d)
        if d.get("source_id") is not None:
            by_prov[(st, int(d["source_id"]))] = d
        if d.get("source_awarded_table") and d.get("source_awarded_id") is not None:
            by_awarded[(str(d["source_awarded_table"]), int(d["source_awarded_id"]))] = d
    return {"by_stable": by_stable, "by_prov": by_prov, "by_awarded": by_awarded, "rows": rows}


def _find_existing_indexed(index: Dict[str, Any], ident: LifecycleIdentity) -> Optional[Dict[str, Any]]:
    if ident.source_table and ident.source_id is not None:
        hit = index["by_prov"].get((ident.source_table, int(ident.source_id)))
        if hit:
            return hit
        hit = index["by_awarded"].get((ident.source_table, int(ident.source_id)))
        if hit:
            return hit
    if ident.contract_number:
        hit = index["by_stable"].get(ident.key())
        if hit:
            return hit
    return None


def _find_existing(crm_db, ident: LifecycleIdentity) -> Optional[Dict[str, Any]]:
    if ident.source_table and ident.source_id is not None:
        rows = crm_db.execute_query(
            """
            SELECT * FROM crm_procurements
            WHERE source_table = %(st)s AND source_id = %(sid)s
            LIMIT 1
            """,
            {"st": ident.source_table, "sid": int(ident.source_id)},
        )
        if rows:
            return dict(rows[0]) if not isinstance(rows[0], dict) else rows[0]
        rows = crm_db.execute_query(
            """
            SELECT * FROM crm_procurements
            WHERE source_awarded_table = %(st)s AND source_awarded_id = %(sid)s
            LIMIT 1
            """,
            {"st": ident.source_table, "sid": int(ident.source_id)},
        )
        if rows:
            return dict(rows[0]) if not isinstance(rows[0], dict) else rows[0]
    if ident.contract_number:
        rows = crm_db.execute_query(
            f"""
            SELECT * FROM crm_procurements
            WHERE btrim(contract_number) = %(cn)s
              AND {_contour_match_sql(ident.source_contour)}
            ORDER BY id ASC
            LIMIT 2
            """,
            {"cn": ident.contract_number},
        )
        if rows:
            return dict(rows[0]) if not isinstance(rows[0], dict) else rows[0]
    return None


def _load_crm_identity_sets(crm_db) -> Tuple[set, set, set]:
    """Return (source_ids, cn_44, cn_223) for awarded admission."""
    rows = crm_db.execute_query(
        "SELECT source_id, source_table, contract_number, source_awarded_id FROM crm_procurements"
    ) or []
    ids: set = set()
    cn44: set = set()
    cn223: set = set()
    for r in rows:
        d = dict(r) if not isinstance(r, dict) else r
        if d.get("source_id") is not None:
            ids.add(int(d["source_id"]))
        if d.get("source_awarded_id") is not None:
            ids.add(int(d["source_awarded_id"]))
        cn = normalize_contract_number(d.get("contract_number"))
        if not cn:
            continue
        st = str(d.get("source_table") or "")
        if "223" in st:
            cn223.add(cn)
        else:
            cn44.add(cn)
    return ids, cn44, cn223


def _pull_source_rows(
    tender_db,
    crm_db,
    *,
    awarded_watermark: datetime,
    open_watermark: Optional[datetime] = None,
) -> Tuple[List[Dict[str, Any]], ProjectionSyncResult]:
    result = ProjectionSyncResult()
    crm_ids, cn44, cn223 = _load_crm_identity_sets(crm_db)
    out: List[Dict[str, Any]] = []

    _cols_cache: Dict[str, set] = {}

    def _table_columns(tbl: str) -> set:
        if tbl not in _cols_cache:
            rows = _tender_dicts(
                tender_db,
                "SELECT column_name FROM information_schema.columns WHERE table_name = %(t)s",
                {"t": tbl},
            ) or []
            _cols_cache[tbl] = {str(r.get("column_name") or "") for r in rows}
        return _cols_cache[tbl]

    for table, cust_col, stage in _SOURCE_PULLS:
        if stage not in (SourceStage.AWARDED, SourceStage.TERMINAL):
            # Incremental open pull: only rows changed since the previous
            # successful cycle (WIP=S7-S13-LIFECYCLE-SYNC-1 section 5).
            if stage == SourceStage.WAITING_SOURCE_OUTCOME and "223" in table:
                wm_clause = "WHERE c.end_date >= current_date"
                params = None
            else:
                # Refresh current canonical lifecycle facts even when S7's
                # updated_at is old or absent. Also reconcile every CRM-linked
                # source id so status/deadline changes are not hidden by a
                # stale incremental watermark.
                linked = crm_db.execute_query(
                    "SELECT source_id FROM crm_procurements WHERE source_table = %s AND source_id IS NOT NULL",
                    (table,),
                ) or []
                linked_ids = [int((dict(r) if not isinstance(r, dict) else r)["source_id"]) for r in linked]
                wm_clause = (
                    "WHERE (c.end_date >= current_date OR c.end_date IS NULL "
                    "OR c.id = ANY(%(linked_ids)s) OR c.updated_at > %(owm)s)"
                    if open_watermark is not None else
                    "WHERE (c.end_date >= current_date OR c.end_date IS NULL OR c.id = ANY(%(linked_ids)s))"
                )
                params = {"linked_ids": linked_ids, **({"owm": open_watermark} if open_watermark is not None else {})}
            sql = f"""
                SELECT
                    c.id AS source_id,
                    c.contract_number,
                    c.auction_name,
                    c.initial_price,
                    c.final_price,
                    c.{cust_col} AS customer,
                    c.start_date,
                    c.end_date,
                    c.delivery_start_date,
                    c.delivery_end_date,
                    c.tender_link,
                    c.updated_at AS source_updated_at,
                    c.created_at AS source_created_at,
                    c.customer_id AS source_customer_id,
                    {_REGION_SELECT},
                    {_OKPD_SELECT}
                FROM {table} c
                {_OKPD_JOIN}
                {_REGION_JOIN}
                {wm_clause}
            """
            rows = _tender_dicts(
                tender_db, sql,
                params if stage != SourceStage.WAITING_SOURCE_OUTCOME or "223" not in table
                else None,
            )
            for row in rows:
                row["source_table"] = table
                out.append(row)
            n = len(rows)
            if table.endswith("44_fz") and "commission" not in table and "awarded" not in table:
                result.source_open_44 = n
            elif table.endswith("223_fz") and "commission" not in table and "awarded" not in table:
                result.source_open_223 = n
            elif "44_fz_commission" in table:
                result.source_waiting_44 = n
            elif "223_fz_commission" in table:
                result.source_waiting_223 = n
            continue

        # AWARDED / TERMINAL: existing identity OR incremental watermark only
        is_223 = "223" in table
        cn_list = list(cn223 if is_223 else cn44) or ["__none__"]
        id_list = list(crm_ids) or [-1]
        # terminal physical tables (e.g. *_completed) may lack created/updated_at
        _cols = _table_columns(table)
        upd_expr = "c.updated_at" if "updated_at" in _cols else "NULL::timestamptz"
        cre_expr = "c.created_at" if "created_at" in _cols else "NULL::timestamptz"
        if stage == SourceStage.TERMINAL:
            # Cheap incremental terminal pull: only recently changed terminal rows
            # (historical terminal transitions were reconciled by identity).
            sql = f"""
                SELECT
                    c.id AS source_id, c.contract_number, c.auction_name,
                    c.initial_price, c.final_price, c.{cust_col} AS customer,
                    c.start_date, c.end_date, c.delivery_start_date, c.delivery_end_date,
                    c.tender_link, {upd_expr} AS source_updated_at,
                    {cre_expr} AS source_created_at, c.customer_id AS source_customer_id,
                    {_REGION_SELECT}, {_OKPD_SELECT}
                FROM {table} c {_OKPD_JOIN} {_REGION_JOIN}
                WHERE {upd_expr} > %(wm)s
            """
            rows = _tender_dicts(tender_db, sql, {"wm": awarded_watermark}) or []
            for row in rows:
                row["source_table"] = table
                out.append(row)
            continue
        sql = f"""
            SELECT
                c.id AS source_id,
                c.contract_number,
                c.auction_name,
                c.initial_price,
                c.final_price,
                c.{cust_col} AS customer,
                c.start_date,
                c.end_date,
                c.delivery_start_date,
                c.delivery_end_date,
                c.tender_link,
                {upd_expr} AS source_updated_at,
                {cre_expr} AS source_created_at,
                c.customer_id AS source_customer_id,
                {_REGION_SELECT},
                {_OKPD_SELECT},
                {_CONTRACTOR_SELECT},
                CASE
                  WHEN NULLIF(btrim(c.contract_number),'') = ANY(%(cns)s)
                    OR c.id = ANY(%(ids)s) THEN 'EXISTING'
                  WHEN {upd_expr} > %(wm)s THEN 'INCREMENTAL'
                  ELSE 'HISTORY'
                END AS award_bucket
            FROM {table} c
            {_OKPD_JOIN}
            {_REGION_JOIN}
            {_CONTRACTOR_JOIN}
        """
        rows = _tender_dicts(
            tender_db,
            sql,
            {"cns": cn_list, "ids": id_list, "wm": awarded_watermark},
        )
        for row in rows:
            row["source_table"] = table
            bucket = row.pop("award_bucket", "HISTORY")
            if bucket == "HISTORY":
                result.awarded_full_ignored += 1
                continue
            result.awarded_relevant += 1
            out.append(row)

    result.full_awarded_ignored = result.awarded_full_ignored
    return out, result


def _fetch_source_row_by_identity(
    tender_db, source_table: str, source_id: int
) -> Optional[Dict[str, Any]]:
    """Read a single S7 row by identity (independent of the source watermark).

    WIP-34.S1-F defect-3: persisted REVIEW candidates must be re-checked even
    when their ``source_updated_at`` did not change and the incremental pull
    skipped them.  This targeted read-only lookup restores the exact row shape
    produced by ``_pull_source_rows`` so the gate can be re-run on fresh
    document-link / OKPD-prior evidence.  It intentionally mirrors the
    per-stage column set of ``_pull_source_rows`` (contractor columns only for
    AWARDED tables; terminal tables may lack ``updated_at``/``created_at``).
    """
    table = str(source_table or "")
    # Strict allow-list: the re-check must only ever touch the exact tables the
    # incremental pull knows about.  No prefix matching: an unknown / typo'd
    # table returns None without issuing any query.
    matches = [
        (pull_cust, stage)
        for pull_table, pull_cust, stage in _SOURCE_PULLS
        if pull_table == table
    ]
    if not matches:
        return None
    cust_col, stage = matches[0]
    is_223 = "223" in table
    # Mirror _pull_source_rows: terminal physical tables may lack these columns.
    cols = _tender_dicts(
        tender_db,
        "SELECT column_name FROM information_schema.columns WHERE table_name = %(t)s",
        {"t": table},
    ) or []
    col_set = {str(c.get("column_name") or "") for c in cols}
    upd_expr = "c.updated_at" if "updated_at" in col_set else "NULL::timestamptz"
    cre_expr = "c.created_at" if "created_at" in col_set else "NULL::timestamptz"
    if stage == SourceStage.AWARDED:
        contractor_col = _CONTRACTOR_SELECT
        contractor_join = _CONTRACTOR_JOIN
    else:
        contractor_col = "NULL::text AS _dummy"
        contractor_join = ""
    sql = f"""
        SELECT
            c.id AS source_id,
            c.contract_number,
            c.auction_name,
            c.initial_price,
            c.final_price,
            c.{cust_col} AS customer,
            c.start_date,
            c.end_date,
            c.delivery_start_date,
            c.delivery_end_date,
            c.tender_link,
            {upd_expr} AS source_updated_at,
            {cre_expr} AS source_created_at,
            c.customer_id AS source_customer_id,
            {_REGION_SELECT},
            {_OKPD_SELECT},
            {contractor_col}
        FROM {table} c
        {_OKPD_JOIN}
        {_REGION_JOIN}
        {contractor_join}
        WHERE c.id = %(sid)s
        LIMIT 1
    """
    rows = _tender_dicts(tender_db, sql, {"sid": int(source_id)}) or []
    if not rows:
        return None
    row = rows[0]
    row["source_table"] = table
    return row

def _row_unchanged(existing: Dict[str, Any], payload: Dict[str, Any]) -> bool:
    """Defect-2 helper: True when the projected payload equals the stored row.

    Compares the writable projection fields against the existing CRM row so an
    unchanged source row never triggers an UPDATE (and therefore never bumps
    ``crm_updated_at``). Only fields the writer actually sets are compared;
    unrelated/user columns are preserved untouched either way.
    """
    comparable_fields = (
        "source_table",
        "source_id",
        "contract_number",
        "auction_name",
        "initial_price",
        "final_price",
        "customer",
        "delivery_region",
        "region_id",
        "okpd_code",
        "okpd_name",
        "start_date",
        "end_date",
        "delivery_start_date",
        "delivery_end_date",
        "tender_link",
        "source_updated_at",
        "crm_stage",
        "award_status",
        "winner_name",
        "winner_inn",
        "final_contract_price",
        "deadline_trust",
        "source_awarded_table",
        "source_awarded_id",
    )
    # SQL-semantics-aware comparison so an unchanged source row produces zero
    # UPDATE statements (and therefore zero crm_updated_at bumps).
    #
    # * COALESCE fields: a NULL projected value never overwrites the stored
    #   value, so a payload NULL cannot be the reason for a write.
    # * Lifecycle (stale-guard) fields: the UPDATE keeps the current
    #   end_date/crm_stage/award_status when the projected source_updated_at is
    #   older than the stored one, so such a "difference" is not a real change.
    coalesce_fields = {
        "auction_name", "initial_price", "final_price", "customer",
        "delivery_region", "region_id", "okpd_code", "okpd_name",
        "start_date", "delivery_start_date", "delivery_end_date",
        "tender_link", "source_updated_at", "winner_name", "winner_inn",
        "final_contract_price", "source_awarded_table", "source_awarded_id",
    }
    stale_guard_fields = {"end_date", "crm_stage", "award_status"}

    def _stale_guard(field: str) -> bool:
        if field not in stale_guard_fields:
            return False
        p = payload.get("source_updated_at")
        e = existing.get("source_updated_at")
        if p is None or e is None:
            return False
        try:
            return p < e
        except TypeError:
            return False

    for field in comparable_fields:
        lhs = payload.get(field)
        rhs = existing.get(field)
        if lhs is None and field in coalesce_fields:
            continue  # NULL payload cannot change the stored value
        if lhs is None:
            lhs = None
        if rhs is None:
            rhs = None
        if lhs != rhs:
            # Allow int-like numeric equality (psycopg may return str vs int).
            if field in {"initial_price", "final_price", "final_contract_price"}:
                try:
                    if float(lhs or 0) == float(rhs or 0):
                        continue
                except (TypeError, ValueError):
                    pass
            if field in {"source_id", "region_id", "source_awarded_id"}:
                try:
                    if int(lhs or 0) == int(rhs or 0):
                        continue
                except (TypeError, ValueError):
                    pass
            if _stale_guard(field):
                continue
            return False
    return True


def _factual_completeness(row: Dict[str, Any]) -> Tuple:
    """Deterministic 'most complete factual row' score (no synthetic merge)."""
    try:
        price = float(row.get("initial_price") or 0)
    except (TypeError, ValueError):
        price = 0.0
    return (
        1 if str(row.get("contract_number") or "").strip() else 0,
        1 if row.get("start_date") else 0,
        1 if row.get("end_date") else 0,
        1 if price > 0 else 0,
        1 if str(row.get("auction_name") or "").strip() else 0,
        1 if str(row.get("okpd_code") or "").strip() else 0,
        1 if (row.get("customer") or row.get("source_customer_id")) else 0,
    )


def _dedupe_by_lifecycle(rows: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep highest stage per lifecycle key (TERMINAL > AWARDED > WAITING > OPEN).

    Same-stage duplicates are resolved deterministically: the most complete
    factual row wins; ties break on source_id (descending). Values are NOT
    merged across physical rows here.
    """
    rank = {
        SourceStage.OPEN: 1,
        SourceStage.WAITING_SOURCE_OUTCOME: 2,
        SourceStage.AWARDED: 3,
        SourceStage.TERMINAL: 4,
    }
    best: Dict[Tuple, Dict[str, Any]] = {}
    for row in rows:
        ident = resolve_lifecycle_identity(
            source_table=str(row.get("source_table") or ""),
            source_id=row.get("source_id"),
            contract_number=row.get("contract_number"),
        )
        stage = stage_from_source_table(str(row.get("source_table") or ""))
        prev = best.get(ident.key())
        if prev is None:
            best[ident.key()] = row
            continue
        prev_stage = stage_from_source_table(str(prev.get("source_table") or ""))
        if rank[stage] > rank[prev_stage]:
            best[ident.key()] = row
        elif rank[stage] == rank[prev_stage]:
            if _factual_completeness(row) > _factual_completeness(prev):
                best[ident.key()] = row
            elif _factual_completeness(row) == _factual_completeness(prev) and (
                int(row.get("source_id") or 0) > int(prev.get("source_id") or 0)
            ):
                best[ident.key()] = row
    return list(best.values())


def _materialize_accepted_authority(crm_db, row, dry_run: bool) -> None:
    """WIP-34.S1: deterministic scope-authority materialisation for exactly the
    rows the gate ACCEPTED and the writer inserted as NEW cards.

    Replaces the removed mass path (30-admission-materialize.conf) for the
    selected (accepted) subset: one scope_authority row per new card, same
    structure/values and fail-closed CHECK contract as admission_gate_materialize.
    No cross-database writes; CRM DB only. Existing cards keep their authority
    and bypass this path."""
    if dry_run:
        return
    source_table = str(row.get("source_table") or "")
    source_id = row.get("source_id")
    if not source_table or source_id is None:
        return
    rows = crm_db.execute_query(
        "SELECT id FROM crm_procurements WHERE source_table = %(st)s AND source_id = %(sid)s LIMIT 1",
        {"st": source_table, "sid": int(source_id)},
    )
    if not rows:
        return
    pid = int(rows[0]["id"]) if isinstance(rows[0], dict) else int(rows[0][0])
    scope_res = classify_pre_research_scope(row.get("auction_name"), row.get("okpd_code"))
    scope_type = str(scope_res.get("procurement_scope_type") or "UNKNOWN").strip()
    scope_method = str(scope_res.get("scope_method") or "PRE_RESEARCH_SCOPE_GATE")
    lifecycle = normalize_source_lifecycle_event(
        source_table=source_table,
        crm_stage=row.get("crm_stage"),
        award_status=row.get("award_status"),
        end_date=row.get("end_date"),
    ).value
    admission_state, admission_reason = decide_admission(lifecycle, scope_type)
    scope_confidence = scope_res.get("scope_confidence", 0.9)
    scope_version = scope_res.get("scope_version", "1.1")
    crm_db.execute_update(
        """
        INSERT INTO crm_procurement_scope_authority
            (procurement_id, source_lifecycle, procurement_scope_type,
             scope_confidence, scope_method, scope_version, scope_evidence,
             scope_evaluated_at, admission_state, admission_reason,
             admission_policy_version, admission_evaluated_at, updated_at)
        VALUES (%(pid)s, %(lifecycle)s, %(scope_type)s,
                %(confidence)s, %(method)s, %(version)s,
                %(evidence)s::jsonb, now(), %(admission_state)s,
                %(admission_reason)s, %(policy)s, now(), now())
        ON CONFLICT (procurement_id) DO UPDATE SET
            source_lifecycle = EXCLUDED.source_lifecycle,
            procurement_scope_type = EXCLUDED.procurement_scope_type,
            scope_confidence = EXCLUDED.scope_confidence,
            scope_method = EXCLUDED.scope_method,
            scope_version = EXCLUDED.scope_version,
            admission_state = EXCLUDED.admission_state,
            admission_reason = EXCLUDED.admission_reason,
            admission_policy_version = EXCLUDED.admission_policy_version,
            admission_evaluated_at = EXCLUDED.admission_evaluated_at,
            updated_at = EXCLUDED.updated_at
        """,
        {
            "pid": pid,
            "lifecycle": lifecycle,
            "scope_type": scope_type,
            "confidence": scope_confidence,
            "method": scope_method,
            "version": scope_version,
            "evidence": "{\"post_research_feature_count\": \"0\"}",
            "admission_state": admission_state,
            "admission_reason": admission_reason,
            "policy": ADMISSION_POLICY_VERSION,
        },
    )


def _upsert_one(crm_db, row: Dict[str, Any], existing: Optional[Dict[str, Any]], dry_run: bool) -> str:
    """Return action: insert|update|reconcile|duplicate|error."""
    effective_start = row.get("start_date")
    effective_end = row.get("end_date")
    deadline_trust = "TRUSTED"

    is_223 = str(row.get("source_table") or "").startswith("reestr_contract_223_fz")
    if is_223:
        source_created = row.get("source_created_at")
        if isinstance(source_created, str):
            try:
                if " " in source_created:
                    source_created = datetime.strptime(source_created.split(".")[0], "%Y-%m-%d %H:%M:%S")
                else:
                    source_created = datetime.fromisoformat(source_created.replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                source_created = None
        elif isinstance(source_created, datetime):
            source_created = source_created.replace(tzinfo=None)

        is_stale_source = False
        if source_created:
            if source_created < datetime(2026, 8, 16):
                is_stale_source = True

        if is_stale_source:
            source_updated = row.get("source_updated_at")
            if isinstance(source_updated, str):
                try:
                    if " " in source_updated:
                        source_updated = datetime.strptime(source_updated.split(".")[0], "%Y-%m-%d %H:%M:%S")
                    else:
                        source_updated = datetime.fromisoformat(source_updated.replace("Z", "+00:00")).replace(tzinfo=None)
                except Exception:
                    source_updated = None
            elif isinstance(source_updated, datetime):
                source_updated = source_updated.replace(tzinfo=None)

            is_repaired = False
            if source_updated and source_updated >= datetime(2026, 8, 16):
                is_repaired = True

            if is_repaired:
                effective_end = row.get("end_date")
                deadline_trust = "RECOVERED"
            else:
                effective_end = None
                deadline_trust = "UNRECOVERABLE_LEGACY"

    stage = stage_from_source_table(str(row.get("source_table") or ""))
    crm_stage, award_status = _crm_stage_for(str(row.get("source_table") or ""), effective_end, stage)
    cn = normalize_contract_number(row.get("contract_number")) or ""

    # Do not downgrade an existing, more complete factual projection to a less
    # complete physical copy of the same stable identity (duplicate MAIN rows).
    if existing is not None:
        prev_view = {
            "contract_number": existing.get("contract_number"),
            "start_date": existing.get("start_date"),
            "end_date": existing.get("end_date"),
            "initial_price": existing.get("initial_price"),
            "auction_name": existing.get("auction_name"),
            "okpd_code": existing.get("okpd_code"),
            "customer": existing.get("customer"),
            "source_id": existing.get("source_id"),
        }
        same_stage = stage_from_source_table(
            str(existing.get("source_table") or "")
        ) == stage
        if same_stage and _factual_completeness(row) <= _factual_completeness(prev_view):
            # Same-stage duplicate: keep whichever the DB already holds
            # (deterministic; prevents sync/backfill ping-pong).
            return "skipped_less_complete"
    title = (str(row.get("auction_name")).strip() if row.get("auction_name") is not None else "") or ""
    okpd_code = row.get("okpd_code")
    if okpd_code is not None:
        okpd_code = str(okpd_code).strip() or None
    okpd_name = row.get("okpd_name")
    if okpd_name is not None:
        okpd_name = str(okpd_name).strip() or None
    from src.services.procurement_identity import canonical_tender_link_for_storage

    tender_link = canonical_tender_link_for_storage(
        source_table=row.get("source_table"),
        contract_number=cn,
        tender_link=row.get("tender_link"),
    )

    if is_223 and is_stale_source and not is_repaired:
        crm_stage = "torgi"
        # Deadline is untrustworthy -> explicit unknown state, never open.
        award_status = "deadline_unknown"

    payload = {
        "source_table": row.get("source_table"),
        "source_id": int(row["source_id"]),
        "contract_number": cn or f"MISSING-{row.get('source_table')}-{row.get('source_id')}",
        "auction_name": title or "(без названия)",
        "initial_price": row.get("initial_price"),
        "final_price": row.get("final_price"),
        "customer": row.get("customer"),
        "delivery_region": row.get("delivery_region"),
        "region_id": row.get("region_id"),
        "okpd_code": okpd_code,
        "okpd_name": okpd_name,
        "start_date": effective_start,
        "end_date": effective_end,
        "delivery_start_date": row.get("delivery_start_date"),
        "delivery_end_date": row.get("delivery_end_date"),
        "tender_link": tender_link,
        "source_updated_at": row.get("source_updated_at"),
        "crm_stage": crm_stage,
        "award_status": award_status,
        "ai_assessment_status": "UNASSESSED",
        "winner_name": row.get("winner_name"),
        "winner_inn": row.get("winner_inn"),
        "final_contract_price": row.get("final_price") if stage == SourceStage.AWARDED else None,
        "deadline_trust": deadline_trust,
    }
    if stage == SourceStage.AWARDED:
        payload["source_awarded_table"] = row.get("source_table")
        payload["source_awarded_id"] = int(row["source_id"])

    # Defect-2 fix: detect a real change before touching the row. An existing
    # card whose writable fields are all equal to the source-projected payload
    # must NOT be re-written (no UPDATE, no crm_updated_at bump). This prevents
    # mass technical-ballast UPSERTs and keeps crm_updated_at stable.
    if existing is not None and _row_unchanged(existing, payload):
        return "unchanged"

    if dry_run:
        if existing is None:
            return "insert"
        old_stage = existing.get("crm_stage")
        if old_stage != crm_stage or existing.get("source_table") != payload["source_table"]:
            return "reconcile"
        return "update"

    try:
        if existing is None:
            crm_db.execute_update(
                """
                INSERT INTO crm_procurements (
                    source_table, source_id, contract_number, auction_name,
                    initial_price, final_price, customer, delivery_region, region_id,
                    okpd_code, okpd_name,
                    start_date, end_date, delivery_start_date, delivery_end_date,
                    tender_link, source_updated_at,
                    crm_stage, award_status, qualification_state, ai_assessment_status,
                    source_awarded_table, source_awarded_id,
                    winner_name, winner_inn, final_contract_price,
                    deadline_trust
                ) VALUES (
                    %(source_table)s, %(source_id)s, %(contract_number)s, %(auction_name)s,
                    %(initial_price)s, %(final_price)s, %(customer)s, %(delivery_region)s, %(region_id)s,
                    %(okpd_code)s, %(okpd_name)s,
                    %(start_date)s, %(end_date)s, %(delivery_start_date)s, %(delivery_end_date)s,
                    %(tender_link)s, %(source_updated_at)s,
                    %(crm_stage)s, %(award_status)s, 'unassessed', %(ai_assessment_status)s,
                    %(source_awarded_table)s, %(source_awarded_id)s,
                    %(winner_name)s, %(winner_inn)s, %(final_contract_price)s,
                    %(deadline_trust)s
                )
                """,
                {
                    **payload,
                    "source_awarded_table": payload.get("source_awarded_table"),
                    "source_awarded_id": payload.get("source_awarded_id"),
                },
            )
            return "insert"

        old_stage = existing.get("crm_stage")
        crm_db.execute_update(
            """
            UPDATE crm_procurements SET
                source_table = %(source_table)s,
                source_id = %(source_id)s,
                contract_number = CASE
                    WHEN btrim(coalesce(contract_number,'')) = '' THEN %(contract_number)s
                    ELSE contract_number
                END,
                auction_name = COALESCE(NULLIF(%(auction_name)s,''), auction_name),
                initial_price = COALESCE(%(initial_price)s, initial_price),
                final_price = COALESCE(%(final_price)s, final_price),
                customer = COALESCE(%(customer)s, customer),
                delivery_region = COALESCE(%(delivery_region)s, delivery_region),
                region_id = COALESCE(%(region_id)s, region_id),
                okpd_code = COALESCE(%(okpd_code)s, okpd_code),
                okpd_name = COALESCE(%(okpd_name)s, okpd_name),
                start_date = COALESCE(%(start_date)s, start_date),
                end_date = CASE
                    WHEN %(source_updated_at)s IS NOT NULL
                         AND source_updated_at IS NOT NULL
                         AND %(source_updated_at)s < source_updated_at THEN end_date
                    ELSE %(end_date)s
                END,
                delivery_start_date = COALESCE(%(delivery_start_date)s, delivery_start_date),
                delivery_end_date = COALESCE(%(delivery_end_date)s, delivery_end_date),
                tender_link = COALESCE(%(tender_link)s, tender_link),
                source_updated_at = COALESCE(%(source_updated_at)s, source_updated_at),
                winner_name = COALESCE(%(winner_name)s, winner_name),
                winner_inn = COALESCE(%(winner_inn)s, winner_inn),
                final_contract_price = COALESCE(%(final_contract_price)s, final_contract_price),
                crm_stage = CASE
                    WHEN crm_stage = 'manual_hold' THEN crm_stage
                    -- never downgrade a physically awarded lifecycle row
                    WHEN crm_stage = 'razygranye' AND %(crm_stage)s <> 'razygranye' THEN crm_stage
                    -- never apply lifecycle from a stale/older source row
                    WHEN %(source_updated_at)s IS NOT NULL
                         AND source_updated_at IS NOT NULL
                         AND %(source_updated_at)s < source_updated_at THEN crm_stage
                    ELSE %(crm_stage)s
                END,
                award_status = CASE
                    WHEN crm_stage = 'manual_hold' THEN award_status
                    WHEN crm_stage = 'razygranye' AND %(crm_stage)s <> 'razygranye' THEN award_status
                    WHEN %(source_updated_at)s IS NOT NULL
                         AND source_updated_at IS NOT NULL
                         AND %(source_updated_at)s < source_updated_at THEN award_status
                    ELSE %(award_status)s
                END,
                source_awarded_table = COALESCE(%(source_awarded_table)s, source_awarded_table),
                source_awarded_id = COALESCE(%(source_awarded_id)s, source_awarded_id),
                deadline_trust = %(deadline_trust)s,
                crm_updated_at = now()
            WHERE id = %(id)s
            """,
            {
                **payload,
                "id": int(existing["id"]),
                "source_awarded_table": payload.get("source_awarded_table"),
                "source_awarded_id": payload.get("source_awarded_id"),
            },
        )
        if old_stage != crm_stage or existing.get("source_table") != payload["source_table"]:
            return "reconcile"
        return "update"
    except Exception as exc:
        msg = str(exc).lower()
        if "unique" in msg or "duplicate" in msg:
            return "duplicate"
        logger.exception("projection upsert failed: %s", exc)
        return "error"


def _run_v3_projection_sync_body(
    tender_db,
    crm_db,
    *,
    dry_run: bool = False,
    awarded_watermark: Optional[datetime] = None,
    open_watermark: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Inner V3 projection pass (no job bookkeeping). S7 read-only."""
    assert PRODUCTION_PROJECTION_WRITER == "V3"
    assert LEGACY_SYNC_ALL_PROCESSED_PRODUCTION_PATH is False
    run_started = datetime.now(timezone.utc)
    wm = awarded_watermark or datetime.now(timezone.utc)
    before = _crm_scalar(crm_db, "SELECT count(*) FROM crm_procurements")
    retention_as_of = _crm_current_date(crm_db)

    raw_rows, result = _pull_source_rows(
        tender_db, crm_db, awarded_watermark=wm, open_watermark=open_watermark
    )
    result.dry_run = dry_run
    result.s13_crm_before = before
    crm_index = _build_crm_index(crm_db)

    # WIP-34.S1: canonical materialisation evidence loaded read-only once per
    # cycle. OKPD priors come from S13 crm_category_okpd_priors (active only);
    # S7 canonical document links are resolved per new row before the gate.
    okpd_priors = []
    try:
        okpd_priors = load_okpd_priors_from_db(crm_db) or []
    except Exception as exc:  # noqa: BLE001
        logger.warning("WIP-34.S1 okpd priors load failed, gate will fail closed: %s", exc)
        okpd_priors = []

    def _prior_evidence(row):
        return match_okpd_priors(str(row.get("okpd_code") or ""), okpd_priors)

    def _document_evidence(row):
        try:
            return resolve_document_links(
                source_table=str(row.get("source_table") or ""),
                source_id=row.get("source_id"),
                contract_number=row.get("contract_number"),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("WIP-34.S1 document link resolve failed, fail closed: %s", exc)
            return {}


    # Admission + lifecycle unique set
    eligible: List[Dict[str, Any]] = []
    lifecycle_keys: set = set()
    for row in raw_rows:
        ident = resolve_lifecycle_identity(
            source_table=str(row.get("source_table") or ""),
            source_id=row.get("source_id"),
            contract_number=row.get("contract_number"),
        )
        existing = _find_existing_indexed(crm_index, ident)
        decision = admit_source_row(
            source_table=str(row.get("source_table") or ""),
            source_id=row.get("source_id"),
            contract_number=row.get("contract_number"),
            auction_name=row.get("auction_name"),
            source_updated_at=row.get("source_updated_at"),
            awarded_watermark=wm,
            crm_has_lifecycle_identity=existing is not None,
            enabled=True,  # production writer always enabled
        )
        if not decision.admit:
            if decision.reason == NotProjectedReason.FULL_AWARDED_HISTORY_EXCLUDED:
                result.full_awarded_ignored += 1
            continue
        pre_admitted, pre_reason, retention = _pre_admit_new_card(
            row, existing, as_of_date=retention_as_of
        )
        retention_counter = {
            RetentionDecision.KEEP_VISIBLE: "retention_keep_visible",
            RetentionDecision.KEEP_HIDDEN_GRACE: "retention_keep_hidden_grace",
            RetentionDecision.KEEP_EXECUTION_IN_FUTURE: "retention_keep_execution_future",
            RetentionDecision.REMOVE_DIRECT_AFTER_END: "retention_remove_direct",
            RetentionDecision.REMOVE_OBJECT_NO_AWARD_AFTER_35D: "retention_remove_object_grace_expired",
            RetentionDecision.REMOVE_COMPLETED: "retention_remove_completed",
            RetentionDecision.REMOVE_EXECUTION_DATE_PASSED: "retention_remove_execution_expired",
            RetentionDecision.AMBIGUOUS: "retention_ambiguous",
        }[retention.decision]
        setattr(result, retention_counter, getattr(result, retention_counter) + 1)
        if retention.decision == RetentionDecision.AMBIGUOUS:
            if existing is not None:
                result.ambiguous_cards_preserved = True
            else:
                result.pre_admission_skipped += 1
                result.pre_admission_skip_reasons[pre_reason] = (
                    result.pre_admission_skip_reasons.get(pre_reason, 0) + 1
                )
            continue
        if not retention.should_remain:
            continue
        if not pre_admitted:
            result.pre_admission_skipped += 1
            result.pre_admission_skip_reasons[pre_reason] = result.pre_admission_skip_reasons.get(pre_reason, 0) + 1
            continue
        gate = resolve_gate_decision(
            row,
            as_of=retention_as_of,
            prior_evidence_fn=_prior_evidence,
            document_evidence_fn=_document_evidence,
        )
        gate_action = gate.status
        result.gate_decisions.setdefault(gate_action, 0)
        result.gate_decisions[gate_action] += 1
        if gate_action == ACCEPTED:
            result.gate_accepted += 1
        elif gate_action == REVIEW:
            result.gate_review += 1
        elif gate_action == WAITING:
            result.gate_waiting += 1
        elif gate_action == REJECTED:
            result.gate_rejected += 1
        if gate_action != ACCEPTED:
            if existing is not None:
                # Preserve an existing user/commercial card exactly as-is; it
                # is not deleted and not re-written through the gate.
                result.keep_cards_allowed = True
            elif gate.recheck_eligible:
                # WIP-34.S1-F defect-3: persist a compact REVIEW/WAITING
                # candidate (no full CRM card) so a later run can re-check
                # it even when the S7 source_updated_at did not change and
                # the incremental watermark skipped the row.
                try:
                    persist_review_candidate(
                        crm_db,
                        source_table=str(row.get("source_table") or ""),
                        source_id=int(row["source_id"]),
                        contract_number=row.get("contract_number"),
                        source_updated_at=row.get("source_updated_at"),
                        gate_status=gate_action,
                        gate_reason=gate.reason,
                        recheck_eligible=gate.recheck_eligible,
                        evidence_meta=dict(gate.meta or {}),
                        admission_state=gate.admission_state,
                        admission_reason=gate.admission_reason,
                        scope_type=gate.scope_type,
                        lifecycle_mode=gate.lifecycle_mode,
                    )
                    result.review_candidates_persisted += 1
                except Exception as exc:  # noqa: BLE001
                    logger.warning(
                        "WIP-34.S1 review candidate persist failed, skipped: %s", exc
                    )
            result.gate_skipped.append(
                {
                    "status": gate_action,
                    "reason": gate.reason,
                    "source_table": row.get("source_table"),
                    "source_id": row.get("source_id"),
                    "contract_number": row.get("contract_number"),
                    "admission_state": gate.admission_state,
                    "admission_reason": gate.admission_reason,
                    "scope_type": gate.scope_type,
                    "lifecycle_mode": gate.lifecycle_mode,
                }
            )
            continue
        result.keep_cards_allowed = True
        eligible.append(row)
        lifecycle_keys.add(ident.key())

    deduped = _dedupe_by_lifecycle(eligible)
    result.v3_eligible_unique = len(deduped)
    result.duplicates_suppressed += max(0, len(eligible) - len(deduped))

    touched_ids: set = set()
    for row in deduped:
        ident = resolve_lifecycle_identity(
            source_table=str(row.get("source_table") or ""),
            source_id=row.get("source_id"),
            contract_number=row.get("contract_number"),
        )
        existing = _find_existing_indexed(crm_index, ident)
        action = _upsert_one(crm_db, row, existing, dry_run=dry_run)
        if existing is not None:
            touched_ids.add(int(existing["id"]))
        if action == "insert":
            result.to_insert += 1
            if not dry_run:
                result.inserted += 1
                _materialize_accepted_authority(crm_db, row, dry_run=dry_run)
                # keep index coherent for later rows in same run
                new_row = {
                    "id": -1,
                    "source_table": row.get("source_table"),
                    "source_id": row.get("source_id"),
                    "contract_number": normalize_contract_number(row.get("contract_number")),
                    "crm_stage": _crm_stage_for(str(row.get("source_table") or ""), row.get("end_date"))[0],
                }
                if new_row["contract_number"]:
                    crm_index["by_stable"][ident.key()] = new_row
                if row.get("source_id") is not None:
                    crm_index["by_prov"][(str(row.get("source_table")), int(row["source_id"]))] = new_row
        elif action == "update":
            result.to_update += 1
            if not dry_run:
                result.updated += 1
        elif action == "reconcile":
            result.to_reconcile += 1
            if not dry_run:
                result.stage_reconciled += 1
                result.updated += 1
                if existing is not None:
                    existing["source_table"] = row.get("source_table")
                    existing["source_id"] = row.get("source_id")
                    existing["crm_stage"] = _crm_stage_for(
                        str(row.get("source_table") or ""),
                        row.get("end_date"),
                    )[0]
        elif action == "unchanged":
            # Defect-2: same fields -> no write, no crm_updated_at bump.
            result.to_unchanged += 1
        elif action == "duplicate":
            result.duplicates_suppressed += 1
        elif action == "error":
            result.errors += 1

    # WIP-34.S1-F defect-3: bounded, durable re-check of persisted REVIEW
    # candidates.  This is independent of the S7 source watermark: candidates are
    # scheduled by their own next_check_at/backoff and re-fetched by S7 identity.
    # No full CRM card is created for a REVIEW decision; only a later ACCEPTED
    # result, passed through the normal admission + retention path, may insert.
    #
    # R2 constraints:
    #  - Schema is created only by the explicit migration; a missing table must
    #    fail visibly, never silently disable REVIEW persistence.
    #  - dry_run is strictly read-only here: no candidate persistence, claiming,
    #    promotion, deletion or scheduling writes happen.
    #  - A transient S7 query failure is NOT row absence: it must neither drop
    #    the candidate nor reset its audit history (its lease is just released).
    try:
        if dry_run:
            # Strict read-only dry-run: REVIEW re-check is a no-op. No writes to
            # crm_procurements, crm_v3_review_candidates or authority tables.
            batch = []
        else:
            batch = claim_review_batch(crm_db, limit=REVIEW_CANDIDATE_BATCH_LIMIT)
    except Exception as exc:  # noqa: BLE001
        logger.error("WIP-34.S1 review candidate claim failed "
                     "(missing schema must fail visibly, not disable REVIEW): %s", exc)
        raise
    else:
        for candidate in batch:
            cand_id = int(candidate["id"])
            source_table = str(candidate.get("source_table") or "")
            source_id = candidate.get("source_id")
            if source_id is None:
                continue
            try:
                result.review_candidates_rechecked += 1
                fresh = None
                try:
                    fresh = _fetch_source_row_by_identity(tender_db, source_table, int(source_id))
                except Exception as exc:  # noqa: BLE001
                    # Transient S7 read failure is NOT absence: never drop the
                    # candidate or reset its audit history. The finally block
                    # releases the lease so the candidate is retried once
                    # scheduling allows it.
                    logger.warning(
                        "WIP-34.S1 review candidate S7 refresh failed, keeping candidate: %s", exc
                    )
                    continue
                if fresh is None:
                    # Confirmed absence: the S7 row no longer exists -> drop the
                    # candidate (receipt chain closed). This is only reached when
                    # the read itself succeeded and returned no row.
                    try:
                        from src.services.commercial_routing_v3.review_candidate_store import (
                            drop_review_candidate,
                        )
                        drop_review_candidate(crm_db, cand_id)
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("WIP-34.S1 review candidate drop failed: %s", exc)
                    continue
                # Normal admission + retention re-run (promote only if fully admitted).
                refresh_ident = resolve_lifecycle_identity(
                    source_table=source_table,
                    source_id=source_id,
                    contract_number=fresh.get("contract_number"),
                )
                refresh_existing = _find_existing_indexed(crm_index, refresh_ident)
                try:
                    refresh_admit = admit_source_row(
                        source_table=source_table,
                        source_id=source_id,
                        contract_number=fresh.get("contract_number"),
                        auction_name=fresh.get("auction_name"),
                        source_updated_at=fresh.get("source_updated_at"),
                        awarded_watermark=wm,
                        crm_has_lifecycle_identity=refresh_existing is not None,
                        enabled=True,
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.warning("WIP-34.S1 review candidate admission failed: %s", exc)
                    continue
                if not refresh_admit.admit:
                    try:
                        record_review_check(
                            crm_db, cand_id, result="REVIEW",
                            attempt_count=int(candidate.get("attempt_count") or 0),
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("WIP-34.S1 review candidate check record failed: %s", exc)
                    continue
                try:
                    refresh_pre, _pre_reason, refresh_retention = _pre_admit_new_card(
                        fresh, refresh_existing, as_of_date=retention_as_of
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.warning("WIP-34.S1 review candidate retention failed: %s", exc)
                    continue
                if (
                    refresh_existing is None
                    and (
                        not refresh_pre
                        or refresh_retention.decision == RetentionDecision.AMBIGUOUS
                        or not refresh_retention.should_remain
                    )
                ):
                    # Not admitted -> keep as REVIEW with backoff (never a card).
                    try:
                        record_review_check(
                            crm_db, cand_id, result="REVIEW",
                            attempt_count=int(candidate.get("attempt_count") or 0),
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("WIP-34.S1 review candidate check record failed: %s", exc)
                    continue
                refresh_gate = resolve_gate_decision(
                    fresh,
                    as_of=retention_as_of,
                    prior_evidence_fn=_prior_evidence,
                    document_evidence_fn=_document_evidence,
                )
                if refresh_gate.status != ACCEPTED:
                    # Repeated REVIEW / WAITING / REJECTED: stay REVIEW (or
                    # terminal REJECTED), never materialise a CRM card; backoff
                    # prevents starvation. finally releases the lease.
                    try:
                        record_review_check(
                            crm_db, cand_id, result=refresh_gate.status,
                            attempt_count=int(candidate.get("attempt_count") or 0),
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("WIP-34.S1 review candidate check record failed: %s", exc)
                    continue
                action = _upsert_one(crm_db, fresh, refresh_existing, dry_run=dry_run)
                if action in {"insert", "update", "reconcile"}:
                    if action == "insert":
                        result.to_insert += 1
                        if not dry_run:
                            result.inserted += 1
                            _materialize_accepted_authority(crm_db, fresh, dry_run=dry_run)
                            # keep index coherent for later candidates in same run
                            new_row = {
                                "id": -1,
                                "source_table": source_table,
                                "source_id": source_id,
                                "contract_number": normalize_contract_number(
                                    fresh.get("contract_number")
                                ),
                                "crm_stage": _crm_stage_for(
                                    source_table, fresh.get("end_date")
                                )[0],
                            }
                            crm_index["by_prov"][(source_table, int(source_id))] = new_row
                            if new_row["contract_number"]:
                                crm_index["by_stable"][refresh_ident.key()] = new_row
                    elif action == "update":
                        result.to_update += 1
                        if not dry_run:
                            result.updated += 1
                    elif action == "reconcile":
                        result.to_reconcile += 1
                        if not dry_run:
                            result.stage_reconciled += 1
                            result.updated += 1
                    result.review_candidates_promoted += 1
                    try:
                        promote_review_candidate(
                            crm_db,
                            cand_id,
                            procurement_id=int(candidate.get("procurement_id") or 0),
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("WIP-34.S1 review candidate promote mark failed: %s", exc)
                else:
                    # Duplicate / unchanged / error: keep the candidate in the pool
                    # (duplicate identity must not double-insert) but advance backoff.
                    try:
                        record_review_check(
                            crm_db, cand_id, result="REVIEW",
                            attempt_count=int(candidate.get("attempt_count") or 0),
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("WIP-34.S1 review candidate check record failed: %s", exc)
            finally:
                try:
                    release_review_candidate(crm_db, cand_id)
                except Exception as rel_exc:  # noqa: BLE001
                    logger.warning("WIP-34.S1 review candidate lease release failed: %s", rel_exc)

    # Legacy preserve: existing CRM rows not matched by this projection pass
    after_plan_touched = result.to_insert + result.to_update + result.to_reconcile
    result.to_preserve_legacy = max(0, before - (result.to_update + result.to_reconcile))
    result.legacy_preserved = result.to_preserve_legacy

    if dry_run:
        result.s13_crm_after = before
    else:
        result.s13_crm_after = _crm_scalar(crm_db, "SELECT count(*) FROM crm_procurements")

    result.pending_routing_count = _crm_scalar(
        crm_db,
        """
        SELECT count(*) FROM crm_procurements
        WHERE coalesce(ai_assessment_status,'UNASSESSED') IN ('UNASSESSED','RUNNING','')
        """,
    )
    result.details = {
        "retention_as_of_date": retention_as_of.isoformat(),
        "awarded_watermark": wm.isoformat(),
        "eligible_raw": len(eligible),
        "open_pull_incremental": open_watermark is not None,
        "open_watermark": open_watermark.isoformat() if open_watermark is not None else None,
        "OPEN_REQUIRES_DOCS_PROCESSED": OPEN_REQUIRES_DOCS_PROCESSED,
        "OPEN_REQUIRES_USER_OKPD": OPEN_REQUIRES_USER_OKPD,
        "FULL_AWARDED_HISTORY_IMPORTED": FULL_AWARDED_HISTORY_IMPORTED,
        "after_plan_touched": after_plan_touched,
        "gate_skipped": result.gate_skipped,
    }
    # Bounded temporal re-derivation: no S7 read, physical 'torgi' rows only.
    local = _rederive_local_lifecycle(crm_db, dry_run)
    result.local_expired = local["expired"]
    result.local_deadline_unknown = local["deadline_unknown"]
    if not dry_run:
        result.s13_crm_after = _crm_scalar(crm_db, "SELECT count(*) FROM crm_procurements")
    result.runtime_seconds = round((datetime.now(timezone.utc) - run_started).total_seconds(), 2)
    result.write_actions = 0 if dry_run else result.inserted + result.updated
    logger.info("V3 projection sync result: %s", result.as_dict())
    return result.as_dict()


def run_v3_projection_sync(
    tender_db,
    crm_db,
    *,
    dry_run: bool = False,
    awarded_watermark: Optional[datetime] = None,
    open_watermark: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Production V3 projection sync entrypoint with lifecycle bookkeeping.

    S7 read-only; S13 writes when dry_run=False. The awarded reconciliation and
    the bounded local temporal pass run every cycle; the open source pull is
    incremental via the watermark of the previous successful cycle.
    """
    started = datetime.now(timezone.utc)

    running = crm_db.execute_query(
        "SELECT id FROM crm_sync_jobs WHERE job_type = %s AND status = 'running' "
        "AND started_at > %s LIMIT 1",
        (V3_SYNC_JOB_TYPE, started - RUNNING_SYNC_STALE_AFTER),
    )
    if running:
        logger.warning("run_v3_projection_sync: previous run still running; skipping cycle")
        return ProjectionSyncResult(dry_run=dry_run, skipped_lock=1).as_dict()

    job_id = None if dry_run else _start_sync_job(crm_db, started)
    if open_watermark is None:
        open_watermark = _resolve_open_watermark(crm_db, started)

    try:
        payload = _run_v3_projection_sync_body(
            tender_db,
            crm_db,
            dry_run=dry_run,
            awarded_watermark=awarded_watermark,
            open_watermark=open_watermark,
        )
    except Exception as exc:  # noqa: BLE001
        _finish_sync_job(crm_db, job_id, {}, error=str(exc))
        raise

    _finish_sync_job(crm_db, job_id, payload)
    return payload


