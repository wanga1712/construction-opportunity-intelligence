"""Load canonical facts and WIP-7.13 exact-OKPD temporal comparisons from CRM."""
from datetime import datetime, timezone

from .runtime import build_primary_input_from_wip713
from src.services.commercial_routing_v3.source_contour import resolve_source_contour
from src.services.commercial_routing_v3.submission_window import actionable_submission_sql


def candidates(conn, procurement_id=None, recovery_procurement_ids=None):
    # Persisted pre-admission only; recovery bypasses only OPEN/deadline filters
    # and is bounded to the caller's exact reviewed manifest allowlist.
    recovery_ids = None
    if recovery_procurement_ids is not None:
        recovery_ids = sorted({int(value) for value in recovery_procurement_ids})
        if not recovery_ids or procurement_id is not None:
            raise ValueError("recovery requires a non-empty ID allowlist and no single procurement_id")
    stage_filter = (
        "AND p.id = ANY(%s::bigint[])" if recovery_ids is not None else
        "AND p.crm_stage='torgi' AND " + actionable_submission_sql(alias=chr(112)) +
        " AND (%s::bigint IS NULL OR p.id=%s)"
    )
    params = (recovery_ids,) if recovery_ids is not None else (procurement_id, procurement_id)
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT p.* FROM crm_procurements p
            JOIN crm_procurement_scope_authority a ON a.procurement_id=p.id
            WHERE a.admission_state='ELIGIBLE'
              AND a.admission_policy_version='BUSINESS_RESEARCH_ADMISSION_V2'
              AND p.source_table IN ('reestr_contract_44_fz', 'reestr_contract_223_fz')
              AND NOT coalesce(p.manual_override, FALSE)
              {stage_filter}
            ORDER BY p.id
        """, params)
        names = [c[0] for c in cur.description]
        return [dict(zip(names, r)) if not isinstance(r, dict) else dict(r) for r in cur.fetchall()]


def build_input(conn, row):
    today = datetime.now(timezone.utc).date()
    mapped = dict(row, cohort_source_table=row["source_table"],
                  cohort_source_id=row["source_id"], title=row["auction_name"])
    # Retain exact-code/positive-price/time predicates from WIP-7.13. Collapse
    # physical copies of one procurement; no future-created CRM observations.
    with conn.cursor() as cur:
        for window, predicate in (("historical", "a.end_date < %s"),
                                  ("current", "a.start_date <= %s AND a.end_date >= %s")):
            dates = (today,) if window == "historical" else (today, today)
            cur.execute("""
                WITH analogs AS (
                  SELECT DISTINCT ON (coalesce(nullif(a.contract_number,''),
                      a.source_table || ':' || a.source_id::text)) a.initial_price
                  FROM crm_procurements a
                  WHERE a.okpd_code=%s AND a.initial_price>0 AND a.id<>%s
                    AND NOT (a.source_table=%s AND a.source_id=%s)
                    AND (nullif(%s,'') IS NULL OR a.contract_number IS DISTINCT FROM %s)
                    AND a.crm_created_at::date <= %s AND """ + predicate + """
                  ORDER BY coalesce(nullif(a.contract_number,''),
                      a.source_table || ':' || a.source_id::text), a.id
                )
                SELECT count(*), percentile_cont(0.5) WITHIN GROUP (ORDER BY initial_price),
                  CASE WHEN count(*)=0 OR %s::numeric IS NULL THEN NULL
                    ELSE 100.0*count(*) FILTER(WHERE initial_price<=%s)/count(*) END
                FROM analogs
            """, (row.get("okpd_code"), row["id"], row["source_table"], row["source_id"],
                  row.get("contract_number"), row.get("contract_number"), today, *dates,
                  row.get("initial_price"), row.get("initial_price")))
            result = cur.fetchone()
            count, median, percentile = result.values() if isinstance(result, dict) else result
            mapped[window] = dict(sample_size=count, median_price=median, price_percentile=percentile)
    source = build_primary_input_from_wip713(mapped, {
        "v3_model_input": {"official_description": row.get("official_description")}})
    source["procurement"]["source_contour"] = resolve_source_contour(
        source_table=row["source_table"]).value
    for key in ("delivery_start_at", "delivery_end_at"):
        value = source["procurement"].get(key)
        source["procurement"][key] = value.isoformat() if hasattr(value, "isoformat") else value
    return source
