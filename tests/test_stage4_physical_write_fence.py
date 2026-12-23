"""Run with S13's test Python. SQL behavior is also checked on isolated PostgreSQL."""
import io
import os
import zipfile
import unittest
from unittest.mock import MagicMock, Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory

from tender_documents_research.document_processor.downloader import Downloader
from tender_documents_research.document_processor.archive_extractor import ArchiveExtractor
from tender_documents_research.document_processor.backends.physical_state_repository import (
    PhysicalDownloadStateRepository, PhysicalIdentityConflict,
)


class PhysicalWriteFenceTests(unittest.TestCase):
    def setUp(self):
        self.repo = PhysicalDownloadStateRepository({}, "TEST")
        self.conn = MagicMock()
        self.cursor = self.conn.cursor.return_value.__enter__.return_value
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
                CONSTRAINT fixture_url_unique UNIQUE(url_hash,pipeline_generation),
                CONSTRAINT fixture_canonical_unique UNIQUE(canonical_source_document_id,pipeline_generation))""")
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

    @staticmethod
    def _zip(entries):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as archive:
            for name, body in entries.items():
                archive.writestr(name, body)
        return buf.getvalue()

    def _downloader(self, root, payload_by_directory):
        # Exercise actual Downloader methods and actual PostgreSQL writes.
        # Only HTTP transport is replaced with deterministic fixture bytes.
        d = Downloader.__new__(Downloader)
        d.base_dir = Path(root)
        d.approved_storage_root = Path(root)
        d.logger = Mock()
        d.state_repo = self.repo
        d.yandex_client = Mock()
        d.yandex_client.build_remote_dir_and_prefix.return_value = (None, "")
        d.contract_locator = Mock()
        d.archive_extractor = ArchiveExtractor(d.logger)
        d.http_client = Mock()
        d.http_client.sanitize_name.side_effect = lambda value: value
        d.http_client.predict_filename.return_value = "package.zip"

        def fixture_download(target_dir, url, filename):
            target_dir.mkdir(parents=True, exist_ok=True)
            path = target_dir / filename
            path.write_bytes(payload_by_directory[target_dir])
            return path

        d._download_single = Mock(side_effect=fixture_download)
        return d

    def _run(self, downloader, links):
        # One connection backs TEMP tables; one download thread at a time.
        with patch.dict(os.environ, {"DOWNLOAD_PARALLEL": "1",
                                     "DOCUMENT_MAX_LINKS": "0",
                                     "REPROCESS_COMPLETED": "0"}):
            return downloader.download_and_extract(
                8, links, table_source="fixture_source", procurement_id=5, source_id=11)

    def _assert_rows(self, expected_sources, expected_children, expected_attempts):
        with self.conn.cursor() as cur:
            cur.execute("""SELECT id, canonical_source_document_id, physical_download_key,
                                  local_path, file_size_bytes, download_status
                           FROM document_files ORDER BY id""")
            rows = cur.fetchall()
            cur.execute("SELECT file_id,result FROM download_attempts ORDER BY file_id,result")
            attempts = cur.fetchall()
        sources = [r for r in rows if r[1] is not None]
        children = [r for r in rows if r[1] is None]
        self.assertEqual(len(sources), expected_sources)
        self.assertEqual(len(children), expected_children)
        self.assertEqual(len({r[2] for r in rows}), len(rows))
        self.assertEqual(len({r[3] for r in rows}), len(rows))
        for row in rows:
            self.assertEqual(row[5], "COMPLETED")
            self.assertEqual(Path(row[3]).stat().st_size, row[4])
        self.assertEqual(len(attempts), expected_attempts)
        self.assertEqual({r[0] for r in attempts}, {r[0] for r in sources})
        return rows, attempts

    def test_actual_downloader_nested_members_and_reuse_old_schema(self):
        gsfx = self._zip({"Data.xml": b"<Estimate/>"})
        left = self._zip({"inner-a.zip": self._zip({"same.txt": b"alpha"}),
                          "inner-b.zip": self._zip({"same.txt": b"bravo"}),
                          "cost.gsfx": gsfx})
        right = self._zip({"same.txt": b"charlie"})
        links = [("http://fixture.invalid/a", "package.zip", 101, "phys-A"),
                 ("http://fixture.invalid/b", "package.zip", 102, "phys-B")]
        with TemporaryDirectory() as tmp:
            dirs = Downloader._link_storage_dirs(Path(tmp) / "8", links)
            d = self._downloader(tmp, dict(zip(dirs, (left, right))))
            result = self._run(d, links)
            self.assertEqual(result.failed_count, 0, result.failures)
            self.assertEqual({p.read_bytes() for p in result.files},
                             {b"alpha", b"bravo", b"charlie", gsfx})
            self.assertEqual(d._download_single.call_count, 2)
            first, _ = self._assert_rows(2, 4, 2)
            again = self._run(d, links)
            self.assertEqual(again.failed_count, 0, again.failures)
            self.assertEqual(d._download_single.call_count, 2)
            rows, attempts = self._assert_rows(2, 4, 4)
            self.assertEqual(first, rows)
            self.assertEqual(sorted(r[1] for r in attempts),
                             ["SKIPPED", "SKIPPED", "SUCCESS", "SUCCESS"])

    def test_actual_downloader_same_url_conflict_stops_before_second_http(self):
        url = "http://fixture.invalid/shared"
        links = [(url, "package.zip", 101, "phys-A"),
                 (url, "package.zip", 101, "phys-B")]
        with TemporaryDirectory() as tmp:
            dirs = Downloader._link_storage_dirs(Path(tmp) / "8", links)
            d = self._downloader(tmp, dict(zip(dirs, (
                self._zip({"same.txt": b"alpha"}), self._zip({"same.txt": b"bravo"})))))
            result = self._run(d, links)
            self.assertEqual(result.failed_count, 1)
            self.assertIn("PhysicalIdentityConflict", result.failures[0].error_message)
            self.assertEqual(d._download_single.call_count, 1)
            self._assert_rows(1, 1, 1)

    def test_actual_downloader_distinct_physical_keys_after_fixture_migration(self):
        # This changes ONLY the session TEMP table, not the real schema.
        with self.conn.cursor() as cur:
            cur.execute("""ALTER TABLE pg_temp.document_files
                           DROP CONSTRAINT fixture_url_unique,
                           DROP CONSTRAINT fixture_canonical_unique,
                           ADD UNIQUE(procurement_id,pipeline_generation,physical_download_key)""")
        self.conn.commit()
        url = "http://fixture.invalid/shared"
        links = [(url, "package.zip", 101, "phys-A"),
                 (url, "package.zip", 101, "phys-B")]
        with TemporaryDirectory() as tmp:
            dirs = Downloader._link_storage_dirs(Path(tmp) / "8", links)
            d = self._downloader(tmp, dict(zip(dirs, (
                self._zip({"same.txt": b"alpha"}), self._zip({"same.txt": b"bravo"})))))
            result = self._run(d, links)
            self.assertEqual(result.failed_count, 0, result.failures)
            self.assertEqual({p.read_bytes() for p in result.files}, {b"alpha", b"bravo"})
            self._assert_rows(2, 2, 2)


if __name__ == "__main__":
    unittest.main()
