"""Focused tests for extending the existing stage-4 queue/selector."""
import unittest
import psycopg2.extras
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch
from tender_documents_research.document_processor.document_routing import (
    DocumentRouter, RoutingContext, normalize_stage4_recovery, stage4_recovery_generation_hash,
)
from tender_documents_research.document_processor.backends.queue_repository import (
    S13V2QueueRepository, PIPELINE_DOWNLOAD_ONLY,
)
from src.services.s13_v2_queue_producer import S13V2QueueProducer
from tender_documents_research.document_processor.task_pipeline import TaskPipeline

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
        return router.select_target_links(links, RoutingContext(), recovery=recovery)

    def test_exact_same_url_distinct_sources_without_extra_download(self):
        links = [("https://fixture/a","same.zip",101,A),
                 ("https://fixture/a","same.zip",102,B),
                 ("https://fixture/c","other.zip",103,C)]
        result, meta = self.select(links, plan((101,A),(102,B)))
        self.assertEqual({x[2] for x in result}, {101,102})
        self.assertEqual(meta["selected_link_count"],2)
        self.assertEqual(meta["deferred_link_count"],1)

    def test_approved_name_deferred_documents_are_selected_without_changing_normal_mode(self):
        router = DocumentRouter()
        context = RoutingContext(title="Строительство школы")
        links = [("https://fixture/a","Приложение №1 Общий файл.docx",101,A),
                 ("https://fixture/b","Приложение №2 Дополнительный файл.pdf",102,B),
                 ("https://fixture/c","Смета.xlsx",103,C)]
        normal, before = router.select_target_links(links, context)
        self.assertEqual([x[2] for x in normal],[103])
        result, meta = router.select_target_links(links,context,recovery=plan((101,A),(102,B)))
        self.assertEqual({x[2] for x in result},{101,102})
        self.assertEqual(meta["selected_link_count"],2)
        self.assertEqual(meta["deferred_link_count"],1)
        for item in meta["decisions"]:
            if item["source_document_id"] in (101,102):
                self.assertEqual(item["reason"],"APPROVED_EXACT_RECOVERY")
                self.assertEqual(item["original_reason"],"NO_TARGET_NAME_SIGNAL")
        self.assertEqual(router.select_target_links(links,context),(normal,before))

    def test_approval_does_not_override_unsupported_archive_or_missing_entry(self):
        for name in ("attachment.7z", "archive.part2.rar"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.select([("https://fixture/a",name,101,A)],plan((101,A)))

    def test_real_planner_passes_full_eligible_population_and_requires_v5(self):
        from tender_documents_research.document_processor.downloader import Downloader
        downloader = Downloader.__new__(Downloader)
        downloader.state_repo = Mock(pipeline_generation="S13_V5_PHYSICAL_IDENTITY",
                                     strict_download_identity=True)
        downloader.document_router = DocumentRouter()
        downloader.get_links = Mock(return_value=[
            ("https://fixture/a","attachment.pdf",101,A),
            ("https://fixture/b","extra.zip",102,B)])
        downloader._load_routing_context = Mock(return_value=RoutingContext())
        downloader._get_links_with_skip_decisions = Mock(return_value=(
            [("https://fixture/a", "attachment.pdf", 101, A)], []))
        links, meta = downloader.plan_target_download("C-1","reestr_contract_44_fz",
                                                        recovery=plan((101,A)))
        self.assertEqual([x[2] for x in links],[101])
        downloader.state_repo.strict_download_identity = False
        with self.assertRaises(RuntimeError):
            downloader.plan_target_download("C-1","reestr_contract_44_fz",recovery=plan((101,A)))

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

    def test_terminal_supplement_waits_for_exact_readiness_confirmation(self):
        repo = S13V2QueueRepository({},pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.rowcount=1
        repo._get_conn=Mock(return_value=conn)
        repo.mark_download_terminal(19,"token","COMPLETED",1)
        sql=conn.cursor.return_value.__enter__.return_value.execute.call_args.args[0]
        self.assertIn("'documents_ready_for_parsing',false",sql)
        self.assertIn("'recovery_acquisition_complete'",sql)

    def test_recovery_readiness_requires_exact_verified_file_set(self):
        repo = S13V2QueueRepository({},pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        cur.rowcount = 1
        cur.fetchone.return_value = {
            "procurement_id": 489506,
            "status": "COMPLETED",
            "category_context": {
                "stage4_recovery": {
                    "manifest_sha256": SHA,
                    "acquire": [{"source_document_id": 101, "physical_download_key": A}],
                    "retain": [{"source_document_id": 102, "physical_download_key": B,
                                "file_id": 902, "pipeline_generation": "S13_V5_PHYSICAL_IDENTITY",
                                "sha256": C}],
                },
                "recovery_acquisition_complete": True,
                "admission_state": "ELIGIBLE",
                "admission_policy_version": "BUSINESS_RESEARCH_ADMISSION_V2",
            },
        }
        cur.fetchall.return_value = [
            {"id": 901, "canonical_source_document_id": 101, "physical_download_key": A,
             "pipeline_generation": "S13_V5_PHYSICAL_IDENTITY", "download_status": "COMPLETED",
             "local_path": "/verified/acquired.pdf", "file_size_bytes": 123},
            {"id": 902, "canonical_source_document_id": 102, "physical_download_key": B,
             "pipeline_generation": "S13_V5_PHYSICAL_IDENTITY", "download_status": "COMPLETED",
             "local_path": "/verified/retained.pdf", "file_size_bytes": 456},
        ]
        repo._get_conn = Mock(return_value=conn)
        evidence = [
            {"file_id": 901, "source_document_id": 101, "physical_download_key": A,
             "pipeline_generation": "S13_V5_PHYSICAL_IDENTITY", "sha256": SHA},
            {"file_id": 902, "source_document_id": 102, "physical_download_key": B,
             "pipeline_generation": "S13_V5_PHYSICAL_IDENTITY", "sha256": C},
        ]
        result = repo.confirm_recovery_ready(77, SHA, evidence)
        conn.cursor.assert_called_once_with(cursor_factory=psycopg2.extras.RealDictCursor)
        self.assertTrue(result["documents_ready_for_parsing"])
        self.assertEqual(result["verified_artifact_count"], 2)
        update_sql, update_params = cur.execute.call_args_list[-1].args
        self.assertIn("documents_ready_for_parsing',true", update_sql)
        self.assertEqual(update_params[0].adapted["verified_artifact_count"], 2)

    def test_recovery_readiness_rejects_incomplete_manifest_evidence(self):
        repo = S13V2QueueRepository({},pipeline_generation=PIPELINE_DOWNLOAD_ONLY)
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = {
            "procurement_id": 489506, "status": "COMPLETED",
            "category_context": {"stage4_recovery": {"manifest_sha256": SHA,
                "acquire": [{"source_document_id": 101, "physical_download_key": A}],
                "retain": []}, "recovery_acquisition_complete": True,
                "admission_state": "ELIGIBLE",
                "admission_policy_version": "BUSINESS_RESEARCH_ADMISSION_V2"},
        }
        repo._get_conn = Mock(return_value=conn)
        with self.assertRaisesRegex(ValueError, "artifacts are required"):
            repo.confirm_recovery_ready(77, SHA, [])
        repo._get_conn.assert_not_called()

    def test_producer_extends_existing_accepted_primary_in_insert_only_revision(self):
        producer=S13V2QueueProducer()
        crm,doc=MagicMock(),MagicMock()
        crm.cursor.return_value.__enter__.return_value.fetchone.return_value=(3,"GOLD")
        cur=doc.cursor.return_value.__enter__.return_value
        cur.fetchone.side_effect=[None,{"id":7},None,None,{"id":8}]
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
        original_check=next(call.args[0] for call in cur.execute.call_args_list
                            if "status IN ('COMPLETED','FAILED','SKIPPED_NOT_TARGET','NO_LINKS')" in call.args[0])
        self.assertIn("NOT (COALESCE(category_context,'{}'::jsonb) ? 'stage4_recovery')",original_check)
        self.assertEqual(params[-1],stage4_recovery_generation_hash(19,plan((101,A))))
        self.assertEqual(params[6].adapted["stage4_recovery"],normalize_stage4_recovery(plan((101,A))))
        self.assertFalse(any("UPDATE document_processing_queue" in call.args[0] for call in cur.execute.call_args_list))


    def test_retained_failed_v5_file_is_in_exact_scope_beside_missing_rar_volume(self):
        router = DocumentRouter()
        retained = dict(file_id=9001, source_document_id=101, physical_download_key=A,
                        pipeline_generation="S13_V5_PHYSICAL_IDENTITY", sha256=SHA)
        recovery = plan((102, B))
        recovery["retain"] = [retained]
        links = [
            ("https://fixture/part1", "bundle.part1.rar", 101, A),
            ("https://fixture/part2", "bundle.part2.rar", 102, B),
        ]
        acquire, meta, reusable = router.select_target_links(
            links, RoutingContext(), recovery=recovery, include_retained=True)
        self.assertEqual([x[2] for x in acquire], [102])
        self.assertEqual([x["link"][2] for x in reusable], [101])
        self.assertEqual(meta["selected_link_count"], 2)
        self.assertEqual(meta["deferred_link_count"], 0)
        with self.assertRaises(ValueError):
            router.select_target_links(links, RoutingContext(), recovery=recovery)

    def test_recovery_rar_group_uses_retained_and_acquired_volumes_together(self):
        from pathlib import Path
        from tender_documents_research.document_processor.downloader import Downloader
        entry = Path("/tmp/retained/bundle.part1.rar")
        missing = Path("/tmp/new/bundle.part2.rar")
        groups = Downloader._verified_recovery_multipart_rar_groups([entry, missing])
        self.assertEqual(groups[entry], [entry, missing])



    def test_recovery_router_accepts_exact_retained_split_zip_volume(self):
        router = DocumentRouter()
        retained = dict(file_id=9002, source_document_id=101, physical_download_key=A,
                        pipeline_generation="S13_V5_PHYSICAL_IDENTITY", sha256=SHA)
        recovery = plan((102, B))
        recovery["retain"] = [retained]
        links = [
            ("https://fixture/volume", "estimate.pdf.z01", 101, A),
            ("https://fixture/archive", "estimate.pdf.zip", 102, B),
        ]
        acquire, meta, reusable = router.select_target_links(
            links, RoutingContext(), recovery=recovery, include_retained=True)
        self.assertEqual([x[2] for x in acquire], [102])
        self.assertEqual([x["link"][2] for x in reusable], [101])
        self.assertEqual(meta["selected_link_count"], 2)
        self.assertFalse(meta["review_required"])
        broken = [links[0], links[1],
                  ("https://fixture/volume3", "estimate.pdf.z03", 103, C)]
        with self.assertRaisesRegex(ValueError, "split ZIP set"):
            router.select_target_links(broken, RoutingContext(),
                                       recovery=plan((102, B), (103, C)))

    def test_recovery_split_zip_group_uses_retained_and_acquired_volumes_together(self):
        from pathlib import Path
        from tender_documents_research.document_processor.downloader import Downloader
        volume = Path("/tmp/retained/?? ?????.pdf.z01")
        entry = Path("/tmp/acquired/?? ?????.pdf.zip")
        groups = Downloader._verified_recovery_multipart_zip_groups([entry, volume])
        self.assertEqual(groups[entry], [volume, entry])

    def test_recovery_split_zip_group_rejects_missing_volume_and_ignores_standalone_zip(self):
        from pathlib import Path
        from tender_documents_research.document_processor.downloader import Downloader
        first = Path("/tmp/a/project.pdf.z01")
        third = Path("/tmp/b/project.pdf.z03")
        entry = Path("/tmp/c/project.pdf.zip")
        with self.assertRaisesRegex(ValueError, "missing volumes"):
            Downloader._verified_recovery_multipart_zip_groups([first, third, entry])
        standalone = Path("/tmp/d/project.pdf.zip")
        other = Path("/tmp/e/other.pdf.z01")
        self.assertEqual(Downloader._verified_recovery_multipart_zip_groups([standalone, other]), {})

    def test_recovery_rar_temp_names_share_entry_basename_for_unrar(self):
        from tender_documents_research.document_processor.downloader import Downloader
        entry = "СМ часть 2 формат pdf.part1.rar"
        volume2 = "СМ часть 3 формат pdf.part2.rar"
        volume3 = "СМ часть 4 формат pdf.part3.rar"
        self.assertEqual(Downloader._recovery_rar_temp_name(entry, entry), entry)
        self.assertEqual(Downloader._recovery_rar_temp_name(entry, volume2),
                         "СМ часть 2 формат pdf.part2.rar")
        self.assertEqual(Downloader._recovery_rar_temp_name(entry, volume3),
                         "СМ часть 2 формат pdf.part3.rar")

    def test_russian_part_labels_group_as_one_complete_rar_set(self):
        names = [
            "\u0421\u041c \u0447\u0430\u0441\u0442\u044c 2 \u0444\u043e\u0440\u043c\u0430\u0442 pdf.part1.rar",
            "\u0421\u041c \u0447\u0430\u0441\u0442\u044c 3 \u0444\u043e\u0440\u043c\u0430\u0442 pdf.part2.rar",
            "\u0421\u041c \u0447\u0430\u0441\u0442\u044c 4 \u0444\u043e\u0440\u043c\u0430\u0442 pdf.part3.rar",
        ]
        links = [(f"https://fixture/{i}", name, 200+i, chr(97+i)*64)
                 for i,name in enumerate(names)]
        result, meta = self.select(links, plan((200,A),(201,B),(202,C)))
        self.assertEqual(len(result), 3)
        self.assertEqual(meta["selected_link_count"], 3)
        from pathlib import Path
        from tender_documents_research.document_processor.downloader import Downloader
        paths = [Path("/tmp") / name for name in names]
        groups = Downloader._verified_recovery_multipart_rar_groups(paths)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[paths[0]], paths)

    def test_recovery_rar_group_rejects_missing_volume_and_ignores_duplicate_standalone_archives(self):
        from pathlib import Path
        from tender_documents_research.document_processor.downloader import Downloader
        p1=Path("/tmp/a/part-a.part1.rar")
        p3=Path("/tmp/b/part-a.part3.rar")
        with self.assertRaisesRegex(ValueError, "missing volumes"):
            Downloader._verified_recovery_multipart_rar_groups([p1,p3])
        duplicate1=Path("/tmp/a/project.rar")
        duplicate2=Path("/tmp/b/project.rar")
        self.assertEqual(Downloader._verified_recovery_multipart_rar_groups([duplicate1,duplicate2]), {})

    def test_failed_recovery_retry_is_explicit_and_hash_scoped(self):
        recovery=plan((101,A))
        recovery["retry_of_queue_id"]=88
        normalized=normalize_stage4_recovery(recovery)
        self.assertEqual(normalized["retry_of_queue_id"],88)
        self.assertNotEqual(stage4_recovery_generation_hash(19,recovery),
                            stage4_recovery_generation_hash(19,plan((101,A))))
        recovery["retry_of_queue_id"]=0
        with self.assertRaises(ValueError):
            normalize_stage4_recovery(recovery)

    def test_completed_recovery_continuation_is_explicit_and_hash_scoped(self):
        recovery = plan((101, A))
        recovery["continue_from_queue_id"] = 88
        recovery["continue_from_manifest_sha256"] = "e" * 64
        normalized = normalize_stage4_recovery(recovery)
        self.assertEqual(normalized["continue_from_queue_id"], 88)
        self.assertEqual(normalized["continue_from_manifest_sha256"], "e" * 64)
        self.assertNotEqual(stage4_recovery_generation_hash(19, recovery),
                            stage4_recovery_generation_hash(19, plan((101, A))))
        recovery["retry_of_queue_id"] = 77
        with self.assertRaises(ValueError):
            normalize_stage4_recovery(recovery)

    def test_producer_continues_only_from_named_completed_recovery(self):
        producer = S13V2QueueProducer()
        recovery = plan((101, A))
        recovery["continue_from_queue_id"] = 88
        recovery["continue_from_manifest_sha256"] = "e" * 64
        crm, doc = MagicMock(), MagicMock()
        crm.cursor.return_value.__enter__.return_value.fetchone.return_value = (3, "GOLD")
        cur = doc.cursor.return_value.__enter__.return_value
        cur.fetchone.side_effect = [None, {"id": 7}, None, {"id": 88}, {"id": 99}]
        row = dict(id=19, source_table="reestr_contract_44_fz", source_id=41, contract_number="C-1")
        projection = dict(scope="primary_qualification.v2", accepted=True, final_preliminary_medal="GOLD")
        with patch("src.services.s13_v2_queue_producer.psycopg2.connect", side_effect=[crm, doc]), \
             patch("src.services.s13_v2_queue_producer.load_authority_one", return_value={}), \
             patch("src.services.s13_v2_queue_producer.is_queue_eligible", return_value=True), \
             patch("src.services.s13_v2_queue_producer.context_admission_fields", return_value={}):
            result = producer.enqueue_accepted_primary_download(row, 3, projection, recovery=recovery)
        self.assertEqual(result["queue_id"], 99)
        continuation = next(call for call in cur.execute.call_args_list
                            if "status='COMPLETED'" in call.args[0]
                            and "category_context->'stage4_recovery'" in call.args[0])
        self.assertIn("continue predecessor", "continue predecessor")
        self.assertEqual(continuation.args[1], (88, 19, "e" * 64, "7"))
        self.assertEqual(continuation.args[1][-1], str(recovery["original_queue_id"]))
        self.assertFalse(any("UPDATE document_processing_queue" in call.args[0]
                             for call in cur.execute.call_args_list))

    def test_retained_only_recovery_is_valid_and_runs_without_acquisition_links(self):
        recovery=dict(version="STAGE4_RECOVERY_V1",manifest_sha256=SHA,
            original_queue_id=7,acquire=[],retain=[dict(file_id=9,source_document_id=101,
            sha256=A,pipeline_generation="S13_V5_PHYSICAL_IDENTITY",physical_download_key=B)])
        normalized=normalize_stage4_recovery(recovery)
        self.assertEqual(normalized["acquire"],[])
        self.assertEqual(len(normalized["retain"]),1)
        with self.assertRaisesRegex(ValueError,"acquisition or verified retained"):
            normalize_stage4_recovery(dict(version="STAGE4_RECOVERY_V1",manifest_sha256=SHA,
                original_queue_id=7,acquire=[],retain=[]))

        pipeline=object.__new__(TaskPipeline)
        pipeline.logger=Mock()
        pipeline.downloader=Mock()
        retained=dict(recovery["retain"][0],link=("https://fixture/a","project.part1.rar",101,B))
        pipeline.downloader.plan_target_download.return_value=([],
            {"eligible_link_count":3,"stage4_recovery":recovery},[retained])
        pipeline.downloader.download_and_extract.return_value=SimpleNamespace(files=["/tmp/extracted.xlsx"])
        pipeline.resolve_registry_label=Mock(return_value="44fz")
        recorded=[]
        batch=pipeline.prefetch_task(11,"C-1","reestr_contract_44_fz",procurement_id=19,
            source_id=41,download_plan_callback=recorded.append,recovery=recovery)
        self.assertEqual(batch.files,["/tmp/extracted.xlsx"])
        pipeline.downloader.download_and_extract.assert_called_once()
        self.assertEqual(pipeline.downloader.download_and_extract.call_args.args[1],[])
        self.assertEqual(pipeline.downloader.download_and_extract.call_args.kwargs["retained_artifacts"],[retained])

    def test_long_multibyte_local_filename_is_bounded_and_keeps_archive_suffix(self):
        from tender_documents_research.document_processor.downloader import Downloader
        long_name = "Приложения к техническому заданию_" * 12 + ".part01.rar"
        bounded = Downloader._bounded_local_filename(long_name)
        self.assertLessEqual(len(bounded.encode("utf-8")), 180)
        self.assertTrue(bounded.endswith(".part01.rar"))
        self.assertEqual(bounded, Downloader._bounded_local_filename(long_name))
        other = Downloader._bounded_local_filename(long_name.replace("Приложения", "Документация", 1))
        self.assertNotEqual(bounded, other)

    def test_producer_retries_only_the_named_failed_recovery_and_keeps_history(self):
        producer=S13V2QueueProducer()
        recovery=plan((101,A))
        recovery["retry_of_queue_id"]=88
        crm,doc=MagicMock(),MagicMock()
        crm.cursor.return_value.__enter__.return_value.fetchone.return_value=(3,"GOLD")
        cur=doc.cursor.return_value.__enter__.return_value
        cur.fetchone.side_effect=[None,{"id":7},None,{"id":88},{"id":99}]
        row=dict(id=19,source_table="reestr_contract_44_fz",source_id=41,contract_number="C-1")
        projection=dict(scope="primary_qualification.v2",accepted=True,final_preliminary_medal="GOLD")
        with patch("src.services.s13_v2_queue_producer.psycopg2.connect",side_effect=[crm,doc]), \
             patch("src.services.s13_v2_queue_producer.load_authority_one",return_value={}), \
             patch("src.services.s13_v2_queue_producer.is_queue_eligible",return_value=True), \
             patch("src.services.s13_v2_queue_producer.context_admission_fields",return_value={}):
            result=producer.enqueue_accepted_primary_download(row,3,projection,recovery=recovery)
        self.assertEqual(result["action"],"inserted")
        self.assertEqual(result["queue_id"],99)
        predecessor=next(call for call in cur.execute.call_args_list
                         if "category_context->'stage4_recovery'->>'manifest_sha256'" in call.args[0])
        self.assertEqual(predecessor.args[1],(88,19,SHA,"7"))
        self.assertFalse(any("UPDATE document_processing_queue" in call.args[0]
                             for call in cur.execute.call_args_list))


if __name__ == "__main__":
    unittest.main()
