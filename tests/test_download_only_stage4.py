import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from tender_documents_research.document_processor.daemon import DocumentProcessorDaemon
from tender_documents_research.document_processor.backends.factory import create_processing_backend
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

    def test_download_only_marks_parse_readiness_without_calling_parser(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "one.pdf"
            path.write_bytes(b"fixture")
            daemon = self.make_daemon(path)
            daemon._process_s13v2_task(self.task())
            daemon.s13_backend.queue.mark_download_terminal.assert_called_once_with(
                71, "claim-71", "COMPLETED", 1, None)
            daemon.s13_pipeline.process_task.assert_not_called()
            daemon.match_engine.process_text.assert_not_called()

    def test_factory_selects_real_stage4_repository_without_changing_file_generation(self):
        with patch.dict("os.environ", {"DOCUMENT_PROCESSING_MODE": "DOWNLOAD_ONLY"}), patch(
            "tender_documents_research.document_processor.backends.factory._verify_s13_connection"
        ):
            backend = create_processing_backend("S13_V4")
        self.assertIsInstance(backend.queue, S13V2QueueRepository)
        self.assertEqual(backend.queue.pipeline_generation(), PIPELINE_DOWNLOAD_ONLY)
        self.assertEqual(backend.state.pipeline_generation, "S13_V4_EXHAUSTIVE_CONTEXT")
        self.assertTrue(callable(backend.queue.mark_download_terminal))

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
        self.assertEqual(params[-1], "token")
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
        daemon.s13_backend.queue.mark_download_terminal.assert_called_once_with(
            71, "claim-71", "NO_LINKS", 0, "no canonical links")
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
        daemon.s13_backend.queue.mark_download_terminal.assert_called_once_with(
            71, "claim-71", "SKIPPED_NOT_TARGET", 0, "deferred")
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

    def test_legacy_task_never_runs_in_stage4_mode(self):
        daemon = self.make_daemon(Path("/tmp/unused"))
        daemon._process_s13v2_task(dict(self.task(), pipeline_generation="S13_V2"))
        daemon.pipeline.prefetch_task.assert_not_called()


if __name__ == "__main__":
    unittest.main()
