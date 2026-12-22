"""Automatic primary-only processing; no category or document side effects."""
import os

from .input_loader import candidates, build_input
from .projection import canonical_fingerprint, project_result
from .runtime import qualify_primary_v2
from .store import AssessmentStore


def process_candidate(row, store, input_builder, qualifier=qualify_primary_v2,
                      requalification_cycle_id=None, accepted_callback=None):
    fingerprint = canonical_fingerprint(row)
    with store.lock(row["id"]) as acquired:
        if not acquired:
            return "busy"
        if store.exists(row["id"], fingerprint, requalification_cycle_id):
            if accepted_callback is not None:
                previous = store.accepted_for_dispatch(row['id'], fingerprint, requalification_cycle_id)
                if previous is not None:
                    accepted_callback(row, *previous)
            return "cached"
        source = input_builder(row)
        assessment_id = store.reserve(row, fingerprint, source, requalification_cycle_id)
        try:
            result = qualifier(source)
        except Exception as error:
            # Keep source and reservation even for an unexpected provider error.
            result = dict(source_table=row["source_table"], source_id=row["source_id"],
                          assessed_at=source["procurement"]["assessed_at"],
                          status="RUNTIME_ERROR", validation_error=f"{type(error).__name__}: {error}")
        projection = project_result(result, row["id"])
        store.finish(assessment_id, projection, source)
        if projection["accepted"] and accepted_callback is not None:
            accepted_callback(row, assessment_id, projection)
        return "success" if projection["accepted"] else "failed"


def run_primary_batch(connection, limit=100, procurement_id=None,
                      requalification_cycle_id=None, recovery_procurement_ids=None,
                      accepted_callback=None):
    if recovery_procurement_ids is not None and requalification_cycle_id is None:
        raise ValueError("recovery allowlist requires requalification_cycle_id")
    # Fail before reservation or inference if durable transport isn't configured.
    for key in ("GONKA_OPENAI_COMPATIBLE_ENDPOINT", "GONKA_API_KEY",
                "PRIMARY_QUALIFICATION_RESULT_DIR"):
        if not os.environ.get(key):
            raise RuntimeError(f"{key} is required for DeepSeek primary processing")
    if limit < 1:
        raise ValueError("limit must be positive")
    if accepted_callback is None and os.getenv("PRIMARY_DOWNLOAD_QUEUE_ENABLED", "").strip() == "1":
        from src.services.s13_v2_queue_producer import S13V2QueueProducer
        accepted_callback = S13V2QueueProducer().enqueue_accepted_primary_download
    store = AssessmentStore(connection)
    counts = dict(success=0, failed=0, cached=0, busy=0, preparation_errors=0,
                  backend="deepseek_v2", queue_produced=0)
    errors = []
    if accepted_callback is not None:
        dispatch = accepted_callback
        def counted_dispatch(row, assessment_id, projection):
            outcome = dispatch(row, assessment_id, projection)
            if isinstance(outcome, dict) and outcome.get('action') == 'inserted':
                counts['queue_produced'] += 1
            return outcome
        accepted_callback = counted_dispatch
    for row in candidates(connection, procurement_id, recovery_procurement_ids):
        if counts["success"] + counts["failed"] + counts["preparation_errors"] >= limit:
            break
        try:
            outcome = process_candidate(
                row, store, lambda r: build_input(connection, r),
                requalification_cycle_id=requalification_cycle_id,
                accepted_callback=accepted_callback)
            counts[outcome] += 1
        except Exception as error:
            connection.rollback()
            counts["preparation_errors"] += 1
            errors.append(dict(procurement_id=row["id"], error=f"{type(error).__name__}: {error}"))
    return dict(counts, errors=errors)
