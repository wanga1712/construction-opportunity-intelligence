"""Focused tests for extending the existing stage-4 queue/selector."""
import unittest
from unittest.mock import MagicMock, Mock, patch
from tender_documents_research.document_processor.document_routing import (
    DocumentRouter, RoutingContext, normalize_stage4_recovery, stage4_recovery_generation_hash,
)
from tender_documents_research.document_processor.backends.queue_repository import (
    S13V2QueueRepository, PIPELINE_DOWNLOAD_ONLY,
)
from src.services.s13_v2_queue_producer import S13V2QueueProducer

A, B, C = "a"*64, "b"*64, "c"*64
SHA = "d"*64

def plan(*pairs):
    return dict(version="STAGE4_RECOVERY_V1", manifest_sha256=SHA,
                original_queue_id=7, acquire=[
                    dict(source_document_id=sid,physical_download_key=key)
                    for sid,key in pairs], retain=[])


class SupplementalSelectionTests(unittest.TestCase):
    def select(self, links, recovery):
        router = DocumentRouter()
        selected, selection = router.select_target_links(links, RoutingContext())
        return router.select_recovery_links(selected, selection, recovery)

    def test_exact_same_url_distinct_sources_without_extra_download(self):
        links = [("https://fixture/a","same.zip",101,A),
                 ("https://fixture/a","same.zip",102,B),
                 ("https://fixture/c","other.zip",103,C)]
        result, meta = self.select(links, plan((101,A),(102,B)))
        self.assertEqual({x[2] for x in result}, {101,102})
        self.assertEqual(meta["selected_link_count"],2)
        self.assertEqual(meta["deferred_link_count"],1)

    def test_wrong_or_missing_key_fails(self):
        with self.assertRaises(ValueError):
            self.select([("https://fixture/a","same.zip",101,A)],plan((101,B)))

    def test_split_rar_or_gap_fails_before_network(self):
        links = [("https://fixture/a","test.part1.rar",101,A),
                 ("https://fixture/b","test.part2.rar",102,B)]
        with self.assertRaises(ValueError):
            self.select(links, plan((101,A)))
        self.assertEqual(len(self.select(links,plan((101,A),(102,B)))[0]),2)
        links[1] = ("https://fixture/b","test.part3.rar",102,B)
        with self.assertRaises(ValueError):
            self.select(links,plan((101,A),(102,B)))

    def test_revision_idempotent_and_duplicate_key_refused(self):
        self.assertEqual(stage4_recovery_generation_hash(19,plan((101,A),(102,B))),
                         stage4_recovery_generation_hash(19,plan((102,B),(101,A))))
        self.assertNotEqual(stage4_recovery_generation_hash(19,plan((101,A))),
                            stage4_recovery_generation_hash(19,plan((101,B))))
        with self.assertRaises(ValueError):
            normalize_stage4_recovery(plan((101,A),(102,A)))

    def test_normal_claim_excludes_supplement_and_recovery_binds_sha(self):
        repo = S13V2QueueRepository({},pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        cur.fetchall.return_value = []
        repo._get_conn = Mock(return_value=conn)
        with patch.dict("os.environ",{},clear=True):
            repo.claim_batch(1,1)
        self.assertIn("AND NOT (COALESCE(q.category_context",cur.execute.call_args.args[0])
        with patch.dict("os.environ",{"DOWNLOAD_ONLY_RECOVERY_MANIFEST_SHA256":SHA},clear=True):
            repo.claim_batch(1,1)
        self.assertIn(SHA,cur.execute.call_args.args[1])
        self.assertIn("AS stage4_recovery",cur.execute.call_args.args[0])
        with patch.dict("os.environ",{"DOWNLOAD_ONLY_RECOVERY_MANIFEST_SHA256":""},clear=True):
            with self.assertRaises(RuntimeError):
                repo.claim_batch(1,1)

    def test_terminal_supplement_never_marks_combined_parser_ready(self):
        repo = S13V2QueueRepository({},pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.rowcount=1
        repo._get_conn=Mock(return_value=conn)
        repo.mark_download_terminal(19,"token","COMPLETED",1)
        sql=conn.cursor.return_value.__enter__.return_value.execute.call_args.args[0]
        self.assertIn("'documents_ready_for_parsing',false",sql)
        self.assertIn("'recovery_acquisition_complete'",sql)

    def test_producer_extends_existing_accepted_primary_in_insert_only_revision(self):
        producer=S13V2QueueProducer()
        crm,doc=MagicMock(),MagicMock()
        crm.cursor.return_value.__enter__.return_value.fetchone.return_value=(3,"GOLD")
        cur=doc.cursor.return_value.__enter__.return_value
        cur.fetchone.side_effect=[None,{"id":7},None,{"id":8}]
        row=dict(id=19,source_table="reestr_contract_44_fz",source_id=41,contract_number="C-1")
        projection=dict(scope="primary_qualification.v2",accepted=True,final_preliminary_medal="GOLD")
        with patch("src.services.s13_v2_queue_producer.psycopg2.connect",side_effect=[crm,doc]), \
             patch("src.services.s13_v2_queue_producer.load_authority_one",return_value={}), \
             patch("src.services.s13_v2_queue_producer.is_queue_eligible",return_value=True), \
             patch("src.services.s13_v2_queue_producer.context_admission_fields",return_value={}):
            result=producer.enqueue_accepted_primary_download(row,3,projection,recovery=plan((101,A)))
        self.assertEqual(result["queue_id"],8)
        sql,params=cur.execute.call_args.args
        self.assertIn("INSERT INTO document_processing_queue",sql)
        self.assertIn("research_generation_hash",sql)
        self.assertEqual(params[-1],stage4_recovery_generation_hash(19,plan((101,A))))
        self.assertEqual(params[6].adapted["stage4_recovery"],normalize_stage4_recovery(plan((101,A))))
        self.assertFalse(any("UPDATE document_processing_queue" in call.args[0] for call in cur.execute.call_args_list))


if __name__ == "__main__":
    unittest.main()
