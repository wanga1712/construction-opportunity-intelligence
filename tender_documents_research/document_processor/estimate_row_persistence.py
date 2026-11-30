"""Persistence for category-neutral universal estimate rows."""
from __future__ import annotations

import hashlib
import logging
from typing import Any, Iterable

from psycopg2.extras import Json

from .universal_estimate_rows import EXTRACTOR_VERSION, EstimateRow

logger = logging.getLogger(__name__)


def _fingerprint(row: EstimateRow, source_identity: str) -> str:
    payload = "|".join(
        str(value or "")
        for value in (
            row.procurement_id,
            source_identity,
            row.sheet_or_page,
            row.row_ref,
            row.name_normalized,
            row.quantity_raw,
            row.unit_raw,
            row.unit_price_raw,
            row.total_raw,
            row.source_quote,
        )
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _source_identity_candidates(row: EstimateRow, source_identity: str) -> list[str]:
    """Try canonical identity first, then the unchanged legacy name identity."""
    identities = [source_identity]
    if row.source_document_id is not None and row.document_name:
        legacy_identity = f"name:{row.document_name}"
        if legacy_identity not in identities:
            identities.append(legacy_identity)
    return identities


def _find_unstable_source_candidate(
    cur: Any, row: EstimateRow, identities: list[str]
) -> int | None:
    """Block a value-sensitive insert if a weak source/name scope already exists."""
    candidates: set[int] = set()
    for identity in identities:
        clauses = ["procurement_id = %s", "source_identity = %s"]
        params: list[Any] = [row.procurement_id, identity]
        if row.document_name:
            clauses.append("document_name = %s")
            params.append(row.document_name)
        if row.sheet_or_page:
            clauses.append("sheet_or_page = %s")
            params.append(row.sheet_or_page)
        if row.name_normalized or row.name_raw:
            name_clauses = []
            if row.name_normalized:
                name_clauses.append("name_normalized = %s")
                params.append(row.name_normalized)
            if row.name_raw and row.name_raw.strip():
                name_clauses.append("btrim(name_raw) = %s")
                params.append(row.name_raw.strip())
            clauses.append("(" + " OR ".join(name_clauses) + ")")
        cur.execute(
            "SELECT id FROM structured_estimate_rows WHERE "
            + " AND ".join(clauses)
            + " ORDER BY id LIMIT 2",
            tuple(params),
        )
        candidates.update(int(match[0]) for match in (cur.fetchall() or []))
    if candidates:
        logger.warning(
            "Skipping estimate row without stable coordinate procurement=%s identities=%s candidates=%s",
            row.procurement_id, identities, sorted(candidates),
        )
        return -1
    return None


def _find_source_row(cur: Any, row: EstimateRow, source_identity: str) -> int | None:
    """Find a row by stable coordinate, checking canonical and legacy identity."""
    identities = _source_identity_candidates(row, source_identity)
    if not row.row_ref or not row.name_normalized or not row.document_name:
        return _find_unstable_source_candidate(cur, row, identities)

    candidate_ids: set[int] = set()
    for identity in identities:
        cur.execute(
            """
            SELECT id, name_normalized FROM structured_estimate_rows
             WHERE procurement_id = %s
               AND source_identity = %s
               AND document_name IS NOT DISTINCT FROM %s
               AND sheet_or_page IS NOT DISTINCT FROM %s
               AND row_ref = %s
             ORDER BY id LIMIT 2
            """,
            (
                row.procurement_id, identity, row.document_name,
                row.sheet_or_page, row.row_ref,
            ),
        )
        matches = cur.fetchall() or []
        if len(matches) > 1:
            logger.warning(
                "Skipping ambiguous estimate-row coordinate procurement=%s identity=%s member=%s page=%s ref=%s",
                row.procurement_id, identity, row.document_name,
                row.sheet_or_page, row.row_ref,
            )
            return -1
        if matches:
            row_id, existing_name = matches[0]
            if existing_name != row.name_normalized:
                logger.warning(
                    "Skipping coordinate/name mismatch procurement=%s identity=%s ref=%s old_name=%s new_name=%s",
                    row.procurement_id, identity, row.row_ref,
                    str(existing_name)[:120], row.name_normalized[:120],
                )
                return -1
            candidate_ids.add(int(row_id))

    if len(candidate_ids) > 1:
        logger.warning(
            "Skipping conflicting doc/legacy identity matches procurement=%s identities=%s candidates=%s",
            row.procurement_id, identities, sorted(candidate_ids),
        )
        return -1
    if candidate_ids:
        return next(iter(candidate_ids))

    # Same row tuple under a renamed archive member is ambiguous, not a new row.
    member_collisions: set[int] = set()
    for identity in identities:
        cur.execute(
            """
            SELECT id FROM structured_estimate_rows
             WHERE procurement_id = %s AND source_identity = %s
               AND sheet_or_page IS NOT DISTINCT FROM %s
               AND row_ref = %s AND name_normalized = %s
             ORDER BY id LIMIT 2
            """,
            (
                row.procurement_id, identity, row.sheet_or_page,
                row.row_ref, row.name_normalized,
            ),
        )
        member_collisions.update(int(match[0]) for match in (cur.fetchall() or []))
    if member_collisions:
        logger.warning(
            "Skipping estimate-row member identity collision procurement=%s identities=%s candidates=%s",
            row.procurement_id, identities, sorted(member_collisions),
        )
        return -1

    # Older XLSX readers occasionally shifted row_ref by one. Use the name
    # fallback only when it resolves uniquely across both identity candidates.
    name_matches: set[int] = set()
    if row.source_document_id is not None and row.name_raw.strip():
        for identity in identities:
            cur.execute(
                """
                SELECT id FROM structured_estimate_rows
                 WHERE procurement_id = %s AND source_identity = %s
                   AND document_name IS NOT DISTINCT FROM %s
                   AND sheet_or_page IS NOT DISTINCT FROM %s
                   AND btrim(name_raw) = %s
                 ORDER BY id LIMIT 2
                """,
                (
                    row.procurement_id, identity, row.document_name,
                    row.sheet_or_page, row.name_raw.strip(),
                ),
            )
            name_matches.update(int(match[0]) for match in (cur.fetchall() or []))
        if len(name_matches) > 1:
            logger.warning(
                "Skipping ambiguous estimate-row name fallback procurement=%s identities=%s candidates=%s",
                row.procurement_id, identities, sorted(name_matches),
            )
            return -1
        if name_matches:
            return next(iter(name_matches))
    return None


def _update_source_row(cur: Any, row_id: int, row: EstimateRow) -> None:
    """Fill missing fields via COALESCE; retain conflicting non-NULL values.

    This path intentionally does not resolve data conflicts or rewrite source
    identity/document ID/fingerprint. Conflicting-value repair needs a separate
    reviewed policy.
    """
    cur.execute(
        """
        UPDATE structured_estimate_rows SET
            document_name = %s, sheet_or_page = %s, row_ref = %s,
            name_raw = %s, name_normalized = %s,
            quantity_raw = COALESCE(quantity_raw, %s),
            quantity_value = COALESCE(quantity_value, %s),
            unit_raw = COALESCE(unit_raw, %s),
            unit_normalized = COALESCE(unit_normalized, %s),
            unit_price_raw = COALESCE(unit_price_raw, %s),
            unit_price_value = COALESCE(unit_price_value, %s),
            total_raw = COALESCE(total_raw, %s),
            total_value = COALESCE(total_value, %s),
            source_quote = COALESCE(source_quote, NULLIF(%s, '')),
            section_code = COALESCE(section_code, %s),
            section_name = COALESCE(section_name, %s),
            section_total_value = COALESCE(section_total_value, %s),
            section_total_raw = COALESCE(section_total_raw, %s),
            section_total_source = COALESCE(section_total_source, %s),
            row_kind = %s, special_work_family = %s, layout_status = %s,
            category_code = CASE WHEN %s THEN %s ELSE category_code END,
            subcategory_code = CASE WHEN %s THEN %s ELSE subcategory_code END,
            technical_attributes = %s, updated_at = NOW()
        WHERE id = %s
        """,
        (
            row.document_name, row.sheet_or_page, row.row_ref,
            row.name_raw, row.name_normalized,
            row.quantity_raw, row.quantity_value, row.unit_raw,
            row.unit_normalized, row.unit_price_raw, row.unit_price_value,
            row.total_raw, row.total_value, row.source_quote,
            row.section_code, row.section_name, row.section_total_value,
            row.section_total_raw, row.section_total_source,
            row.row_kind, row.special_work_family, row.layout_status,
            row.category_resolution_attempted, row.category_code,
            row.category_resolution_attempted, row.subcategory_code,
            Json(row.technical_attributes), row_id,
        ),
    )


def persist_estimate_rows(conn: Any, rows: Iterable[EstimateRow]) -> int:
    rows = list(rows)
    if not rows:
        return 0
    cur = conn.cursor()
    saved = 0
    for row in rows:
        source_identity = (
            f"doc:{row.source_document_id}"
            if row.source_document_id is not None
            else f"name:{row.document_name}"
        )
        existing_id = _find_source_row(cur, row, source_identity)
        if existing_id == -1:
            # Ambiguous legacy duplicates are left untouched; inserting another
            # value-sensitive fingerprint would make the duplicate set worse.
            continue
        if existing_id is not None:
            _update_source_row(cur, existing_id, row)
            row_id = existing_id
            saved += 1
            decision = row.category_decision
            if decision:
                _persist_decision(cur, row_id, decision)
            continue
        fingerprint = _fingerprint(row, source_identity)
        cur.execute(
            """
            INSERT INTO structured_estimate_rows
                (procurement_id, source_document_id, source_identity,
                 document_name, extractor_version, row_fingerprint,
                 sheet_or_page, row_ref, name_raw, name_normalized,
                 quantity_raw, quantity_value, unit_raw, unit_normalized,
                 unit_price_raw, unit_price_value, total_raw, total_value,
                 source_quote, section_code, section_name, section_total_value,
                 section_total_raw, section_total_source, row_kind,
                 special_work_family, layout_status, category_code,
                 subcategory_code, technical_attributes, created_at, updated_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                    %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(),NOW())
            ON CONFLICT (procurement_id, source_identity, row_fingerprint,
                         extractor_version)
            DO UPDATE SET
                name_raw = EXCLUDED.name_raw,
                name_normalized = EXCLUDED.name_normalized,
                quantity_raw = EXCLUDED.quantity_raw,
                quantity_value = EXCLUDED.quantity_value,
                unit_raw = EXCLUDED.unit_raw,
                unit_normalized = EXCLUDED.unit_normalized,
                unit_price_raw = EXCLUDED.unit_price_raw,
                unit_price_value = EXCLUDED.unit_price_value,
                total_raw = EXCLUDED.total_raw,
                total_value = EXCLUDED.total_value,
                source_quote = EXCLUDED.source_quote,
                section_code = EXCLUDED.section_code,
                section_name = EXCLUDED.section_name,
                section_total_value = EXCLUDED.section_total_value,
                section_total_raw = EXCLUDED.section_total_raw,
                section_total_source = EXCLUDED.section_total_source,
                row_kind = EXCLUDED.row_kind,
                special_work_family = EXCLUDED.special_work_family,
                layout_status = EXCLUDED.layout_status,
                category_code = CASE WHEN %s THEN EXCLUDED.category_code
                                     ELSE structured_estimate_rows.category_code END,
                subcategory_code = CASE WHEN %s THEN EXCLUDED.subcategory_code
                                        ELSE structured_estimate_rows.subcategory_code END,
                technical_attributes = EXCLUDED.technical_attributes,
                updated_at = NOW()
            RETURNING id
            """,
            (
                row.procurement_id, row.source_document_id, source_identity,
                row.document_name, EXTRACTOR_VERSION, fingerprint,
                row.sheet_or_page, row.row_ref, row.name_raw,
                row.name_normalized, row.quantity_raw, row.quantity_value,
                row.unit_raw, row.unit_normalized, row.unit_price_raw,
                row.unit_price_value, row.total_raw, row.total_value,
                row.source_quote, row.section_code, row.section_name,
                row.section_total_value, row.section_total_raw,
                row.section_total_source, row.row_kind,
                row.special_work_family, row.layout_status,
                row.category_code, row.subcategory_code,
                Json(row.technical_attributes),
                row.category_resolution_attempted,
                row.category_resolution_attempted,
            ),
        )
        row_id = cur.fetchone()[0]
        decision = row.category_decision
        if decision:
            _persist_decision(cur, row_id, decision)
        saved += 1
    return saved


def _persist_decision(cur: Any, row_id: int, decision: dict[str, Any]) -> None:
    cur.execute(
        """
        INSERT INTO structured_estimate_row_category_decisions
            (estimate_row_id, decision_code, category_code,
             subcategory_code, confidence, reason, evidence_quote,
             proposed_category_name, model_name, prompt_version,
             taxonomy_snapshot_hash, updated_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
        ON CONFLICT (estimate_row_id) DO UPDATE SET
            decision_code = EXCLUDED.decision_code,
            category_code = EXCLUDED.category_code,
            subcategory_code = EXCLUDED.subcategory_code,
            confidence = EXCLUDED.confidence,
            reason = EXCLUDED.reason,
            evidence_quote = EXCLUDED.evidence_quote,
            proposed_category_name = EXCLUDED.proposed_category_name,
            model_name = EXCLUDED.model_name,
            prompt_version = EXCLUDED.prompt_version,
            taxonomy_snapshot_hash = EXCLUDED.taxonomy_snapshot_hash,
            updated_at = NOW()
        """,
        (
            row_id, decision.get("decision_code"), decision.get("category_code"),
            decision.get("subcategory_code"), decision.get("confidence"),
            decision.get("reason") or "", decision.get("evidence_quote") or "",
            decision.get("proposed_category_name"), decision.get("model_name"),
            decision.get("prompt_version") or "estimate_row_rule_v1",
            decision.get("taxonomy_snapshot_hash"),
        ),
    )


def ensure_estimate_row_schema(conn: Any) -> None:
    # Schema changes belong to migrations. Even ALTER TABLE ... IF NOT EXISTS
    # takes an ACCESS EXCLUSIVE lock and stalls every worker behind a long CRM
    # read transaction. Runtime only verifies the required shape, fail-closed.
    required = {
        "procurement_id", "source_document_id", "source_identity",
        "row_fingerprint", "name_raw", "quantity_value", "unit_price_value",
        "total_value", "source_quote", "section_code", "section_name",
        "section_total_value", "section_total_raw", "section_total_source",
        "row_kind", "layout_status", "category_code", "subcategory_code",
    }
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT attname FROM pg_attribute
             WHERE attrelid=to_regclass('public.structured_estimate_rows')
               AND attnum>0 AND NOT attisdropped
            """
        )
        present = {name for (name,) in cur.fetchall()}
    missing = required - present
    if missing:
        raise RuntimeError(
            "structured_estimate_rows migration missing columns: "
            + ", ".join(sorted(missing))
        )
    with conn.cursor() as cur:
        cur.execute(
            "SELECT to_regclass('public.structured_estimate_row_category_decisions')"
        )
        if not cur.fetchone()[0]:
            raise RuntimeError(
                "estimate-row category decision migration is not applied"
            )
