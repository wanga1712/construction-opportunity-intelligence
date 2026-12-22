"""Namespaced append-only primary history in the existing assessment journal."""
import json
import re
from contextlib import contextmanager

from .projection import SCOPE, PROMPT_SHA
from .gonka_client import MODEL


def scalar(row):
    return next(iter(row.values())) if isinstance(row, dict) else row[0]


class AssessmentStore:
    def __init__(self, connection):
        self.conn = connection

    @contextmanager
    def lock(self, procurement_id):
        # Session lock survives commits, not process death. Never hold a DB
        # transaction open during inference. Shared with other primary workers.
        with self.conn.cursor() as cur:
            cur.execute("SELECT pg_try_advisory_lock(821, %s)", (procurement_id,))
            acquired = scalar(cur.fetchone())
        self.conn.commit()
        try:
            yield acquired
        finally:
            if acquired:
                self.conn.rollback()
                with self.conn.cursor() as cur:
                    cur.execute("SELECT pg_advisory_unlock(821, %s)", (procurement_id,))
                self.conn.commit()

    def exists(self, procurement_id, fingerprint, requalification_cycle_id=None):
        """Block duplicates; allow one retry only after a non-billable 404."""
        with self.conn.cursor() as cur:
            if requalification_cycle_id is None:
                cur.execute("""SELECT status, normalized_result FROM procurement_ai_assessments
                    WHERE procurement_id=%s AND input_fingerprint=%s
                      AND normalized_result->>'scope'=%s
                    ORDER BY assessment_version DESC, id DESC""",
                            (procurement_id, fingerprint, SCOPE))
            else:
                cur.execute("""SELECT status, normalized_result FROM procurement_ai_assessments
                    WHERE procurement_id=%s
                      AND normalized_result->>'scope'=%s
                    ORDER BY assessment_version DESC, id DESC""",
                            (procurement_id, SCOPE))
            rows = cur.fetchall()
        self.conn.commit()
        if not rows:
            return False
        if requalification_cycle_id is not None:
            if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,95}$", requalification_cycle_id):
                raise ValueError("invalid requalification cycle id")
            for row in rows:
                value = row.get("normalized_result") if isinstance(row, dict) else row[1]
                if isinstance(value, str):
                    value = json.loads(value)
                if isinstance(value, dict) and value.get("requalification_cycle_id") == requalification_cycle_id:
                    return True
            statuses = [r.get("status") if isinstance(r, dict) else r[0] for r in rows]
            return "PENDING" in statuses
        latest = rows[0]
        if isinstance(latest, dict):
            status, value = latest['status'], latest['normalized_result']
        else:
            status, value = latest[0], latest[1]
        if status in ('PENDING', 'SUCCESS') or len(rows) > 1:
            return True
        if isinstance(value, str):
            value = json.loads(value)
        raw = value.get('raw_result') or {} if isinstance(value, dict) else {}
        request = raw.get('request') or {}
        retryable = (
            status == 'FAILED'
            and value.get('technical_status') == 'PROVIDER_ERROR'
            and request.get('http_status') == 404
            and raw.get('usage') is None
        )
        return not retryable

    def accepted_for_dispatch(self, procurement_id, fingerprint, requalification_cycle_id=None):
        """Replay only the latest accepted result if it still matches the source/cycle."""
        with self.conn.cursor() as cur:
            cur.execute("""SELECT id, input_fingerprint, normalized_result
                 FROM procurement_ai_assessments
                WHERE procurement_id=%s AND normalized_result->>'scope'=%s
                  AND normalized_result->>'accepted'='true' AND status='SUCCESS'
                ORDER BY assessment_version DESC,id DESC LIMIT 1""",
                (procurement_id, SCOPE))
            result = cur.fetchone()
        self.conn.commit()
        if result is None:
            return None
        if isinstance(result, dict):
            assessment_id, saved_fingerprint, projection = (result["id"], result["input_fingerprint"], result["normalized_result"])
        else:
            assessment_id, saved_fingerprint, projection = result
        if isinstance(projection, str):
            projection = json.loads(projection)
        if saved_fingerprint != fingerprint or not isinstance(projection, dict):
            return None
        if requalification_cycle_id is not None and projection.get("requalification_cycle_id") != requalification_cycle_id:
            return None
        return assessment_id, projection

    def reserve(self, row, fingerprint, source, requalification_cycle_id=None):
        # is_current FALSE deliberately leaves legacy/category decisions intact.
        # Store exact input before issuing a paid request. PENDING after a crash
        # requires explicit reconciliation; it must not cause another API call.
        if requalification_cycle_id is not None and not re.match(
                r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,95}$", requalification_cycle_id):
            raise ValueError("invalid requalification cycle id")
        data = dict(scope=SCOPE, technical_status="PENDING", source=source,
                    prompt_sha256=PROMPT_SHA, requalification_cycle_id=requalification_cycle_id,
                    canonical_identity=dict(procurement_id=row["id"],
                                            source_table=row["source_table"],
                                            source_id=str(row["source_id"])),
                    source_table=row["source_table"], source_id=str(row["source_id"]))
        with self.conn.cursor() as cur:
            cur.execute("""INSERT INTO procurement_ai_assessments
                (authoritative_id, procurement_id, assessment_version, is_current,
                 status, input_fingerprint, model_version, prompt_version,
                 rules_version, normalized_result, started_at)
                SELECT 0, %s, coalesce(max(assessment_version),0)+1, FALSE,
                       'PENDING', %s, %s, %s, %s, %s::jsonb, now()
                FROM procurement_ai_assessments WHERE procurement_id=%s
                RETURNING id""",
                        # S13 uses varchar(50) for prompt_version and integer rules_version.
                        # Full prompt hash and scope remain in normalized_result.
                        (row["id"], fingerprint, MODEL, "primary.v2:" + PROMPT_SHA[:32], 2,
                         json.dumps(data, default=str), row["id"]))
            assessment_id = scalar(cur.fetchone())
        self.conn.commit()
        return assessment_id

    def finish(self, assessment_id, projection, source):
        data = dict(projection, source=source)
        with self.conn.cursor() as cur:
            cur.execute("""UPDATE procurement_ai_assessments
                SET status=%s, normalized_result=normalized_result || %s::jsonb, completed_at=now(),
                    error_message=%s
                WHERE id=%s AND status='PENDING'
                  AND normalized_result->>'scope'=%s""",
                        ("SUCCESS" if projection["accepted"] else "FAILED",
                         json.dumps(data, default=str),
                         projection["raw_result"].get("validation_error"),
                         assessment_id, SCOPE))
            if cur.rowcount != 1:
                raise RuntimeError("primary assessment reservation was not updated")
        self.conn.commit()


def effective_primary_result(connection, procurement_id):
    """Return the latest accepted PRIMARY result, independent of is_current.

    CATEGORY owns the legacy current-row marker. PRIMARY stays append-only and
    is read by its explicit namespace so the two result lines cannot overwrite
    or hide one another.
    """
    with connection.cursor() as cur:
        cur.execute("""SELECT normalized_result FROM procurement_ai_assessments
            WHERE procurement_id=%s
              AND normalized_result->>'scope'=%s
              AND normalized_result->>'accepted'='true'
              AND status='SUCCESS'
            ORDER BY assessment_version DESC, id DESC LIMIT 1""",
                    (procurement_id, SCOPE))
        row = cur.fetchone()
    if row is None:
        return None
    value = scalar(row)
    if isinstance(value, str):
        return json.loads(value)
    return value
