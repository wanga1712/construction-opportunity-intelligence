"""
document_processor/backends/s13_queue.py

S13V2 queue backend: claim/mark tasks in local document_intelligence DB.
All credentials from env (S13_DOCUMENT_DB_* vars).
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Sequence

import psycopg2
import psycopg2.extras

PIPELINE_S13V2 = "S13_V2"

_LANE_RANK_SQL = """
    CASE q.queue_lane
        WHEN 'crm_active_hot'     THEN 1
        WHEN 'open_active'        THEN 2
        WHEN 'awarded_recent'     THEN 3
        WHEN 'historical_awarded' THEN 4
        ELSE 5
    END
"""


class S13V2QueueBackend:
    """
    Claim tasks from document_intelligence.document_processing_queue.
    Stateful persistent psycopg2 connection (lazy init).
    """

    def __init__(self, dsn: Dict[str, Any]) -> None:
        self._dsn = dsn
        self._conn: Optional[psycopg2.extensions.connection] = None

    def _get_conn(self) -> psycopg2.extensions.connection:
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(**self._dsn)
            self._conn.autocommit = False
        return self._conn

    def verify_connection(self) -> None:
        """Raise if DB unreachable. Called at startup (fail-fast)."""
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")

    def pipeline_generation(self) -> str:
        return PIPELINE_S13V2

    def claim_batch(
        self,
        worker_id: int,
        batch_size: int,
        queue_lanes: Optional[Sequence[str]] = None,
    ) -> List[Dict[str, Any]]:
        lane_filter = ""
        lane_params: List[Any] = []
        if queue_lanes:
            placeholders = ", ".join(["%s"] * len(queue_lanes))
            lane_filter = f" AND q.queue_lane IN ({placeholders})"
            lane_params = list(queue_lanes)

        sql = f"""
            UPDATE document_processing_queue
               SET status     = 'PROCESSING',
                   worker_id  = %s,
                   started_at = NOW()
             WHERE id IN (
                 SELECT q.id
                   FROM document_processing_queue q
                  WHERE q.status = 'PENDING'
                    AND (q.next_attempt_at IS NULL OR q.next_attempt_at <= NOW())
                    {lane_filter}
                  ORDER BY {_LANE_RANK_SQL} ASC,
                           q.priority_score DESC,
                           q.id ASC
                  LIMIT %s
                  FOR UPDATE SKIP LOCKED
             )
         RETURNING
             id, procurement_id, source_table, source_id,
             contract_number, queue_lane, pipeline_generation,
             research_action, research_depth, category_codes
        """
        params = [worker_id] + lane_params + [batch_size]
        conn = self._get_conn()
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
        conn.commit()
        return [dict(r) for r in rows]

    def mark_completed(self, task_id: int) -> None:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE document_processing_queue"
                " SET status='COMPLETED', completed_at=NOW() WHERE id=%s",
                (task_id,),
            )
        conn.commit()

    def mark_download_completed(self, task_id: int, file_count: int) -> None:
        """Complete only stage 4 and snapshot its timing/transfer metrics for later reporting."""
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                """WITH attempt_metrics AS (
                       SELECT count(*)::int AS attempt_count,
                              count(*) FILTER (WHERE attempt_number > 1)::int AS retry_count,
                              COALESCE(sum(duration_ms), 0)::bigint AS network_duration_ms,
                              COALESCE(sum(CASE WHEN result='SUCCESS' THEN COALESCE(bytes_received, bytes, 0) ELSE 0 END), 0)::bigint AS bytes_downloaded,
                              count(*) FILTER (WHERE result='SUCCESS')::int AS successful_attempts,
                              count(*) FILTER (WHERE result='SKIPPED')::int AS reused_attempts,
                              count(*) FILTER (WHERE result='FAILED')::int AS failed_attempts,
                              min(started_at) AS first_attempt_at,
                              count(DISTINCT file_id) FILTER (WHERE result='SUCCESS')::int AS successful_file_count
                         FROM download_attempts
                        WHERE queue_id=%s
                   ), task_clock AS (
                       SELECT id, created_at, started_at
                         FROM document_processing_queue
                        WHERE id=%s
                   )
                   UPDATE document_processing_queue q
                      SET status='COMPLETED',
                          completed_at=NOW(),
                          category_context=coalesce(q.category_context, '{}'::jsonb) || %s::jsonb ||
                              jsonb_build_object(
                                  'download_metrics', jsonb_build_object(
                                      'metrics_version', 1,
                                      'recorded_at', NOW(),
                                      'queue_wait_ms', CASE WHEN a.first_attempt_at IS NOT NULL
                                          THEN GREATEST(0, (extract(epoch FROM (a.first_attempt_at-t.created_at))*1000)::bigint)
                                          ELSE NULL END,
                                      'stage_elapsed_ms', CASE WHEN a.first_attempt_at IS NOT NULL
                                          THEN GREATEST(0, (extract(epoch FROM (NOW()-a.first_attempt_at))*1000)::bigint)
                                          ELSE NULL END,
                                      'attempt_count', a.attempt_count,
                                      'retry_count', a.retry_count,
                                      'network_duration_ms', a.network_duration_ms,
                                      'files_reported_downloaded', %s,
                                      'successful_file_count', a.successful_file_count,
                                      'reused_attempt_count', a.reused_attempts,
                                      'failed_attempt_count', a.failed_attempts,
                                      'bytes_downloaded', a.bytes_downloaded
                                  )
                              )
                     FROM task_clock t CROSS JOIN attempt_metrics a
                    WHERE q.id=t.id""",
                (
                    task_id,
                    task_id,
                    psycopg2.extras.Json({
                        "download_stage": "COMPLETED",
                        "documents_ready_for_parsing": True,
                        "downloaded_file_count": int(file_count),
                        "completion_scope": "DOWNLOAD_ONLY",
                    }),
                    int(file_count),
                ),
            )
            if cur.rowcount != 1:
                conn.rollback()
                raise RuntimeError(f"DOWNLOAD_ONLY queue task missing: {task_id}")
        conn.commit()

    def mark_failed(self, task_id: int, error: str) -> None:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE document_processing_queue"
                " SET status='FAILED', last_error=%s WHERE id=%s",
                (error[:2000], task_id),
            )
        conn.commit()

    def mark_no_links(self, task_id: int, reason: str) -> None:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE document_processing_queue"
                " SET status='NO_LINKS', last_error=%s, completed_at=NOW()"
                " WHERE id=%s",
                (reason[:2000], task_id),
            )
        conn.commit()

    def mark_pending(self, task_id: int) -> None:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE document_processing_queue"
                " SET status='PENDING', worker_id=NULL, started_at=NULL WHERE id=%s",
                (task_id,),
            )
        conn.commit()

    def reset_stale(self, stale_minutes: int, worker_id: int) -> int:
        conn = self._get_conn()
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE document_processing_queue
                      SET status='PENDING', worker_id=NULL, started_at=NULL,
                          last_error='reset_stale'
                    WHERE status='PROCESSING'
                      AND worker_id = %s
                      AND started_at < NOW() - (%s || ' minutes')::interval
                RETURNING id""",
                (worker_id, stale_minutes),
            )
            count = cur.rowcount
        conn.commit()
        return count
