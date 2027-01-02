import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from tender_documents_research.document_processor.daemon import DocumentProcessorDaemon
from tender_documents_research.document_processor.backends.factory import (
    create_processing_backend, STAGE4_ARTIFACT_GENERATION, _verify_stage4_identity_schema,
)
from tender_documents_research.document_processor.http_client import HttpFileClient
from tender_documents_research.document_processor.backends.queue_repository import (
    S13V2QueueRepository, PIPELINE_DOWNLOAD_ONLY,
)


class DownloadOnlyStage4Tests(unittest.TestCase):
    def make_daemon(self, path):
        daemon = DocumentProcessorDaemon.__new__(DocumentProcessorDaemon)
        daemon.download_only = True
        daemon.logger = Mock()
        daemon.pipeline = Mock()
        daemon.pipeline.prefetch_task.return_value = type("Batch", (), {
            "files": [path], "failed_count": 0, "failures": [], "attempted_count": 1,
        })()
        daemon.s13_backend = type("Backend", (), {"queue": Mock()})()
        daemon.s13_pipeline = Mock()
        daemon.match_engine = Mock()
        return daemon

    def task(self):
        return dict(id=71, procurement_id=19, source_table="reestr_contract_44_fz",
                    contract_number="C-19", pipeline_generation=PIPELINE_DOWNLOAD_ONLY,
                    research_action="DOWNLOAD_ONLY", claim_token="claim-71")

    def test_skip_list_records_reason_and_keeps_xml_for_content_routing(self):
        from tender_documents_research.document_processor.file_skip_list import filter_links
        links = [
            ("https://example.test/contract.pdf", "Печатная форма контракта.pdf", 11, "a" * 64),
            ("https://example.test/estimate.xml", "Смета.xml", 12, "b" * 64),
        ]
        kept, skipped, decisions = filter_links(links, include_decisions=True)
        self.assertEqual(skipped, 1)
        self.assertEqual(kept, [links[1]])
        self.assertEqual(decisions[0]["reason"], "SKIP_NAME_PREFIX")
        self.assertEqual(decisions[0]["source_document_id"], 11)
        self.assertEqual(len(decisions[0]["url_sha256"]), 64)

    def test_v5_zip_bounds_physical_name_and_preserves_logical_identity(self):
        import zipfile
        from tender_documents_research.document_processor.archive_extractor import ArchiveExtractor
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive_path = root / "source.zip"
            long_a = "x" * 260 + "A.pdf"
            long_b = "x" * 260 + "B.pdf"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(long_a, b"a")
                archive.writestr(long_b, b"b")
            extractor = ArchiveExtractor(Mock())
            extracted = extractor.extract_recursive(archive_path, root / "out", isolate_nested=True)
            self.assertEqual(len(extracted), 2)
            names = [path.name for path in extracted]
            self.assertEqual(len(set(names)), 2)
            self.assertTrue(all(len(name.encode("utf-8")) <= 220 for name in names))
            logical = [extractor.original_member_name(path) for path in extracted]
            self.assertEqual(set(logical), {long_a, long_b})
            from tender_documents_research.document_processor.downloader import Downloader
            child_keys = {Downloader._child_url_hash("parent", path, root,
                logical_member_path=extractor.original_member_path(path)) for path in extracted}
            self.assertEqual(len(child_keys), 2)

    def test_internal_filestore_source_url_is_sent_unchanged(self):
        from tender_documents_research.document_processor.documentation_links_loader import (
            SourceLinksRepository,
        )

        source_url = (
            "https://int.zakupki.gov.ru/filestore/public/contract-v1/files/uid/document.pdf"
        )
        source_document_id = 9142
        physical_key = SourceLinksRepository.v5_physical_key(
            "links_documentation_44_fz", source_document_id, source_url
        )
        source_identity = (source_document_id, physical_key)

        client = HttpFileClient(None, None, Mock())
        response = object()
        client.session.request = Mock(return_value=response)
        with patch(
            "tender_documents_research.document_processor.http_start_boundary.request_context"
        ) as request_context:
            actual = client._request("GET", source_url, eis_url=source_url, stream=True)

        self.assertIs(actual, response)
        client.session.request.assert_called_once_with(
            "GET",
            source_url,
            stream=True,
        )
        request_context.assert_called_once_with("DOWNLOAD", source_url)
        self.assertEqual(source_url.split("/", 3)[2], "int.zakupki.gov.ru")
        self.assertEqual(
            source_identity,
            (
                source_document_id,
                SourceLinksRepository.v5_physical_key(
                    "links_documentation_44_fz", source_document_id, source_url
                ),
            ),
        )

    def test_http_local_write_failure_is_not_downgraded_to_transport_miss(self):
        client = HttpFileClient(None, None, Mock())
        response = MagicMock()
        response.status_code = 200
        response.ok = True
        response.__enter__.return_value = response
        response.headers = {"Content-Type": "application/pdf"}
        client._request = Mock(return_value=response)
        client._write_response = Mock(side_effect=OSError("disk full"))
        with self.assertRaisesRegex(OSError, "disk full"):
            client.try_download_direct(Path("/tmp"), "https://example.test/document.pdf")
        client._request.assert_called_once()

    def test_archive_payload_validation_rejects_html_and_checks_zip_integrity(self):
        import zipfile
        from tender_documents_research.document_processor.file_validator import validate_downloaded_payload
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            html = root / "expected.zip"
            html.write_text("<!doctype html><html><body>access denied</body></html>", encoding="utf-8")
            self.assertEqual(validate_downloaded_payload(html)[0], False)
            self.assertIn("HTML response", validate_downloaded_payload(html)[1])

            good = root / "good.zip"
            with zipfile.ZipFile(good, "w") as archive:
                archive.writestr("document.txt", "expected archive")
            self.assertEqual(validate_downloaded_payload(good)[0], True)

            bad = root / "bad.zip"
            bad.write_bytes(b"PK\x03\x04not a complete zip payload")
            self.assertEqual(validate_downloaded_payload(bad)[0], False)

    def test_recovery_split_zip_entry_skips_standalone_crc_until_complete_set(self):
        import zipfile
        from tender_documents_research.document_processor.downloader import Downloader
        from tender_documents_research.document_processor.file_validator import validate_downloaded_payload
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            entry = root / "estimate.zip"
            with zipfile.ZipFile(entry, "w") as archive:
                archive.writestr("estimate.txt", "split archive payload")
            damaged = entry.read_bytes().replace(b"payload", b"payloae")
            entry.write_bytes(damaged)
            volume = root / "estimate.z01"
            volume.write_bytes(b"PK\x03\x04split volume")
            self.assertFalse(validate_downloaded_payload(entry)[0])
            self.assertTrue(Downloader._is_recovery_split_zip_entry(
                entry.name, [entry.name, volume.name]))
            self.assertFalse(Downloader._is_recovery_split_zip_entry(
                entry.name, [entry.name, "another.z01"]))
            self.assertTrue(validate_downloaded_payload(
                entry, multipart_volume=True)[0])

    def test_secondary_archive_volume_is_validated_without_independent_extraction(self):
        from tender_documents_research.document_processor.file_validator import validate_downloaded_payload
        with tempfile.TemporaryDirectory() as tmp:
            volume = Path(tmp) / "set.part2.rar"
            volume.write_bytes(b"continuation-volume-bytes")
            valid, reason = validate_downloaded_payload(volume, multipart_volume=True)
            self.assertTrue(valid, reason)
            html = Path(tmp) / "set.part3.rar"
            html.write_text("<html>login required</html>", encoding="utf-8")
            self.assertFalse(validate_downloaded_payload(html, multipart_volume=True)[0])

    def test_html_content_type_is_rejected_for_expected_archive_even_on_file_html_url(self):
        client = HttpFileClient(None, None, Mock())
        response = MagicMock()
        response.status_code = 200
        response.ok = True
        response.__enter__.return_value = response
        response.headers = {"Content-Type": "text/html", "Content-Length": "34223"}
        client._request = Mock(return_value=response)
        client._write_response = Mock()
        result = client.try_download_direct(
            Path("/tmp"), "https://zakupki.gov.ru/44fz/filestore/public/1.0/download/priz/file.html?uid=redacted",
            "approved-document.zip")
        self.assertIsNone(result)
        client._write_response.assert_not_called()

    def test_html_archive_response_never_records_success_and_retains_source_identity(self):
        from tender_documents_research.document_processor.downloader import Downloader
        from tender_documents_research.document_processor.archive_extractor import ArchiveExtractor
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            downloader = Downloader.__new__(Downloader)
            downloader.logger = Mock()
            downloader.archive_extractor = ArchiveExtractor(downloader.logger)
            downloader.approved_storage_root = root
            downloader.state_repo = Mock()
            downloader.state_repo.strict_download_identity = False
            downloader.state_repo.ensure_download_file.return_value = 81
            downloader.state_repo.get_file_status.return_value = None
            downloader.http_client = Mock()
            downloader.http_client.sanitize_name.side_effect = lambda value: value
            downloader.http_client.predict_filename.return_value = "file.html"
            attempts = []

            def html_response(task_dir, url, suggested):
                target = task_dir / "approved.zip"
                target.write_text("<html>source error</html>", encoding="utf-8")
                return target

            downloader._download_single = Mock(side_effect=html_response)
            source_url = "https://zakupki.gov.ru/44fz/filestore/public/1.0/download/priz/file.html?uid=redacted"
            source_id, physical_key = 991, "v5-physical-key"
            files, failure, returned_id, returned_key, _ = downloader._process_single_link(
                77, root / "source-token", source_url, "approved.zip", 19,
                "reestr_contract_44_fz", None, None, source_id=12,
                canonical_source_document_id=source_id, physical_download_key=physical_key)
            self.assertEqual(files, [])
            self.assertIsNotNone(failure)
            self.assertIn("HTML response", failure.error_message)
            self.assertEqual((returned_id, returned_key), (source_id, physical_key))
            statuses = [call.args[5] for call in downloader.state_repo.record_download_attempt.call_args_list]
            self.assertEqual(statuses, ["FAILED", "FAILED"])
            self.assertNotIn("SUCCESS", statuses)
            downloader.state_repo.finalize_download_status.assert_called_once()
            self.assertFalse(downloader.state_repo.finalize_download_status.call_args.args[4])
            self.assertEqual(downloader._download_single.call_count, 2)

    def test_completed_archive_reuse_requires_valid_payload(self):
        from tender_documents_research.document_processor.downloader import Downloader
        from tender_documents_research.document_processor.archive_extractor import ArchiveExtractor
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            downloader = Downloader.__new__(Downloader)
            downloader.logger = Mock()
            downloader.archive_extractor = ArchiveExtractor(downloader.logger)
            downloader.approved_storage_root = root
            valid = root / "valid.zip"
            with zipfile.ZipFile(valid, "w") as archive:
                archive.writestr("item.txt", "ok")
            invalid = root / "invalid.zip"
            invalid.write_text("<html>not an archive</html>", encoding="utf-8")
            self.assertTrue(downloader._is_reusable_local_path(valid))
            self.assertFalse(downloader._is_reusable_local_path(invalid))

    def test_empty_archive_member_keeps_failed_v5_identity_but_does_not_fail_batch(self):
        import hashlib
        import zipfile
        from tender_documents_research.document_processor.archive_extractor import ArchiveExtractor
        from tender_documents_research.document_processor.downloader import Downloader

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive_path = root / "source.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("empty.docx", b"")
                archive.writestr("estimate.pdf", b"valid fixture")
            downloader = Downloader.__new__(Downloader)
            downloader.base_dir = root / "downloads"
            downloader.logger = Mock()
            downloader.archive_extractor = ArchiveExtractor(downloader.logger)
            downloader.yandex_client = Mock()
            downloader.yandex_client.build_remote_dir_and_prefix.return_value = (None, None)
            downloader.state_repo = Mock(strict_download_identity=True)
            downloader.state_repo.ensure_download_file.return_value = 901
            source_url = "https://fixture.invalid/source.zip"
            source_id = 12345
            physical_key = "v5-archive-key"
            url_hash = hashlib.sha256(source_url.encode("utf-8")).hexdigest()
            downloader._process_single_link = Mock(return_value=(
                [archive_path], None, source_id, physical_key, url_hash))

            result = downloader.download_and_extract(
                task_id=88,
                links=[(source_url, "source.zip", source_id, physical_key)],
                table_source="links_documentation_44_fz",
                procurement_id=489683,
                source_id=777,
            )

            self.assertEqual([path.name for path in result.files], ["estimate.pdf"])
            self.assertEqual(result.downloaded_count, 1)
            self.assertEqual(result.metrics["documents_ready_for_parsing"], 1)
            finalizations = downloader.state_repo.finalize_download_status.call_args_list
            self.assertEqual(sum(call.args[4] is True for call in finalizations), 2)
            self.assertEqual(sum(call.args[4] is False for call in finalizations), 1)
            self.assertTrue(any("empty archive member" in str(call.args) for call in finalizations))

    def test_download_only_marks_parse_readiness_without_calling_parser(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "one.pdf"
            path.write_bytes(b"fixture")
            daemon = self.make_daemon(path)
            daemon._process_s13v2_task(self.task())
            call = daemon.s13_backend.queue.mark_download_terminal.call_args
            self.assertEqual(call.args, (71, "claim-71", "COMPLETED", 1, None))
            self.assertFalse(call.kwargs["retryable"])
            daemon.s13_backend.queue.record_download_telemetry_sample.assert_called_once()
            sample = daemon.s13_backend.queue.record_download_telemetry_sample.call_args.args[2]
            self.assertIn("cpu_percent", sample)
            self.assertIn("crm_select1_ms", sample)
            daemon.s13_pipeline.process_task.assert_not_called()
            daemon.match_engine.process_text.assert_not_called()

    def test_factory_selects_v5_artifact_namespace_and_existing_stage4_queue(self):
        with patch.dict("os.environ", {"DOCUMENT_PROCESSING_MODE": "DOWNLOAD_ONLY"}), patch(
            "tender_documents_research.document_processor.backends.factory._verify_s13_connection"
        ), patch(
            "tender_documents_research.document_processor.backends.factory._verify_stage4_identity_schema"
        ) as verify_schema:
            backend = create_processing_backend("S13_V4")
            verify_schema.assert_called_once_with(backend.queue)
        self.assertIsInstance(backend.queue, S13V2QueueRepository)
        self.assertEqual(backend.queue.pipeline_generation(), PIPELINE_DOWNLOAD_ONLY)
        self.assertEqual(backend.state.pipeline_generation, STAGE4_ARTIFACT_GENERATION)
        self.assertEqual(backend.results.pipeline_generation, STAGE4_ARTIFACT_GENERATION)
        self.assertTrue(callable(backend.queue.mark_download_terminal))

    def test_v5_schema_guard_fails_closed_before_claim(self):
        queue = Mock()
        conn = MagicMock()
        queue._get_conn.return_value = conn
        cur = conn.cursor.return_value.__enter__.return_value
        for row in ((0,False,True), (3,True,True), (2,True,False)):
            cur.fetchone.return_value = row
            with self.assertRaises(RuntimeError):
                _verify_stage4_identity_schema(queue)
        cur.fetchone.return_value = (3,True,False)
        _verify_stage4_identity_schema(queue)
        self.assertEqual(conn.rollback.call_count, 4)

    def test_factory_keeps_legacy_artifact_generation_for_non_stage4(self):
        with patch.dict("os.environ", {"DOCUMENT_PROCESSING_MODE": ""}), patch(
            "tender_documents_research.document_processor.backends.factory._verify_s13_connection"
        ), patch(
            "tender_documents_research.document_processor.backends.factory._verify_stage4_identity_schema"
        ) as verify_schema:
            backend = create_processing_backend("S13_V4")
        self.assertEqual(backend.state.pipeline_generation, "S13_V4_EXHAUSTIVE_CONTEXT")
        self.assertEqual(backend.results.pipeline_generation, "S13_V4_EXHAUSTIVE_CONTEXT")
        verify_schema.assert_not_called()

    def test_completion_metrics_and_claim_fence_on_actual_repository(self):
        repository = S13V2QueueRepository({}, pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.rowcount = 1
        repository._get_conn = Mock(return_value=conn)
        repository.mark_download_terminal(73, "token", "COMPLETED", 2)
        sql, params = cursor.execute.call_args.args
        for term in ("FROM download_attempts", "queue_wait_ms", "stage_elapsed_ms",
                     "network_duration_ms", "bytes_downloaded", "retry_count", "q.claim_token=%s"):
            self.assertIn(term, sql)
        self.assertEqual(params[0], 73)
        self.assertEqual(params[-1], "token")
        self.assertEqual(sql.count("%s"), len(params))
        self.assertIn("download_task_attempt_history", sql)
        self.assertIn("next_attempt_at=CASE", sql)
        conn.commit.assert_called_once()
        cursor.rowcount = 0
        with self.assertRaises(RuntimeError):
            repository.mark_download_terminal(73, "wrong-token", "COMPLETED", 2)
        conn.rollback.assert_called_once()

    def test_stage4_claim_excludes_legacy_generation(self):
        repository = S13V2QueueRepository({}, pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = []
        repository._get_conn = Mock(return_value=conn)
        self.assertEqual(repository.claim_batch(1, 10), [])
        sql, params = cursor.execute.call_args.args
        self.assertIn("q.pipeline_generation=%s", sql)
        self.assertNotIn("pipeline_generation IS NULL", sql)
        self.assertIn(PIPELINE_DOWNLOAD_ONLY, params)
        self.assertEqual(repository.reset_stale(60, 1), 0)
        self.assertEqual(repository.requeue_error_tasks(), 0)

    def test_no_links_preserves_explicit_terminal_reason(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        from tender_documents_research.document_processor.task_pipeline import NoDocumentLinksError
        daemon.pipeline.prefetch_task.side_effect = NoDocumentLinksError("no canonical links")
        daemon._process_s13v2_task(self.task())
        call = daemon.s13_backend.queue.mark_download_terminal.call_args
        self.assertEqual(call.args, (71, "claim-71", "NO_LINKS", 0, "no canonical links"))
        self.assertFalse(call.kwargs["retryable"])
        daemon.s13_pipeline.process_task.assert_not_called()

    def test_partial_batch_is_failed_not_parse_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'partial.pdf'
            path.write_bytes(b'fixture')
            daemon = self.make_daemon(path)
            batch = daemon.pipeline.prefetch_task.return_value
            batch.failed_count = 1
            batch.failures = [type('Failure', (), {'error_class': 'UNKNOWN', 'error_message': 'link exception'})()]
            daemon._process_s13v2_task(self.task())
            args = daemon.s13_backend.queue.mark_download_terminal.call_args.args
            self.assertEqual(args[:4], (71, 'claim-71', 'FAILED', 1))
            self.assertIn('link exception', args[4])
            daemon.s13_pipeline.process_task.assert_not_called()

    def test_no_target_is_not_no_links_or_parse_ready(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        from tender_documents_research.document_processor.task_pipeline import NoTargetDocumentsError
        daemon.pipeline.prefetch_task.side_effect = NoTargetDocumentsError("deferred")
        daemon._process_s13v2_task(self.task())
        call = daemon.s13_backend.queue.mark_download_terminal.call_args
        self.assertEqual(call.args, (71, "claim-71", "SKIPPED_NOT_TARGET", 0, "deferred"))
        self.assertFalse(call.kwargs["retryable"])
        daemon.s13_pipeline.process_task.assert_not_called()

    def test_canary_allowlist_is_bound_in_claim_sql(self):
        repository = S13V2QueueRepository({}, pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = []
        repository._get_conn = Mock(return_value=conn)
        with patch.dict("os.environ", {"DOWNLOAD_ONLY_PROCUREMENT_IDS": "19,20"}):
            repository.claim_batch(1, 5)
        sql, params = cursor.execute.call_args.args
        self.assertIn("q.procurement_id=ANY(%s::bigint[])", sql)
        self.assertIn([19, 20], params)
        with patch.dict("os.environ", {"DOWNLOAD_ONLY_PROCUREMENT_IDS": ""}):
            with self.assertRaises(RuntimeError):
                repository.claim_batch(1, 5)


    def test_transient_partial_download_is_requeued_without_losing_selection_or_attempt_history(self):
        repository = S13V2QueueRepository({}, pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        cur.rowcount = 1
        repository._get_conn = Mock(return_value=conn)
        repository.mark_download_terminal(73, "token", "FAILED", 1, "TRANSIENT: missing RAR volume",
                                          metrics={"source_downloaded_documents": 1}, retryable=True)
        sql, params = cur.execute.call_args.args
        self.assertIn("CASE WHEN %s AND q.attempt_count < %s THEN 'PENDING'", sql)
        self.assertIn("download_task_attempt_history", sql)
        self.assertEqual(sql.count("%s"), len(params))
        self.assertEqual(params[0], 73)
        self.assertTrue(params[1])
        self.assertEqual(params[3], "FAILED")
        self.assertTrue(params[5])
        conn.commit.assert_called_once()

    def test_task_retry_limit_is_bounded_by_configured_cap(self):
        repository = S13V2QueueRepository({}, pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        cur.rowcount = 1
        repository._get_conn = Mock(return_value=conn)
        with patch.dict("os.environ", {"DOWNLOAD_ONLY_MAX_TASK_ATTEMPTS": "2"}):
            repository.mark_download_terminal(73, "token", "FAILED", 0, "TRANSIENT",
                                              retryable=True)
        sql, params = cur.execute.call_args.args
        self.assertIn("q.attempt_count < %s", sql)
        self.assertEqual(params[0], 73)
        self.assertEqual(params[2], 2)
        self.assertEqual(params[5], 2)
        self.assertEqual(params[7], 2)

    def test_expired_claim_recovery_keeps_allowlist_and_admission_fence(self):
        repository = S13V2QueueRepository({}, pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        cur.fetchall.return_value = []
        repository._get_conn = Mock(return_value=conn)
        with patch.dict("os.environ", {"DOWNLOAD_ONLY_PROCUREMENT_IDS": "19,20"}):
            repository.claim_batch(8, 25)
        recovery_sql, recovery_params = cur.execute.call_args_list[0].args
        self.assertIn("q.pipeline_generation=%s", recovery_sql)
        self.assertIn("q.category_context->>'admission_state'='ELIGIBLE'", recovery_sql)
        self.assertIn("q.procurement_id=ANY(%s::bigint[])", recovery_sql)
        self.assertIn([19, 20], recovery_params)
        self.assertIn("download_task_attempt_history", recovery_sql)
        self.assertEqual(recovery_sql.count("%s"), len(recovery_params))

    def test_telemetry_write_is_claim_fenced(self):
        repository = S13V2QueueRepository({}, pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        cur.rowcount = 1
        repository._get_conn = Mock(return_value=conn)
        repository.record_download_telemetry_sample(73, "token", {"cpu_percent": 1.0})
        sql, params = cur.execute.call_args.args
        self.assertIn("download_telemetry_samples", sql)
        self.assertIn("claim_token=%s", sql)
        self.assertEqual(sql.count("%s"), len(params))
        conn.commit.assert_called_once()

    def test_permanent_corrupt_archive_failure_does_not_retry_or_stop_other_tasks(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        batch = daemon.pipeline.prefetch_task.return_value
        batch.files = []
        batch.failed_count = 1
        batch.failures = [type("Failure", (), {"error_class": "PERMANENT",
                                                "error_message": "archive validation failed"})()]
        daemon._process_download_only(self.task())
        call = daemon.s13_backend.queue.mark_download_terminal.call_args
        self.assertEqual(call.args[2], "FAILED")
        self.assertFalse(call.kwargs["retryable"])
        self.assertFalse(getattr(daemon, "_download_only_halted", False))

    def test_transient_download_failure_is_retryable_and_other_tasks_can_continue(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        batch = daemon.pipeline.prefetch_task.return_value
        batch.files = []
        batch.failed_count = 1
        batch.failures = [type("Failure", (), {"error_class": "TRANSIENT",
                                                "error_message": "connection reset"})()]
        daemon._process_download_only(self.task())
        call = daemon.s13_backend.queue.mark_download_terminal.call_args
        self.assertEqual(call.args[2], "FAILED")
        self.assertTrue(call.kwargs["retryable"])
        self.assertFalse(getattr(daemon, "_download_only_halted", False))
        daemon.s13_backend.queue.record_download_telemetry_sample.assert_called()

    def test_terminal_write_logs_original_exception_with_loguru_exception_context(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        failure = RuntimeError("terminal write")
        failure.pgcode = "40001"
        daemon.s13_backend.queue.mark_download_terminal.side_effect = failure

        daemon._process_download_only(self.task())

        self.assertTrue(daemon._download_only_halted)
        daemon.logger.opt.assert_called_once_with(exception=True)
        logged = daemon.logger.opt.return_value.critical.call_args
        self.assertIn("RuntimeError", logged.args[1])
        self.assertIn("40001", logged.args[2])

    def test_queue_write_preserves_primary_error_when_rollback_fails(self):
        repository = S13V2QueueRepository({}, pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = Mock()
        cur = Mock()
        cur.__enter__ = Mock(return_value=cur)
        cur.__exit__ = Mock(return_value=False)
        conn.cursor.return_value = cur
        primary = RuntimeError("primary SQL failure")
        cur.execute.side_effect = primary
        conn.rollback.side_effect = OSError("rollback connection failure")
        repository._get_conn = Mock(return_value=conn)

        with self.assertRaises(RuntimeError) as raised:
            repository.mark_download_terminal(73, "token", "COMPLETED", 2)

        self.assertIs(raised.exception, primary)
        self.assertTrue(any("rollback connection failure" in note for note in getattr(primary, "__notes__", [])))

    def test_telemetry_failure_halts_future_claims_and_terminal_write_failure_is_contained(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        daemon.s13_backend.queue.record_download_telemetry_sample.side_effect = RuntimeError("db telemetry write")
        daemon._process_download_only(self.task())
        self.assertTrue(daemon._download_only_halted)
        daemon.s13_backend.queue.mark_download_terminal.assert_called_once()

        daemon = self.make_daemon(Path("/tmp/unused"))
        daemon.s13_backend.queue.mark_download_terminal.side_effect = RuntimeError("terminal write")
        daemon._process_download_only(self.task())
        self.assertTrue(daemon._download_only_halted)

    def test_systemic_failure_halts_worker_claim_loop(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        daemon.pipeline.prefetch_task.side_effect = RuntimeError("manifest checksum mismatch")
        daemon._process_download_only(self.task())
        self.assertTrue(daemon._download_only_halted)
        daemon.s13_backend.queue.mark_download_terminal.assert_called_once()

    def test_legacy_task_never_runs_in_stage4_mode(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        daemon._process_s13v2_task(dict(self.task(), pipeline_generation="S13_V2"))
        daemon.pipeline.prefetch_task.assert_not_called()


if __name__ == "__main__":
    unittest.main()
