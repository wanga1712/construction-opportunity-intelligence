"""
document_processor/backends/queue_repository.py

Defines the QueueRepository interface and its implementations:
- LegacyQueueRepository (tender_monitor, S7)
- S13V2QueueRepository (document_intelligence, S13)
"""
import abc
import hashlib
import json
import os
import re
import uuid
from typing import Any, Dict, List, Optional, Sequence
import psycopg2
import psycopg2.extras
from database_work.database_connection import DatabaseManager

PIPELINE_S13V2 = "S13_V2"
PIPELINE_DOWNLOAD_ONLY = "S13_V2_DOWNLOAD_ONLY"

# ADMISSION-GATE (BUSINESS_RESEARCH_ADMISSION_V2): claim is the last fail-closed
# defense. A row is claimable only when the queue row carries a current ELIGIBLE
# admission decision (stamped by the producer / reconciliation). Missing, stale
# or non-ELIGIBLE metadata => row is never claimed, regardless of lane/band/GOLD.
ADMISSION_POLICY_VERSION = "BUSINESS_RESEARCH_ADMISSION_V2"
_ADMISSION_FILTER = (
    " AND q.category_context IS NOT NULL"
    " AND q.category_context->>'admission_state' = 'ELIGIBLE'"
    " AND q.category_context->>'admission_policy_version' = '"
    + ADMISSION_POLICY_VERSION
    + "'"
)

class QueueRepository(abc.ABC):
    @abc.abstractmethod
    def claim_batch(self, worker_id: int, batch_size: int, force_contract: Optional[str] = None, force_table: Optional[str] = None, queue_lanes: Optional[Sequence[str]] = None) -> List[Dict[str, Any]]:
        pass

    @abc.abstractmethod
    def mark_completed(self, task_id: int) -> None:
        pass

    @abc.abstractmethod
    def mark_failed(self, task_id: int, error: str) -> None:
        pass

    @abc.abstractmethod
    def mark_no_links(self, task_id: int, reason: str) -> None:
        pass

    @abc.abstractmethod
    def mark_pending(self, task_id: int, message: str = "") -> None:
        pass

    @abc.abstractmethod
    def reset_stale(self, stale_minutes: int, worker_id: int) -> int:
        pass

    @abc.abstractmethod
    def requeue_error_tasks(self) -> int:
        pass

    @abc.abstractmethod
    def requeue_no_links_with_links(self) -> int:
        pass

    @abc.abstractmethod
    def cleanup_previous_run_data(self) -> None:
        pass

    @abc.abstractmethod
    def get_queue_stats(self, worker_id: int) -> List[Dict[str, Any]]:
        pass

    @abc.abstractmethod
    def get_stale_count(self, stale_minutes: int) -> int:
        pass


class S13V2QueueRepository(QueueRepository):
    """
    Claim tasks from document_intelligence.document_processing_queue.
    Stateful persistent psycopg2 connection (lazy init).

    When MODEL_QUEUE_PRIORITY_ENABLED=1, claim_batch uses a two-phase
    approach: SQL locks a candidate pool, Python DWRR selects from it,
    then SQL claims only the selected IDs — all within one transaction.
    """
    def __init__(self, dsn: Dict[str, Any], pipeline_generation: str = PIPELINE_S13V2) -> None:
        self._dsn = dsn
        self._conn: Optional[psycopg2.extensions.connection] = None
        self._pipeline_generation = pipeline_generation
        self._dwrr_policy: Optional[Any] = None  # lazy init

    def _get_conn(self) -> psycopg2.extensions.connection:
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(**self._dsn)
            self._conn.autocommit = False
        return self._conn

    def _get_dwrr_policy(self):
        """Lazy-init shared DWRR policy (survives across claim calls)."""
        if self._dwrr_policy is None:
            from src.services.dwrr_claim_policy import DWRRClaimPolicy
            self._dwrr_policy = DWRRClaimPolicy()
        return self._dwrr_policy

    def pipeline_generation(self) -> str:
        return self._pipeline_generation

    def claim_batch(
        self,
        worker_id: int,
        batch_size: int,
        force_contract: Optional[str] = None,
        force_table: Optional[str] = None,
        queue_lanes: Optional[Sequence[str]] = None,
    ) -> List[Dict[str, Any]]:
        lane_filter = ""
        lane_params: List[Any] = []
        if queue_lanes:
            placeholders = ", ".join(["%s"] * len(queue_lanes))
            lane_filter = f" AND q.queue_lane IN ({placeholders})"
            lane_params = list(queue_lanes)

        if force_contract:
            lane_filter += " AND q.contract_number = %s"
            lane_params.append(force_contract)
        if force_table:
            lane_filter += " AND q.source_table = %s"
            lane_params.append(force_table)

        if self.pipeline_generation() == PIPELINE_DOWNLOAD_ONLY:
            return self._claim_download_only(worker_id, lane_filter, lane_params)

        _LANE_RANK_SQL = """
            CASE q.queue_lane
                WHEN 'crm_active_hot'     THEN 1
                WHEN 'open_active'        THEN 2
                WHEN 'awarded_recent'     THEN 3
                WHEN 'historical_awarded' THEN 4
                ELSE 5
            END
        """

        model_priority_enabled = os.getenv("MODEL_QUEUE_PRIORITY_ENABLED", "0").lower() in ("1", "true", "yes", "on")

        if not model_priority_enabled:
            # Legacy path: simple SQL ORDER BY, no DWRR
            order_clause = f"""
                {_LANE_RANK_SQL} ASC,
                q.priority_score DESC,
                q.id ASC
            """
            sql = f"""
                UPDATE document_processing_queue
                   SET status     = 'PROCESSING',
                       worker_id  = %s,
                       started_at = NOW()
                 WHERE id IN (
                      SELECT q.id
                        FROM document_processing_queue q
                       WHERE q.status IN ('PENDING', 'PRE_RESEARCH_WAITING')
                         AND (q.pipeline_generation = %s OR q.pipeline_generation IS NULL)
                         {_ADMISSION_FILTER}
                         {lane_filter}
                       ORDER BY {order_clause}
                      LIMIT %s
                      FOR UPDATE SKIP LOCKED
                 )
             RETURNING
                 id, procurement_id, source_table, source_id,
                 contract_number, queue_lane, pipeline_generation,
                 research_action, research_depth, category_codes,
                 research_prior_model, research_prior_version, research_prior_score,
                 research_prior_percentile, research_prior_band, research_prior_effective_score
            """
            params = [worker_id, self.pipeline_generation()] + lane_params + [batch_size]
            conn = self._get_conn()
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(sql, params)
                rows = cur.fetchall()
            conn.commit()
            return self._adapt_rows(rows)

        # ── Two-phase weighted claim with per-band diverse pool ──────────
        from src.services.dwrr_claim_policy import pool_size

        candidate_limit = pool_size(batch_size)
        per_band_limit = max(candidate_limit, 20)

        _COLS = """q.id, q.procurement_id, q.source_table, q.source_id,
                   q.contract_number, q.queue_lane, q.pipeline_generation,
                   q.research_action, q.research_depth, q.category_codes,
                   q.research_prior_model, q.research_prior_version, q.research_prior_score,
                   q.research_prior_percentile, q.research_prior_band, q.research_prior_effective_score,
                   q.procurement_scope_type, q.normalized_nmck_rub"""

        _ORDER = f"""{_LANE_RANK_SQL} ASC,
            COALESCE(q.research_prior_effective_score, q.priority_score) DESC,
            q.research_prior_score DESC NULLS LAST,
            q.id ASC"""

        _GEN_FILTER = (
            " AND (q.pipeline_generation = %s OR q.pipeline_generation IS NULL)"
            + _ADMISSION_FILTER
        )

        conn = self._get_conn()
        try:
            # Lock each subpool separately: PostgreSQL rejects FOR UPDATE on UNION.
            subpools = [
                ("q.research_prior_band = %s", ["GOLD"]),
                ("q.research_prior_band = %s", ["SILVER"]),
                ("q.research_prior_band = %s", ["BRONZE"]),
                ("q.research_prior_band = %s", ["WOOD"]),
                ("(q.research_prior_band IS NULL OR q.research_prior_band NOT IN ('GOLD','SILVER','BRONZE','WOOD'))", []),
            ]
            raw_rows = []
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                for predicate, predicate_params in subpools:
                    sql = f"""SELECT {_COLS}
                              FROM document_processing_queue q
                             WHERE q.status IN ('PENDING', 'PRE_RESEARCH_WAITING')
                               AND {predicate}{_GEN_FILTER}{lane_filter}
                             ORDER BY {_ORDER}
                             LIMIT %s
                             FOR UPDATE SKIP LOCKED"""
                    params = predicate_params + [self.pipeline_generation()] + lane_params + [per_band_limit]
                    cur.execute(sql, params)
                    raw_rows.extend(dict(r) for r in cur.fetchall())

            # Deduplicate by ID to guarantee POOL_DUPLICATE_IDS = 0
            seen_ids = set()
            pool_rows = []
            for r in raw_rows:
                if r["id"] not in seen_ids:
                    seen_ids.add(r["id"])
                    pool_rows.append(r)

            if not pool_rows:
                conn.commit()
                return []

            # Phase B: DWRR select
            policy = self._get_dwrr_policy()
            selected_ids = policy.select_from_pool(pool_rows, batch_size)

            if not selected_ids:
                conn.commit()
                return []

            # Phase C: Claim selected IDs
            id_placeholders = ", ".join(["%s"] * len(selected_ids))
            update_sql = f"""
                UPDATE document_processing_queue
                   SET status     = 'PROCESSING',
                       worker_id  = %s,
                       started_at = NOW()
                 WHERE id IN ({id_placeholders})
             RETURNING
                 id, procurement_id, source_table, source_id,
                 contract_number, queue_lane, pipeline_generation,
                 research_action, research_depth, category_codes,
                 research_prior_model, research_prior_version, research_prior_score,
                 research_prior_percentile, research_prior_band, research_prior_effective_score
            """
            update_params = [worker_id] + selected_ids
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(update_sql, update_params)
                claimed_rows = cur.fetchall()

            # Phase D: Commit (releases locks on unclaimed pool rows)
            conn.commit()
            return self._adapt_rows(claimed_rows)
        except Exception as exc:
            self._rollback_preserving_error(conn, exc)
            raise

    def _claim_download_only(self, worker_id, lane_filter, lane_params):
        """Claim one isolated stage-4 task. No automatic stale takeover."""
        # Canary can constrain every claim, not just a preflight snapshot.
        raw_ids = os.getenv('DOWNLOAD_ONLY_PROCUREMENT_IDS')
        if raw_ids is not None:
            try:
                values = raw_ids.split(',')
                ids = [int(value.strip()) for value in values]
                if not ids or any(i <= 0 for i in ids) or len(ids) != len(set(ids)):
                    raise ValueError('invalid or duplicate IDs')
            except ValueError as exc:
                raise RuntimeError('invalid DOWNLOAD_ONLY_PROCUREMENT_IDS') from exc
            lane_filter += ' AND q.procurement_id=ANY(%s::bigint[])'
            lane_params = list(lane_params) + [ids]
        # Supplemental work is invisible to normal workers. A recovery worker
        # claims only the operator-approved manifest; no implicit fallback.
        recovery_sha = os.getenv('DOWNLOAD_ONLY_RECOVERY_MANIFEST_SHA256')
        if recovery_sha is None:
            lane_filter += " AND NOT (COALESCE(q.category_context,'{}'::jsonb) ? 'stage4_recovery')"
        else:
            if re.fullmatch(r"[0-9a-f]{64}", recovery_sha) is None:
                raise RuntimeError("invalid DOWNLOAD_ONLY_RECOVERY_MANIFEST_SHA256")
            lane_filter += " AND q.category_context->'stage4_recovery'->>'manifest_sha256'=%s"
            lane_params = list(lane_params) + [recovery_sha]
        token = uuid.uuid4().hex
        max_attempts = min(5, max(1, int(os.getenv("DOWNLOAD_ONLY_MAX_TASK_ATTEMPTS", "3"))))
        lease_seconds = min(900, max(30, int(os.getenv("DOWNLOAD_ONLY_LEASE_SECONDS", "120"))))
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    UPDATE document_processing_queue q
                       SET status=CASE WHEN q.attempt_count >= %s THEN 'FAILED' ELSE 'PENDING' END,
                           worker_id=NULL, claim_token=NULL, heartbeat_at=NULL, lease_expires_at=NULL,
                           completed_at=CASE WHEN q.attempt_count >= %s THEN NOW() ELSE NULL END,
                           next_attempt_at=CASE WHEN q.attempt_count >= %s THEN NULL
                             ELSE NOW() + make_interval(secs => LEAST(3600,(60*power(2,GREATEST(q.attempt_count-1,0)))::int)) END,
                           last_error=COALESCE(q.last_error,'DOWNLOAD_ONLY worker lease expired'),
                           category_context=COALESCE(q.category_context,'{}'::jsonb) ||
                             jsonb_build_object('download_worker_recovered_at',NOW(),
                               'download_worker_recovery_reason','expired_claim') ||
                             jsonb_build_object('download_task_attempt_history',
                               COALESCE(q.category_context->'download_task_attempt_history','[]'::jsonb) ||
                               jsonb_build_array(jsonb_build_object('attempt',q.attempt_count,
                                 'status',CASE WHEN q.attempt_count >= %s THEN 'FAILED' ELSE 'REQUEUED' END,
                                 'retryable',q.attempt_count < %s,'error','worker lease expired','recorded_at',NOW())))
                     WHERE q.status='PROCESSING' AND q.pipeline_generation=%s
                       AND q.research_action='DOWNLOAD_ONLY'
                       AND q.lease_expires_at IS NOT NULL AND q.lease_expires_at<=NOW()
                       AND q.category_context IS NOT NULL
                       AND q.category_context->>'admission_state'='ELIGIBLE'
                       AND q.category_context->>'admission_policy_version'='BUSINESS_RESEARCH_ADMISSION_V2'
                       """ + lane_filter,
                    (max_attempts,max_attempts,max_attempts,max_attempts,max_attempts,PIPELINE_DOWNLOAD_ONLY,*lane_params))
                cur.execute(f"""
                    UPDATE document_processing_queue
                       SET status='PROCESSING', worker_id=%s, started_at=NOW(),
                           claimed_at=NOW(), heartbeat_at=NOW(), claim_token=%s,
                           lease_expires_at=NOW() + (%s * interval '1 second'),
                           attempt_count=attempt_count+1
                     WHERE id IN (
                         SELECT q.id FROM document_processing_queue q
                          WHERE q.status='PENDING'
                            AND q.pipeline_generation=%s
                            AND q.research_action='DOWNLOAD_ONLY'
                            AND (q.next_attempt_at IS NULL OR q.next_attempt_at<=NOW())
                            {_ADMISSION_FILTER}
                            {lane_filter}
                          ORDER BY q.priority_score DESC NULLS LAST, q.id
                          LIMIT 1 FOR UPDATE SKIP LOCKED
                     )
                    RETURNING id, procurement_id, source_table, source_id,
                              contract_number, queue_lane, pipeline_generation,
                              research_action, research_depth, category_codes, claim_token,
                              category_context->'stage4_recovery' AS stage4_recovery
                """, [worker_id, token, lease_seconds, PIPELINE_DOWNLOAD_ONLY] + lane_params)
                rows = cur.fetchall()
            conn.commit()
            return self._adapt_rows(rows)
        except Exception as exc:
            self._rollback_preserving_error(conn, exc)
            raise

    def record_download_selection(self, task_id, claim_token, plan):
        """Persist targeted acquisition decisions before network access."""
        if self.pipeline_generation() != PIPELINE_DOWNLOAD_ONLY or not claim_token:
            raise RuntimeError("DOWNLOAD_ONLY selection requires an isolated claim")
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE document_processing_queue
                       SET category_context=COALESCE(category_context,'{}'::jsonb) ||
                           jsonb_build_object('download_selection', %s::jsonb)
                     WHERE id=%s AND pipeline_generation=%s
                       AND research_action='DOWNLOAD_ONLY' AND status='PROCESSING'
                       AND claim_token=%s
                """, (psycopg2.extras.Json(plan), task_id, PIPELINE_DOWNLOAD_ONLY, claim_token))
                if cur.rowcount != 1:
                    raise RuntimeError(f"DOWNLOAD_ONLY selection claim lost: {task_id}")
            conn.commit()
        except Exception as exc:
            self._rollback_preserving_error(conn, exc)
            raise

    def heartbeat_download_only(self, task_id, claim_token):
        if self.pipeline_generation() != PIPELINE_DOWNLOAD_ONLY or not claim_token:
            raise RuntimeError("DOWNLOAD_ONLY heartbeat requires an isolated claim")
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                lease_seconds = min(900, max(30, int(os.getenv("DOWNLOAD_ONLY_LEASE_SECONDS", "120"))))
                cur.execute("""
                    UPDATE document_processing_queue SET heartbeat_at=NOW(),
                           lease_expires_at=NOW() + (%s * interval '1 second')
                     WHERE id=%s AND pipeline_generation=%s AND research_action='DOWNLOAD_ONLY'
                       AND status='PROCESSING' AND claim_token=%s
                """, (lease_seconds, task_id, PIPELINE_DOWNLOAD_ONLY, claim_token))
                if cur.rowcount != 1:
                    raise RuntimeError(f"DOWNLOAD_ONLY heartbeat claim lost: {task_id}")
            conn.commit()
        except Exception as exc:
            self._rollback_preserving_error(conn, exc)
            raise

    def record_download_telemetry_sample(self, task_id, claim_token, sample):
        if self.pipeline_generation() != PIPELINE_DOWNLOAD_ONLY or not claim_token:
            raise RuntimeError("DOWNLOAD_ONLY telemetry requires an isolated claim")
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE document_processing_queue
                       SET category_context=COALESCE(category_context,'{}'::jsonb) ||
                           jsonb_build_object('download_telemetry_samples',
                             COALESCE(category_context->'download_telemetry_samples','[]'::jsonb)
                             || jsonb_build_array(%s::jsonb))
                     WHERE id=%s AND pipeline_generation=%s AND research_action='DOWNLOAD_ONLY'
                       AND status='PROCESSING' AND claim_token=%s
                """, (psycopg2.extras.Json(sample), task_id, PIPELINE_DOWNLOAD_ONLY, claim_token))
                if cur.rowcount != 1:
                    raise RuntimeError(f"DOWNLOAD_ONLY telemetry claim lost: {task_id}")
            conn.commit()
        except Exception as exc:
            self._rollback_preserving_error(conn, exc)
            raise

    @staticmethod
    def _rollback_preserving_error(conn, primary_error):
        """Keep the queue operation failure primary if rollback also fails."""
        try:
            conn.rollback()
        except Exception as rollback_error:
            if hasattr(primary_error, "add_note"):
                primary_error.add_note(
                    f"Rollback also failed: {type(rollback_error).__name__}: {rollback_error}"
                )

    def mark_download_terminal(self, task_id, claim_token, status, file_count=0, error=None, metrics=None,
                               retryable=False):
        """Persist stage-4 outcome and timing, fenced by the exact claim token."""
        if self.pipeline_generation() != PIPELINE_DOWNLOAD_ONLY or not claim_token:
            raise RuntimeError("DOWNLOAD_ONLY terminal write requires an isolated claim")
        if status not in ("COMPLETED", "FAILED", "NO_LINKS", "SKIPPED_NOT_TARGET"):
            raise ValueError("invalid download terminal status")
        if status == "COMPLETED" and file_count <= 0:
            raise ValueError("download completion requires files")
        conn = self._get_conn()
        metadata = psycopg2.extras.Json({
            "download_stage": status,
            "documents_ready_for_parsing": status == "COMPLETED",
            "downloaded_file_count": int(file_count),
            "completion_scope": "DOWNLOAD_ONLY",
            "download_coverage": "TARGETED_NOT_EXHAUSTIVE",
        })
        metric_counts = psycopg2.extras.Json(metrics or {})
        try:
            with conn.cursor() as cur:
                max_attempts = min(5, max(1, int(os.getenv("DOWNLOAD_ONLY_MAX_TASK_ATTEMPTS", "3"))))
                cur.execute("""
                    WITH a AS (
                        SELECT count(*) FILTER (WHERE result IN ('SUCCESS','FAILED'))::int AS attempt_count,
                               count(*) FILTER (WHERE attempt_number>1)::int AS retry_count,
                               COALESCE(sum(duration_ms) FILTER (WHERE result IN ('SUCCESS','FAILED')),0)::bigint AS network_duration_ms,
                               COALESCE(sum(CASE WHEN result='SUCCESS' THEN COALESCE(bytes_received,bytes,0) ELSE 0 END),0)::bigint AS bytes_downloaded,
                               COALESCE(sum(COALESCE(bytes_received,bytes,0)) FILTER (WHERE result IN ('SUCCESS','FAILED')),0)::bigint AS bytes_received_reported,
                               count(*) FILTER (WHERE result='SKIPPED')::int AS reused_attempts,
                               count(*) FILTER (WHERE result='FAILED')::int AS failed_attempts,
                               count(DISTINCT file_id) FILTER (WHERE result='SUCCESS')::int AS successful_file_count,
                               min(started_at) FILTER (WHERE result IN ('SUCCESS','FAILED')) AS first_network_at,
                               max(finished_at) FILTER (WHERE result IN ('SUCCESS','FAILED')) AS last_network_at
                          FROM download_attempts WHERE queue_id=%s
                    )
                    UPDATE document_processing_queue q
                       SET status=CASE WHEN %s AND q.attempt_count < %s THEN 'PENDING' ELSE %s END,
                           completed_at=CASE WHEN %s AND q.attempt_count < %s THEN NULL ELSE NOW() END,
                           next_attempt_at=CASE WHEN %s AND q.attempt_count < %s
                             THEN NOW() + make_interval(secs => LEAST(3600,(60*power(2,GREATEST(q.attempt_count-1,0)))::int))
                             ELSE NULL END,
                           last_error=%s,
                           worker_id=NULL, claim_token=NULL, heartbeat_at=NULL,
                           lease_expires_at=NULL,
                           category_context=COALESCE(q.category_context,'{}'::jsonb) || %s::jsonb ||
                             jsonb_build_object('download_metrics',jsonb_build_object(
                               'metrics_version',2,'recorded_at',NOW(),
                               'queue_wait_ms',GREATEST(0,(extract(epoch FROM (q.started_at-q.created_at))*1000)::bigint),
                               'stage_elapsed_ms',GREATEST(0,(extract(epoch FROM (NOW()-q.started_at))*1000)::bigint),
                               'first_network_at',a.first_network_at,'last_network_at',a.last_network_at,
                               'attempt_count',a.attempt_count,'retry_count',a.retry_count,
                               'network_duration_ms',a.network_duration_ms,
                               'files_reported_downloaded',%s,'successful_file_count',a.successful_file_count,
                               'reused_attempt_count',a.reused_attempts,'failed_attempt_count',a.failed_attempts,
                               'bytes_downloaded',a.bytes_downloaded,'bytes_received_reported',a.bytes_received_reported) || %s::jsonb)
                             || jsonb_build_object('download_task_attempt_history',
                                  COALESCE(q.category_context->'download_task_attempt_history','[]'::jsonb)
                                  || jsonb_build_array(jsonb_build_object('attempt',q.attempt_count,
                                       'status',%s,'retryable',%s,'error',%s,'recorded_at',NOW())))
                             || CASE WHEN q.category_context ? 'stage4_recovery'
                                     THEN jsonb_build_object('documents_ready_for_parsing',false,
                                                             'recovery_acquisition_complete',%s='COMPLETED')
                                     ELSE '{}'::jsonb END
                      FROM a
                     WHERE q.id=%s AND q.pipeline_generation=%s
                       AND q.research_action='DOWNLOAD_ONLY' AND q.status='PROCESSING'
                       AND q.claim_token=%s
                """, (task_id,retryable,max_attempts,status,retryable,max_attempts,retryable,max_attempts,
                      error[:2000] if error else None,metadata,int(file_count),metric_counts,
                      status,retryable,error[:2000] if error else None,
                      status,task_id,PIPELINE_DOWNLOAD_ONLY,claim_token))
                if cur.rowcount != 1:
                    raise RuntimeError(f"DOWNLOAD_ONLY claim lost: {task_id}")
            conn.commit()
        except Exception as exc:
            self._rollback_preserving_error(conn, exc)
            raise

    def confirm_recovery_ready(self, task_id: int, manifest_sha256: str,
                               verified_artifacts: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        """Confirm one completed exact-recovery task from file-level validation evidence.

        The caller must validate the local bytes and archive sets before calling this
        method. This repository method fences the evidence to the exact recovery
        manifest, expected V5/retained identities, completed queue row, and current
        commercial admission; it never changes queue status or attempt history.
        """
        if self.pipeline_generation() != PIPELINE_DOWNLOAD_ONLY:
            raise RuntimeError("recovery readiness requires DOWNLOAD_ONLY")
        if (not isinstance(task_id, int) or isinstance(task_id, bool) or task_id <= 0
                or not isinstance(manifest_sha256, str)
                or re.fullmatch(r"[0-9a-f]{64}", manifest_sha256) is None):
            raise ValueError("invalid recovery readiness scope")
        if not isinstance(verified_artifacts, (list, tuple)) or not verified_artifacts:
            raise ValueError("verified recovery artifacts are required")

        clean = {}
        for item in verified_artifacts:
            if not isinstance(item, dict):
                raise ValueError("invalid recovery artifact evidence")
            source_id = item.get("source_document_id")
            physical_key = item.get("physical_download_key")
            file_id = item.get("file_id")
            generation = item.get("pipeline_generation")
            sha256 = item.get("sha256")
            if (not isinstance(source_id, int) or isinstance(source_id, bool) or source_id <= 0
                    or not isinstance(file_id, int) or isinstance(file_id, bool) or file_id <= 0
                    or not isinstance(physical_key, str)
                    or re.fullmatch(r"[0-9a-f]{64}", physical_key) is None
                    or not isinstance(generation, str) or not generation
                    or not isinstance(sha256, str)
                    or re.fullmatch(r"[0-9a-f]{64}", sha256) is None):
                raise ValueError("invalid recovery artifact evidence")
            identity = (source_id, physical_key)
            if identity in clean:
                raise ValueError("duplicate recovery artifact evidence")
            clean[identity] = {
                "file_id": file_id,
                "source_document_id": source_id,
                "physical_download_key": physical_key,
                "pipeline_generation": generation,
                "sha256": sha256,
            }

        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT procurement_id, status, category_context
                      FROM document_processing_queue
                     WHERE id=%s AND pipeline_generation=%s
                       AND research_action='DOWNLOAD_ONLY'
                     FOR UPDATE
                """, (task_id, PIPELINE_DOWNLOAD_ONLY))
                queue_row = cur.fetchone()
                if not queue_row:
                    raise RuntimeError("recovery readiness queue row not found")
                context = queue_row["category_context"] or {}
                recovery = context.get("stage4_recovery") or {}
                if (queue_row["status"] != "COMPLETED"
                        or recovery.get("manifest_sha256") != manifest_sha256
                        or context.get("recovery_acquisition_complete") is not True
                        or context.get("admission_state") != "ELIGIBLE"
                        or context.get("admission_policy_version") != ADMISSION_POLICY_VERSION):
                    raise RuntimeError("recovery readiness fence rejected queue state")

                expected = {}
                for item in recovery.get("acquire", []):
                    identity = (item["source_document_id"], item["physical_download_key"])
                    expected[identity] = {"file_id": None,
                                          "pipeline_generation": "S13_V5_PHYSICAL_IDENTITY",
                                          "sha256": None}
                for item in recovery.get("retain", []):
                    identity = (item["source_document_id"], item["physical_download_key"])
                    if identity in expected:
                        raise RuntimeError("recovery manifest contains duplicate physical identity")
                    expected[identity] = {"file_id": item["file_id"],
                                          "pipeline_generation": item["pipeline_generation"],
                                          "sha256": item["sha256"]}
                if not expected or set(clean) != set(expected):
                    raise RuntimeError("verified artifacts do not exactly cover recovery manifest")
                for identity, requirement in expected.items():
                    item = clean[identity]
                    if (requirement["file_id"] is not None
                            and item["file_id"] != requirement["file_id"]):
                        raise RuntimeError("retained recovery file identity changed")
                    if item["pipeline_generation"] != requirement["pipeline_generation"]:
                        raise RuntimeError("recovery file generation mismatch")
                    if requirement["sha256"] is not None and item["sha256"] != requirement["sha256"]:
                        raise RuntimeError("retained recovery checksum mismatch")

                physical_keys = [identity[1] for identity in expected]
                cur.execute("""
                    SELECT id, canonical_source_document_id, physical_download_key,
                           pipeline_generation, download_status, local_path, file_size_bytes
                      FROM document_files
                     WHERE procurement_id=%s AND physical_download_key = ANY(%s)
                """, (queue_row["procurement_id"], physical_keys))
                rows = cur.fetchall()
                stored = {}
                for row in rows:
                    identity = (row["canonical_source_document_id"], row["physical_download_key"])
                    if identity in stored:
                        raise RuntimeError("duplicate stored recovery physical identity")
                    stored[identity] = row
                if set(stored) != set(expected):
                    raise RuntimeError("stored files do not exactly cover recovery manifest")
                for identity, requirement in expected.items():
                    row = stored[identity]
                    item = clean[identity]
                    if (row["id"] != item["file_id"]
                            or row["pipeline_generation"] != item["pipeline_generation"]
                            or row["download_status"] != "COMPLETED"
                            or not row["local_path"]
                            or not row["file_size_bytes"] or row["file_size_bytes"] <= 0):
                        raise RuntimeError("stored recovery file failed repository validation")

                evidence = [clean[key] for key in sorted(clean)]
                evidence_sha256 = hashlib.sha256(json.dumps(
                    evidence, sort_keys=True, separators=(",", ":")
                ).encode("utf-8")).hexdigest()
                readiness = psycopg2.extras.Json({
                    "manifest_sha256": manifest_sha256,
                    "verified_artifact_count": len(evidence),
                    "verified_artifacts_sha256": evidence_sha256,
                    "verification": "EXACT_RECOVERY_FILE_AND_ARCHIVE_VALIDATION",
                })
                cur.execute("""
                    UPDATE document_processing_queue
                       SET category_context=COALESCE(category_context,'{}'::jsonb)
                           || jsonb_build_object('documents_ready_for_parsing',true,
                                                 'stage4_readiness_evidence',%s::jsonb)
                     WHERE id=%s AND procurement_id=%s
                       AND pipeline_generation=%s AND research_action='DOWNLOAD_ONLY'
                       AND status='COMPLETED'
                       AND category_context->'stage4_recovery'->>'manifest_sha256'=%s
                       AND category_context->>'recovery_acquisition_complete'='true'
                       AND category_context->>'admission_state'='ELIGIBLE'
                       AND category_context->>'admission_policy_version'=%s
                """, (readiness, task_id, queue_row["procurement_id"],
                      PIPELINE_DOWNLOAD_ONLY, manifest_sha256, ADMISSION_POLICY_VERSION))
                if cur.rowcount != 1:
                    raise RuntimeError("recovery readiness queue fence lost")
            conn.commit()
            return {"task_id": task_id, "verified_artifact_count": len(clean),
                    "verified_artifacts_sha256": evidence_sha256,
                    "documents_ready_for_parsing": True}
        except Exception as exc:
            self._rollback_preserving_error(conn, exc)
            raise

    @staticmethod
    def _adapt_rows(rows) -> List[Dict[str, Any]]:
        """Adapt DB rows to legacy-compatible dict format."""
        res = []
        for r in rows:
            d = dict(r)
            d["contract_reg_number"] = d["contract_number"]
            d["table_source"] = d["source_table"]
            d["priority_class"] = 1  # Dummy
            d["priority_score"] = 0  # Dummy
            res.append(d)
        return res

    def mark_completed(self, task_id: int) -> None:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE document_processing_queue"
                " SET status='COMPLETED', completed_at=NOW() WHERE id=%s",
                (task_id,),
            )
        conn.commit()

    def mark_failed(self, task_id: int, error: str) -> None:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE document_processing_queue"
                " SET status='FAILED', last_error=%s WHERE id=%s",
                (error[:2000] if error else None, task_id),
            )
        conn.commit()

    def mark_no_links(self, task_id: int, reason: str) -> None:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE document_processing_queue"
                " SET status='NO_LINKS', last_error=%s, completed_at=NOW()"
                " WHERE id=%s",
                (reason[:2000] if reason else None, task_id),
            )
        conn.commit()

    def mark_pending(self, task_id: int, message: str = "") -> None:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE document_processing_queue"
                " SET status='PENDING', worker_id=NULL, started_at=NULL WHERE id=%s",
                (task_id,),
            )
        conn.commit()

    def reset_stale(self, stale_minutes: int, worker_id: int) -> int:
        if self.pipeline_generation() == PIPELINE_DOWNLOAD_ONLY:
            return 0  # explicit reconciliation only; never reclaim stage 4 by age
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE document_processing_queue
                      SET status='PENDING', worker_id=NULL, started_at=NULL,
                          last_error='reset_stale'
                    WHERE status='PROCESSING'
                      AND pipeline_generation IS DISTINCT FROM 'S13_V2_DOWNLOAD_ONLY'
                      AND (worker_id = %s OR started_at < NOW() - (%s || ' minutes')::interval)
                RETURNING id""",
                (worker_id, str(stale_minutes)),
            )
            count = cur.rowcount
        conn.commit()
        return count

    def requeue_error_tasks(self) -> int:
        if self.pipeline_generation() == PIPELINE_DOWNLOAD_ONLY:
            return 0
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE document_processing_queue
                      SET status='PENDING', worker_id=NULL, started_at=NULL
                    WHERE status='FAILED'
                      AND pipeline_generation IS DISTINCT FROM 'S13_V2_DOWNLOAD_ONLY'
                RETURNING id"""
            )
            count = cur.rowcount
        conn.commit()
        return count

    def requeue_no_links_with_links(self) -> int:
        # S13_V2 currently doesn't manage no_links requeue logic this way,
        # or it could be implemented later.
        return 0

    def cleanup_previous_run_data(self) -> None:
        pass # Not applicable for S13_V2 local DB

    def get_queue_stats(self, worker_id: int) -> List[Dict[str, Any]]:
        # Dummy stats or actual local stats
        conn = self._get_conn()
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT status, COUNT(*) as count
                FROM document_processing_queue
                GROUP BY status
            """)
            rows = cur.fetchall()
        return [dict(r) for r in rows]

    def get_stale_count(self, stale_minutes: int) -> int:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) FROM document_processing_queue
                WHERE status='PROCESSING' AND started_at < NOW() - (%s || ' minutes')::interval
            """, (str(stale_minutes),))
            row = cur.fetchone()
        return row[0] if row else 0


class LegacyQueueRepository(QueueRepository):
    """
    Legacy queue operations in tender_monitor (S7).
    """
    def __init__(self, db: DatabaseManager, db_alias: str = "tender_monitor") -> None:
        self.db = db
        self.db_alias = db_alias

    def claim_batch(
        self,
        worker_id: int,
        batch_size: int,
        force_contract: Optional[str] = None,
        force_table: Optional[str] = None,
        queue_lanes: Optional[Sequence[str]] = None,
    ) -> List[Dict[str, Any]]:
        where_extra = ""
        extra_params = []
        if force_contract:
            where_extra += " AND contract_reg_number = %s"
            extra_params.append(force_contract)
        if force_table:
            where_extra += " AND table_source = %s"
            extra_params.append(force_table)

        # We also need the table_source filtering from allowed sources.
        # But wait, QueueManager does that before calling claim.
        # It's better if QueueManager passes where_extra and extra_params down,
        # or we just rely on the existing queue_claim.py

        from document_processor.queue_claim import claim_batch_ids
        from document_processor.queue_priority import QueuePriorityPolicy
        priority = QueuePriorityPolicy()

        rows = claim_batch_ids(
            db_execute=lambda q, p=None, fetch=True: self.db.execute_query(self.db_alias, q, p, fetch=fetch),
            worker_id=worker_id,
            batch_size=batch_size,
            priority_case=priority.sql_order_case(),
            where_extra=where_extra,
            extra_params=extra_params,
            queue_lanes=queue_lanes,
        )
        result = []
        for row in rows:
            result.append({
                "id":                  row[0],
                "contract_reg_number": row[1],
                "table_source":        row[2],
                "queue_lane":          row[3] if len(row) > 3 else None,
                "priority_class":      row[4] if len(row) > 4 else None,
                "priority_score":      row[5] if len(row) > 5 else None,
            })
        return result

    def mark_completed(self, task_id: int) -> None:
        sql = "UPDATE document_processing_queue SET status = 'completed', completed_at = NOW() WHERE id = %s"
        self.db.execute_query(self.db_alias, sql, (task_id,))

    def mark_failed(self, task_id: int, error: str) -> None:
        sql = "UPDATE document_processing_queue SET status = 'error', error_message = %s, completed_at = NOW() WHERE id = %s"
        self.db.execute_query(self.db_alias, sql, (error, task_id))

    def mark_no_links(self, task_id: int, reason: str) -> None:
        sql = "UPDATE document_processing_queue SET status = 'no_links', worker_id = NULL, started_at = NULL, completed_at = NOW(), error_message = %s WHERE id = %s"
        self.db.execute_query(self.db_alias, sql, (reason, task_id))

    def mark_pending(self, task_id: int, message: str = "") -> None:
        sql = "UPDATE document_processing_queue SET status = 'pending', worker_id = NULL, started_at = NULL, error_message = %s WHERE id = %s"
        self.db.execute_query(self.db_alias, sql, (message or None, task_id))

    def reset_stale(self, stale_minutes: int, worker_id: int) -> int:
        sql = f"""
            UPDATE document_processing_queue
            SET status = 'pending', worker_id = NULL, started_at = NULL
            WHERE status = 'processing'
              AND (
                    worker_id = %s
                 OR (started_at IS NOT NULL AND started_at < NOW() - INTERVAL '{stale_minutes} minutes')
              )
            RETURNING id
        """
        rows = self.db.execute_query(self.db_alias, sql, (worker_id,), fetch=True) or []
        return len(rows)

    def requeue_error_tasks(self) -> int:
        sql = """
            WITH upd AS (
                UPDATE document_processing_queue
                SET status = 'pending', worker_id = NULL, started_at = NULL
                WHERE status = 'error'
                RETURNING id
            )
            SELECT COUNT(*) FROM upd
        """
        rows = self.db.execute_query(self.db_alias, sql, fetch=True) or []
        return int(rows[0][0]) if rows else 0

    def requeue_no_links_with_links(self) -> int:
        sql = """
            WITH has_links AS (
                SELECT DISTINCT q.id
                FROM document_processing_queue q
                WHERE q.status = 'no_links'
                  AND q.table_source LIKE '%44%'
                  AND (
                    EXISTS (
                        SELECT 1 FROM links_documentation_44_fz l
                        WHERE l.contract_number = q.contract_reg_number
                    )
                    OR EXISTS (
                        SELECT 1 FROM links_documentation_44_fz l
                        WHERE l.contract_id IN (
                            SELECT r.id FROM reestr_contract_44_fz r WHERE r.contract_number = q.contract_reg_number
                            UNION ALL
                            SELECT r.id FROM reestr_contract_44_fz_awarded r WHERE r.contract_number = q.contract_reg_number
                        )
                    )
                  )
            ),
            updated AS (
                UPDATE document_processing_queue
                SET status = 'pending', worker_id = NULL, started_at = NULL, error_message = NULL
                WHERE id IN (SELECT id FROM has_links)
                RETURNING id
            )
            SELECT COUNT(*) FROM updated
        """
        rows = self.db.execute_query(self.db_alias, sql, fetch=True) or []
        return int(rows[0][0]) if rows else 0

    def cleanup_previous_run_data(self) -> None:
        for sql in (
            "DELETE FROM tender_document_match_details",
            "DELETE FROM tender_document_matches",
            "DELETE FROM processed_documents",
            "TRUNCATE TABLE document_processing_queue",
        ):
            try:
                self.db.execute_query(self.db_alias, sql)
            except Exception:
                pass

    def get_queue_stats(self, worker_id: int) -> List[Dict[str, Any]]:
        # In reality DaemonMaintenance doesn't fetch stats this way,
        # but if needed, we return it.
        return []

    def get_stale_count(self, stale_minutes: int) -> int:
        sql = f"""
            SELECT COUNT(*) FROM document_processing_queue
            WHERE status = 'processing'
              AND started_at IS NOT NULL
              AND started_at < NOW() - INTERVAL '{stale_minutes} minutes'
        """
        rows = self.db.execute_query(self.db_alias, sql, fetch=True) or []
        return int(rows[0][0]) if rows else 0
