import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock

from tender_documents_research.document_processor.daemon import DocumentProcessorDaemon


class DownloadOnlyStage4Tests(unittest.TestCase):
    def make_daemon(self):
        daemon = DocumentProcessorDaemon.__new__(DocumentProcessorDaemon)
        daemon.download_only = True
        daemon.logger = Mock()
        daemon.pipeline = Mock()
        daemon.pipeline.prefetch_task.return_value = type("Batch", (), {
            "files": [Path("/tmp/one.pdf")], "failed_count": 0,
            "failures": [], "attempted_count": 1,
        })()
        daemon.s13_backend = type("Backend", (), {"queue": Mock()})()
        daemon.s13_pipeline = Mock()
        daemon.match_engine = Mock()
        return daemon

    def test_download_only_marks_parse_readiness_without_calling_parser(self):
        daemon = self.make_daemon()
        daemon._process_s13v2_task({"id": 71, "procurement_id": 19,
                                    "source_table": "reestr_contract_44_fz",
                                    "contract_number": "C-19"})
        daemon.s13_backend.queue.mark_download_completed.assert_called_once_with(71, 1)
        daemon.s13_pipeline.process_task.assert_not_called()
        daemon.match_engine.process_text.assert_not_called()


    def test_completion_persists_stage_metrics_without_promoting_full_research(self):
        from tender_documents_research.document_processor.backends.s13_queue import S13V2QueueBackend
        repository = S13V2QueueBackend.__new__(S13V2QueueBackend)
        cursor = MagicMock()
        cursor.rowcount = 1
        conn = Mock()
        cursor.__enter__.return_value = cursor
        conn.cursor.return_value = cursor
        repository._get_conn = Mock(return_value=conn)

        repository.mark_download_completed(73, 2)

        sql = cursor.execute.call_args.args[0]
        self.assertIn("FROM download_attempts", sql)
        self.assertIn("queue_wait_ms", sql)
        self.assertIn("stage_elapsed_ms", sql)
        self.assertIn("network_duration_ms", sql)
        self.assertIn("bytes_downloaded", sql)
        self.assertIn("retry_count", sql)
        self.assertEqual(cursor.execute.call_args.args[1][-1], 2)
        conn.commit.assert_called_once()

    def test_no_links_preserves_explicit_terminal_reason(self):
        daemon = self.make_daemon()
        from tender_documents_research.document_processor.task_pipeline import NoDocumentLinksError
        daemon.pipeline.prefetch_task.side_effect = NoDocumentLinksError("no canonical links")
        daemon._process_s13v2_task({"id": 72, "procurement_id": 19,
                                    "source_table": "reestr_contract_44_fz",
                                    "contract_number": "C-19"})
        daemon.s13_backend.queue.mark_no_links.assert_called_once_with(72, "no canonical links")
        daemon.s13_pipeline.process_task.assert_not_called()


if __name__ == "__main__":
    unittest.main()
