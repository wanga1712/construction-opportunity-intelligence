"""Run with S13's test Python. SQL behavior is also checked on isolated PostgreSQL."""
import os
import unittest
from unittest.mock import Mock
from pathlib import Path
from tempfile import TemporaryDirectory

from tender_documents_research.document_processor.backends.physical_state_repository import (
    PhysicalDownloadStateRepository, PhysicalIdentityConflict,
)


class PhysicalWriteFenceTests(unittest.TestCase):
    def setUp(self):
        self.repo = PhysicalDownloadStateRepository({}, "TEST")
        self.conn = Mock()
        self.cur = self.conn.cursor.return_value.__enter__ = Mock()
        self.cursor = self.cur.return_value
        self.cursor.rowcount = 1
        self.repo._conn = self.conn

    def test_status_and_attempt_writes_require_registered_id(self):
        for operation, args in [
            (self.repo.mark_file_status, (5, "source", "file", "same-url", "PENDING")),
            (self.repo.finalize_download_status, (5, "source", "file", "same-url", False)),
            (self.repo.record_download_attempt, (8, 5, "url", "same-url", 1, "FAILED")),
        ]:
            with self.assertRaises(PhysicalIdentityConflict):
                operation(*args)
            operation(*args, file_id=91)
            sql, params = self.cursor.execute.call_args.args
            self.assertEqual(params[-3:], (91, 5, "TEST"))
            self.assertIn("procurement_id=%s", sql)
        self.assertEqual(self.conn.commit.call_count, 3)

    def test_registration_never_falls_back_to_url_or_canonical(self):
        self.cursor.fetchall.return_value = []
        self.cursor.fetchone.return_value = (92,)
        self.assertEqual(self.repo.ensure_download_file(
            8, 5, "source", "url", "same-url", "same.pdf",
            canonical_source_document_id=101, physical_download_key="phys-B"), 92)
        sql_calls = [c.args[0] for c in self.cursor.execute.call_args_list]
        self.assertIn("physical_download_key=%s", sql_calls[1])
        self.assertIn("RETURNING id", sql_calls[2])
        self.assertFalse(any("WHERE url_hash=" in s for s in sql_calls))

    def test_ambiguous_physical_registry_fails_closed(self):
        self.cursor.fetchall.return_value = [(91, 101), (92, 101)]
        with self.assertRaises(PhysicalIdentityConflict):
            self.repo.ensure_download_file(8, 5, "source", "url", "same-url", "same.pdf",
                                          physical_download_key="phys-B")
        self.conn.rollback.assert_called_once()

    def test_wrong_owner_cannot_update_or_attach_attempt(self):
        self.cursor.rowcount = 0
        with self.assertRaises(PhysicalIdentityConflict):
            self.repo.record_download_attempt(8, 5, "url", "hash", 1, "FAILED", file_id=91)
        self.conn.rollback.assert_called_once()

    def test_completed_file_uses_id_and_checks_real_bytes(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "file.gsfx"
            path.write_bytes(b"fixture")
            self.repo.finalize_download_status(5, "source", "file", "same-url", True,
                                                local_path=path, file_id=92)
            self.assertEqual(self.cursor.execute.call_args.args[1][-3:], (92, 5, "TEST"))
            self.assertEqual(self.cursor.execute.call_args.args[1][3], 7)
            with self.assertRaises(PhysicalIdentityConflict):
                self.repo.finalize_download_status(5, "source", "file", "same-url", True,
                                                    local_path=path / "missing", file_id=92)


@unittest.skipUnless(os.getenv("STAGE4_ISOLATED_TEST_DSN"), "requires explicitly isolated PostgreSQL")
class PhysicalWritePostgresTests(unittest.TestCase):
    def setUp(self):
        import psycopg2
        self.conn = psycopg2.connect(os.environ["STAGE4_ISOLATED_TEST_DSN"])
        with self.conn.cursor() as cur:
            # TEMP tables shadow all production names for the entire connection.
            cur.execute("""CREATE TEMP TABLE document_files (
                id bigserial PRIMARY KEY, queue_id bigint, procurement_id bigint NOT NULL,
                source_table text, source_id bigint, url text, url_hash text, file_name text,
                download_status text, pipeline_generation text, canonical_source_document_id bigint,
                physical_download_key text, worker_id smallint, error_message text,
                local_path text, file_size_bytes bigint, downloaded_at timestamptz,
                UNIQUE(url_hash,pipeline_generation),
                UNIQUE(canonical_source_document_id,pipeline_generation))""")
            cur.execute("""CREATE TEMP TABLE download_attempts (
                queue_id bigint, procurement_id bigint, file_id bigint, source_url text,
                url_hash text, attempt_number integer, started_at timestamptz, finished_at timestamptz,
                http_status integer, error_class text, bytes bigint, latency double precision,
                result text, duration_ms integer, bytes_received bigint, pipeline_generation text)""")
        self.conn.commit()
        self.repo = PhysicalDownloadStateRepository({}, "TEST")
        self.repo._conn = self.conn

    def tearDown(self):
        self.conn.close()

    def register(self, physical, url_hash, canonical):
        return self.repo.ensure_download_file(8, 5, "source", "url", url_hash, "same.zip",
                                               canonical_source_document_id=canonical,
                                               physical_download_key=physical)

    def test_legacy_uniqueness_fails_closed_then_id_writes_isolate(self):
        first = self.register("phys-A", "same-hash", 101)
        with self.assertRaises(PhysicalIdentityConflict):
            self.register("phys-B", "same-hash", 102)
        with self.assertRaises(PhysicalIdentityConflict):
            self.register("phys-B", "other-hash", 101)
        second = self.register("phys-B", "other-hash", 102)
        self.repo.mark_file_status(5, "source", "same.zip", "same-hash", "FAILED", file_id=second)
        self.repo.record_download_attempt(8, 5, "url", "same-hash", 1, "FAILED", file_id=second)
        with self.conn.cursor() as cur:
            cur.execute("SELECT id,download_status FROM document_files ORDER BY id")
            self.assertEqual(cur.fetchall(), [(first, "PENDING"), (second, "FAILED")])
            cur.execute("SELECT file_id FROM download_attempts")
            self.assertEqual(cur.fetchall(), [(second,)])
        self.assertEqual(self.register("phys-A", "same-hash", 101), first)

if __name__ == "__main__":
    unittest.main()
