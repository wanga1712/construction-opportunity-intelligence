import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

from tender_documents_research.document_processor.downloader import Downloader
from tender_documents_research.document_processor.archive_extractor import ArchiveExtractor
from tender_documents_research.document_processor.file_validator import validate_open


class Stage4PhysicalIdentityTests(unittest.TestCase):
    def make_downloader(self, base, payloads):
        d = Downloader.__new__(Downloader)
        d.base_dir = Path(base)
        d.logger = Mock()
        d.state_repo = None
        d.yandex_client = Mock()
        d.yandex_client.build_remote_dir_and_prefix.return_value = (None, "")
        d.contract_locator = Mock()
        d.archive_extractor = ArchiveExtractor(d.logger)
        d._process_single_link = lambda task_id, target_dir, url, name, tender_id, table_source, remote_dir, safe_prefix, source_id, canonical_id, physical_key: self._save_link(
            target_dir, url, name, canonical_id, physical_key, payloads)
        return d

    @staticmethod
    def _save_link(target_dir, url, name, canonical_id, physical_key, payloads):
        target_dir.mkdir(parents=True, exist_ok=True)
        path = target_dir / name
        path.write_bytes(payloads[url])
        import hashlib
        return [path], None, canonical_id, physical_key, hashlib.sha256(url.encode()).hexdigest()

    @staticmethod
    def archive(files):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            for name, body in files.items():
                zf.writestr(name, body)
        return buf.getvalue()

    def run_links(self, root, links, payloads):
        d = self.make_downloader(root, payloads)
        return d.download_and_extract(91, links)

    def test_same_name_different_zip_contents_keep_physical_identity(self):
        first = self.archive({"nested/same.txt": b"alpha"})
        second = self.archive({"nested/same.txt": b"bravo"})
        payloads = {"url-a": first, "url-b": second}
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_links(tmp, [("url-a", "package.zip", 101, "phys-A"),
                                          ("url-b", "package.zip", 102, "phys-B")], payloads)
            self.assertEqual(len(result.files), 2)
            self.assertNotEqual(result.files[0].parent, result.files[1].parent)
            self.assertEqual({p.read_bytes() for p in result.files}, {b"alpha", b"bravo"})
            self.assertEqual(result.metrics["archives"], 2)
            self.assertEqual(result.metrics["unique_nested_files"], 2)

    def test_identical_archives_are_saved_separately_and_counted_by_checksum(self):
        content = self.archive({"same.txt": b"same bytes"})
        payloads = {"url-a": content, "url-b": content}
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_links(tmp, [("url-a", "package.zip", 201, "phys-A"),
                                          ("url-b", "package.zip", 202, "phys-B")], payloads)
            self.assertEqual(len({p.parent for p in result.files}), 2)
            self.assertEqual([p.read_bytes() for p in result.files], [b"same bytes", b"same bytes"])
            self.assertEqual(result.metrics["unique_nested_files"], 1)
            self.assertEqual(result.metrics["repeated_nested_files"], 1)

    def test_multipart_rar_volumes_share_directory_without_colliding_with_single_rar(self):
        links = [("url-single", "bundle.rar", 300, "single"),
                 ("url-part1", "bundle.part1.rar", 301, "volume-1"),
                 ("url-part2", "bundle.part2.rar", 302, "volume-2")]
        dirs = Downloader._link_storage_dirs(Path("/tmp/task"), links)
        self.assertNotEqual(dirs[0], dirs[1])
        self.assertEqual(dirs[1], dirs[2])
        payloads = {"url-single": b"single-rar", "url-part1": b"rar-part-1", "url-part2": b"rar-part-2"}
        with tempfile.TemporaryDirectory() as tmp:
            d = self.make_downloader(tmp, payloads)
            seen_groups = []
            def fake_unrar(cmd, check, stdout, stderr):
                archive_dir = Path(cmd[4]).parent
                seen_groups.append({p.name for p in archive_dir.iterdir() if p.is_file()})
                out = Path(cmd[5].rstrip("/")) / "joined.txt"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(b"joined volumes")
                return type("Result", (), {"returncode": 0, "stderr": b""})()
            with patch("tender_documents_research.document_processor.archive_extractor.subprocess.run", side_effect=fake_unrar):
                result = d.download_and_extract(92, links)
            self.assertEqual(set(map(frozenset, seen_groups)), {
                frozenset({"bundle.rar"}),
                frozenset({"bundle.part1.rar", "bundle.part2.rar"}),
            })
            self.assertEqual(len(result.files), 2)
            self.assertEqual(result.metrics["archives"], 2)

    def test_identical_duplicate_multipart_sets_extract_without_merging_source_identity(self):
        links = [
            ("url-a1", "Project.part1.rar", 501, "physical-a1"),
            ("url-a2", "Project.part2.rar", 502, "physical-a2"),
            ("url-b1", "Project.part1.rar", 503, "physical-b1"),
            ("url-b2", "Project.part2.rar", 504, "physical-b2"),
        ]
        payloads = {
            "url-a1": b"identical-volume-1", "url-b1": b"identical-volume-1",
            "url-a2": b"identical-volume-2", "url-b2": b"identical-volume-2",
        }
        with tempfile.TemporaryDirectory() as tmp:
            d = self.make_downloader(tmp, payloads)
            calls = []
            def fake_unrar(cmd, check, stdout, stderr):
                archive = Path(cmd[4])
                calls.append((archive.name, archive.parent, {x.name for x in archive.parent.iterdir()}))
                out = Path(cmd[5].rstrip("/")) / "member.txt"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(b"same nested member")
                return type("Result", (), {"returncode": 0, "stderr": b""})()
            with patch("tender_documents_research.document_processor.archive_extractor.subprocess.run", side_effect=fake_unrar):
                result = d.download_and_extract(93, links)
            self.assertEqual(len(calls), 2)
            self.assertEqual([x[2] for x in calls], [
                {"Project.part1.rar", "Project.part2.rar"},
                {"Project.part1.rar", "Project.part2.rar"},
            ])
            self.assertNotEqual(calls[0][1], calls[1][1])
            self.assertEqual(len(result.files), 2)
            self.assertNotEqual(result.files[0].parent, result.files[1].parent)
            source_files = list((Path(tmp) / "93" / "sources").glob("*/Project.part*.rar"))
            self.assertEqual(len(source_files), 4)
            self.assertEqual(len({x.parent for x in source_files}), 4)
            self.assertEqual(result.metrics["unique_nested_files"], 1)
            self.assertEqual(result.metrics["repeated_nested_files"], 1)

    def test_successful_rar_retry_returns_previously_extracted_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "bundle.rar"
            source.write_bytes(b"rar")
            dest = root / "isolated"
            extractor = ArchiveExtractor(Mock())
            calls = []
            def fake_unrar(cmd, check, stdout, stderr):
                calls.append(cmd)
                output = Path(cmd[5].rstrip("/")) / "member.pdf"
                output.parent.mkdir(parents=True, exist_ok=True)
                if len(calls) == 1:
                    output.write_bytes(b"member")
                return type("Result", (), {"returncode": 0, "stderr": b""})()
            with patch("tender_documents_research.document_processor.archive_extractor.subprocess.run", side_effect=fake_unrar):
                first = extractor.extract_recursive(source, dest, isolate_nested=True)
                second = extractor.extract_recursive(source, dest, isolate_nested=True)
            self.assertEqual(first, second)
            self.assertEqual([p.read_bytes() for p in second], [b"member"])

    def test_failed_rar_retry_does_not_accept_preexisting_partial_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "bundle.rar"
            source.write_bytes(b"rar")
            dest = root / "isolated"
            member_dir = dest / "members"
            member_dir.mkdir(parents=True)
            (member_dir / "partial.pdf").write_bytes(b"partial")
            extractor = ArchiveExtractor(Mock())
            failed = type("Result", (), {"returncode": 3, "stderr": b"bad archive"})()
            with patch("tender_documents_research.document_processor.archive_extractor.subprocess.run", return_value=failed):
                with self.assertRaises(ValueError):
                    extractor.extract_recursive(source, dest, isolate_nested=True)

    def test_gsfx_nested_in_zip_remains_native_ready_document(self):
        gsfx = self.archive({"Data.xml": "<Estimate/>".encode()})
        outer = self.archive({"estimates/cost.gsfx": gsfx})
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_links(tmp, [("url-zip", "estimates.zip", 401, "phys-zip")], {"url-zip": outer})
            self.assertEqual(len(result.files), 1)
            self.assertEqual(result.files[0].suffix.lower(), ".gsfx")
            self.assertTrue(validate_open(result.files[0], Mock()))
            self.assertEqual(result.metrics["documents_ready_for_parsing"], 1)
            self.assertEqual(result.metrics["unique_nested_files"], 1)


    def test_completed_source_reuses_by_canonical_identity_after_key_format_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            saved = root / "old-layout" / "same.pdf"
            saved.parent.mkdir(parents=True)
            saved.write_bytes(b"already saved")
            target = root / "new-layout"
            d = Downloader.__new__(Downloader)
            d.logger = Mock()
            d.approved_storage_root = root
            d.http_client = Mock()
            d.http_client.sanitize_name.side_effect = lambda value: value
            d.http_client.predict_filename.return_value = "same.pdf"
            d.state_repo = Mock()
            d.state_repo.get_file_status.return_value = ("COMPLETED", str(saved), "old-opaque-key", False, 77)
            d.state_repo.ensure_download_file.return_value = None
            d.state_repo.record_download_attempt.return_value = None
            d._is_reusable_local_path = lambda path: Path(path).is_file() and Path(path).stat().st_size > 0

            files, failure, canonical, physical, url_hash = Downloader._process_single_link(
                d, 99, target, "http://example.test/same.pdf", "same.pdf", 12, "source_table",
                None, None, None, 77, "new-url-hash")

            self.assertIsNone(failure)
            self.assertEqual(canonical, 77)
            self.assertEqual(physical, "new-url-hash")
            self.assertEqual(files[0].read_bytes(), b"already saved")
            self.assertEqual(files[0].parent, target)
            d.state_repo.record_download_attempt.assert_called_once()
            d.state_repo.mark_file_status.assert_not_called()

    def test_shared_legacy_path_is_held_without_network_or_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            saved = root / "old-layout" / "same.zip"
            saved.parent.mkdir(parents=True)
            saved.write_bytes(b"ambiguous retained bytes")
            target = root / "new-layout"
            d = Downloader.__new__(Downloader)
            d.logger = Mock()
            d.approved_storage_root = root
            d.http_client = Mock()
            d.http_client.sanitize_name.side_effect = lambda value: value
            d.http_client.predict_filename.return_value = "same.zip"
            d.state_repo = Mock()
            d.state_repo.get_file_status.return_value = ("COMPLETED", str(saved), "phys-A", True, 78)
            d.state_repo.ensure_download_file.return_value = None
            d._is_reusable_local_path = lambda path: Path(path).is_file() and Path(path).stat().st_size > 0

            files, failure, *_ = Downloader._process_single_link(
                d, 100, target, "http://example.test/same.zip", "same.zip", 12, "source_table",
                None, None, None, 78, "phys-B")

            self.assertEqual(files, [])
            self.assertIsNotNone(failure)
            self.assertIn("shared across multiple physical identities", failure.error_message)
            d.http_client.get.assert_not_called()
            self.assertEqual(saved.read_bytes(), b"ambiguous retained bytes")
            d.state_repo.mark_file_status.assert_not_called()

if __name__ == "__main__":
    unittest.main()
