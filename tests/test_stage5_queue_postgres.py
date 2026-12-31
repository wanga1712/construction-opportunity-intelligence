from __future__ import annotations
import json
import os
import unittest
import psycopg2
from tender_documents_research.document_processor.stage5.queue_repository import Stage5ParseQueueRepository

DSN = psycopg2.extensions.parse_dsn(os.environ["STAGE5_TEST_DSN"])

class Stage5QueuePostgresTests(unittest.TestCase):
    def setUp(self):
        self.repo = Stage5ParseQueueRepository(DSN, lease_seconds=60, max_attempts=2, retry_base_seconds=1)
        with psycopg2.connect(**DSN) as conn, conn.cursor() as cur:
            cur.execute("TRUNCATE public.stage5_parse_results, public.stage5_parse_attempts, public.stage5_parse_jobs RESTART IDENTITY CASCADE")

    def test_enqueue_claim_heartbeat_complete_and_idempotency(self):
        manifest=[{"document_file_id":71,"physical_download_key":"v5:71","local_path":"/tmp/doc.xlsx"}]
        first=self.repo.enqueue(9001,"a"*64,manifest,"GOLD")
        second=self.repo.enqueue(9001,"a"*64,manifest,"GOLD")
        self.assertEqual(first["result"],"CREATED")
        self.assertEqual(second["result"],"ALREADY_EXISTS")
        job=self.repo.claim_next("test-worker")
        self.assertEqual(job["procurement_id"],9001)
        self.assertTrue(self.repo.heartbeat(job["id"],job["lease_token"]))
        result={"procurement_id":9001,"document_file_id":71,"physical_download_key":"v5:71",
          "content_sha256":"b"*64,"parser_version":"stage5-test","outcome":"REVIEW_REQUIRED","metadata":{"test":True}}
        self.assertTrue(self.repo.complete(job["id"],job["lease_token"],[result]))
        self.assertFalse(self.repo.heartbeat(job["id"],job["lease_token"]))
        self.assertEqual(self.repo.stats(),{"COMPLETED":1})
        with psycopg2.connect(**DSN) as conn, conn.cursor() as cur:
            cur.execute("SELECT outcome FROM public.stage5_parse_results WHERE procurement_id=9001")
            self.assertEqual(cur.fetchone()[0],"REVIEW_REQUIRED")

    def test_retry_history_and_expired_lease_recovery(self):
        self.repo.enqueue(9002,"c"*64,[],"SILVER")
        first=self.repo.claim_next("worker-a")
        self.assertTrue(self.repo.fail(first["id"],first["lease_token"],"TEMPORARY","test"))
        with psycopg2.connect(**DSN) as conn, conn.cursor() as cur:
            cur.execute("UPDATE public.stage5_parse_jobs SET available_at=clock_timestamp()-interval '1 second' WHERE id=%s",(first["id"],))
        second=self.repo.claim_next("worker-b")
        self.assertEqual(second["attempt_count"],2)
        with psycopg2.connect(**DSN) as conn, conn.cursor() as cur:
            cur.execute("UPDATE public.stage5_parse_jobs SET lease_until=clock_timestamp()-interval '1 second' WHERE id=%s",(second["id"],))
        recovered=self.repo.claim_next("worker-c")
        self.assertIsNone(recovered)
        with psycopg2.connect(**DSN) as conn, conn.cursor() as cur:
            cur.execute("SELECT status FROM public.stage5_parse_jobs WHERE id=%s",(first["id"],))
            self.assertEqual(cur.fetchone()[0],"FAILED")
            cur.execute("SELECT status FROM public.stage5_parse_attempts ORDER BY attempt_number")
            self.assertEqual([x[0] for x in cur.fetchall()],["FAILED","LEASE_EXPIRED"])

if __name__=="__main__":
    unittest.main()
