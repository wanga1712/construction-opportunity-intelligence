"""Strict stage-4 state adapter. Legacy processing adapter is not changed."""
from __future__ import annotations

from .state_repository import S13V2StateRepository


class PhysicalIdentityConflict(RuntimeError):
    """The existing registry cannot prove an exact physical identity."""


class PhysicalDownloadStateRepository(S13V2StateRepository):
    strict_download_identity = True

    def ensure_download_file(self, queue_id, procurement_id, table_source, url,
                             url_hash, file_name, source_id=None,
                             canonical_source_document_id=None,
                             physical_download_key=None):
        if procurement_id is None or not physical_download_key:
            raise PhysicalIdentityConflict("procurement and physical key required")
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                # Serialize cooperating writers even before the physical-key
                # unique index is migrated. Existing uniqueness is not removed.
                key = f"stage4:{self.pipeline_generation}:{procurement_id}:{physical_download_key}"
                cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (key,))
                cur.execute(
                    """SELECT id, canonical_source_document_id FROM document_files
                       WHERE procurement_id=%s AND pipeline_generation=%s
                         AND physical_download_key=%s FOR UPDATE""",
                    (procurement_id, self.pipeline_generation, physical_download_key))
                rows = cur.fetchall()
                if len(rows) > 1:
                    raise PhysicalIdentityConflict("duplicate physical registry rows")
                if rows:
                    file_id, old_canonical = rows[0]
                    if (old_canonical is not None and canonical_source_document_id is not None
                            and old_canonical != canonical_source_document_id):
                        raise PhysicalIdentityConflict("conflicting source IDs for physical key")
                    # Do not rebind an existing row or overwrite historical ownership.
                else:
                    cur.execute(
                        """INSERT INTO document_files
                           (queue_id, procurement_id, source_table, source_id, url, url_hash,
                            file_name, download_status, pipeline_generation,
                            canonical_source_document_id, physical_download_key)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,'PENDING',%s,%s,%s) RETURNING id""",
                        (queue_id, procurement_id, table_source, source_id, url, url_hash,
                         file_name, self.pipeline_generation, canonical_source_document_id,
                         physical_download_key))
                    file_id = cur.fetchone()[0]
            conn.commit()
            return int(file_id)
        except Exception as exc:
            conn.rollback()
            if getattr(exc, "pgcode", None) == "23505":
                raise PhysicalIdentityConflict(
                    "legacy uniqueness constraint conflicts with physical identity; "
                    "reconcile source mapping/schema before retry") from exc
            raise

    def _identity(self, procurement_id, file_id):
        if procurement_id is None or not isinstance(file_id, int) or file_id <= 0:
            raise PhysicalIdentityConflict("registered document_files.id required")
        return file_id, procurement_id, self.pipeline_generation

    def get_file_status(self, procurement_id, table_source, file_name, url_hash, physical_download_key=None, source_id=None, *, file_id=None):
        identity = self._identity(procurement_id, file_id)
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT f.download_status, f.local_path, f.physical_download_key,
                              EXISTS (SELECT 1 FROM document_files other
                                      WHERE other.local_path=f.local_path AND other.id<>f.id
                                        AND f.local_path IS NOT NULL),
                              f.canonical_source_document_id, f.url_hash
                       FROM document_files f
                       WHERE f.id=%s AND f.procurement_id=%s AND f.pipeline_generation=%s""",
                    identity)
                row = cur.fetchone()
                if row is None:
                    raise PhysicalIdentityConflict("registered file is missing")
            conn.commit()
            return tuple(row)
        except Exception:
            conn.rollback()
            raise

    def _write_one(self, sql, params):
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                if cur.rowcount != 1:
                    raise PhysicalIdentityConflict("expected exactly one registered file row")
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def mark_file_status(self, procurement_id, table_source, file_name, url_hash,
                         status, worker_id=None, *, file_id=None):
        self._write_one(
            """UPDATE document_files SET download_status=%s, worker_id=COALESCE(%s,worker_id)
               WHERE id=%s AND procurement_id=%s AND pipeline_generation=%s""",
            (status.upper(), worker_id, *self._identity(procurement_id, file_id)))

    def finalize_download_status(self, procurement_id, table_source, file_name, url_hash,
                                 success, error_message=None, local_path=None, *, file_id=None):
        from pathlib import Path
        size = None
        if success:
            if not local_path or not Path(local_path).is_file():
                raise PhysicalIdentityConflict("completed file requires existing local artifact")
            size = Path(local_path).stat().st_size
            if size <= 0:
                raise PhysicalIdentityConflict("completed file is empty")
        self._write_one(
            """UPDATE document_files SET download_status=%s, error_message=%s,
                      local_path=COALESCE(%s,local_path), file_size_bytes=COALESCE(%s,file_size_bytes),
                      downloaded_at=CASE WHEN %s THEN COALESCE(downloaded_at,NOW()) ELSE downloaded_at END
               WHERE id=%s AND procurement_id=%s AND pipeline_generation=%s""",
            ("COMPLETED" if success else "FAILED", error_message,
             str(local_path) if local_path else None, size, success,
             *self._identity(procurement_id, file_id)))

    def promote_verified_existing(self, procurement_id, file_name, *, local_path, file_id,
                                  canonical_source_document_id, physical_download_key,
                                  url_hash, expected_local_path):
        """Promote a verified artifact only if its registered V5 identity is unchanged."""
        from pathlib import Path
        path = Path(local_path)
        if not path.is_file() or path.stat().st_size <= 0:
            raise PhysicalIdentityConflict("verified retained file is missing or empty")
        self._write_one(
            """UPDATE document_files SET download_status='COMPLETED', local_path=%s,
                      file_size_bytes=%s, downloaded_at=COALESCE(downloaded_at,NOW())
               WHERE id=%s AND procurement_id=%s AND pipeline_generation=%s
                 AND canonical_source_document_id=%s AND physical_download_key=%s
                 AND url_hash=%s AND local_path=%s AND local_deleted_at IS NULL
                 AND download_status IN ('FAILED','COMPLETED')""",
            (str(path), path.stat().st_size, file_id, procurement_id, self.pipeline_generation,
             canonical_source_document_id, physical_download_key, url_hash, expected_local_path))

    def record_download_attempt(self, queue_id, procurement_id, source_url, url_hash,
                                attempt_number, result, error_class=None, http_status=None,
                                bytes_received=None, duration_ms=None, started_at=None,
                                finished_at=None, *, file_id=None):
        self._write_one(
            """INSERT INTO download_attempts
               (queue_id, procurement_id, file_id, source_url, url_hash, attempt_number,
                started_at, finished_at, http_status, error_class, bytes, latency, result,
                duration_ms, bytes_received, pipeline_generation)
               SELECT %s, f.procurement_id, f.id, %s, %s, %s,
                      COALESCE(%s,NOW()), COALESCE(%s,NOW()), %s, %s, %s, %s, %s,
                      %s, %s, f.pipeline_generation
               FROM document_files f
               WHERE f.id=%s AND f.procurement_id=%s AND f.pipeline_generation=%s""",
            (queue_id, source_url, url_hash, attempt_number, started_at, finished_at,
             http_status, error_class, bytes_received,
             duration_ms / 1000.0 if duration_ms is not None else None,
             result, duration_ms, bytes_received, *self._identity(procurement_id, file_id)))
