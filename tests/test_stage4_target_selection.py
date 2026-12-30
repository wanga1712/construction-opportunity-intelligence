import unittest
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import Mock

from tender_documents_research.document_processor.document_routing import DocumentRouter, RoutingContext
from tender_documents_research.document_processor.task_pipeline import TaskPipeline, NoTargetDocumentsError


def link(name, idx):
    return (f"http://fixture.invalid/{idx}", name, idx, f"key-{idx}")


class TargetSelectionTests(unittest.TestCase):
    def setUp(self):
        self.router = DocumentRouter()
        self.construction = RoutingContext(title="Капитальный ремонт школы", okpd_code="43.99")

    def selected(self, names, context=None):
        return self.router.select_target_links([link(n, i) for i, n in enumerate(names, 1)],
                                               context or self.construction)

    def test_estimates_and_quantity_statements_not_exhaustive(self):
        selected, plan = self.selected(["ЛСР_01.xlsx", "ВОР-2.pdf", "Спецификация.docx",
                                         "Протокол.pdf", "Чертеж.pdf", "Документы.zip"])
        self.assertEqual({x[1] for x in selected}, {"ЛСР_01.xlsx", "ВОР-2.pdf", "Спецификация.docx", "Документы.zip"})
        self.assertEqual(plan["eligible_link_count"], 6)
        self.assertEqual(plan["selected_link_count"], 4)
        self.assertEqual(plan["deferred_link_count"], 2)
        self.assertFalse(plan["review_required"])
        self.assertEqual(len(plan["decisions"]), 6)

    def test_all_targeted_archive_volumes_selected(self):
        selected, _ = self.selected(["Сметы.part1.rar", "Сметы.part2.rar", "Протокол.pdf"])
        self.assertEqual({x[1] for x in selected}, {"Сметы.part1.rar", "Сметы.part2.rar"})

    def test_single_archive_fallback_not_whole_package(self):
        selected, plan = self.selected(["Приложение.zip", "Протокол.pdf", "Договор.docx"])
        self.assertEqual([x[1] for x in selected], ["Приложение.zip"])
        self.assertEqual(plan["selected_link_count"], 1)

    def test_multiple_unknown_archives_selected_in_every_mode(self):
        for context in (self.construction, RoutingContext(title="Поставка компьютеров"),
                        RoutingContext(title="Проектирование школы"), RoutingContext(title="Поставка")):
            selected, plan = self.selected(["1.zip", "2.zip", "Документация.part1.rar",
                                            "Документация.part2.rar", "Договор.pdf"], context)
            self.assertEqual({x[1] for x in selected}, {"1.zip", "2.zip",
                                                       "Документация.part1.rar", "Документация.part2.rar"})
            self.assertFalse(plan["review_required"])

    def test_construction_target_priority_orders_all_selected_documents(self):
        names = [
            "Техническое задание.pdf",
            "Проектная документация ПД.pdf",
            "Спецификация материалов.xlsx",
            "ВОР № 2.xlsx",
            "ЛС № 3 — объектная смета.pdf",
        ]
        selected, plan = self.selected(names)
        self.assertEqual(len(selected), 5)
        self.assertEqual([x[1] for x in selected], [
            "ЛС № 3 — объектная смета.pdf",
            "ВОР № 2.xlsx",
            "Спецификация материалов.xlsx",
            "Проектная документация ПД.pdf",
            "Техническое задание.pdf",
        ])
        self.assertEqual([d["priority"] for d in plan["decisions"] if d["decision"] == "SELECTED"],
                         [1, 2, 3, 4, 5])

    def test_project_abbreviations_with_spacing_and_punctuation_are_targets(self):
        names = ["ПСД.pdf", "П.С.Д..pdf", "П Д.pdf", "Р.Д..docx", "СД.xlsx"]
        selected, plan = self.selected(names, RoutingContext(title="Проектирование школы", okpd_code="71.12"))
        self.assertEqual({item[1] for item in selected}, set(names))
        self.assertTrue(all(
            decision["reason"] == "PROJECT_DOCUMENTATION"
            for decision in plan["decisions"] if decision["decision"] == "SELECTED"
        ))

    def test_generic_object_project_attachments_are_kept_as_low_priority_candidates(self):
        names = ["ЛСР.xlsx", "Приложение 1.pdf", "Документация.docx", "Файл 1.xlsx",
                 "Приложение 2", "Файл 3.exe"]
        selected, plan = self.selected(names)
        self.assertEqual({item[1] for item in selected},
                         {"ЛСР.xlsx", "Приложение 1.pdf", "Документация.docx",
                          "Файл 1.xlsx", "Приложение 2"})
        generic = [d for d in plan["decisions"]
                   if d["reason"] == "GENERIC_OBJECT_PROJECT_DOCUMENT"]
        self.assertEqual(len(generic), 4)
        self.assertTrue(all(d["decision"] == "SELECTED" and d["priority"] == 6 for d in generic))
        self.assertEqual(plan["policy_version"], "STAGE4_TARGET_DOCUMENTS_V3")

    def test_generic_attachments_are_not_selected_outside_object_project_contours(self):
        selected, plan = self.selected(["Приложение 1.pdf", "Документация.docx"],
                                       RoutingContext(title="Поставка офисной бумаги", okpd_code="17.12"))
        self.assertEqual(selected, [])
        self.assertEqual({d["reason"] for d in plan["decisions"]}, {"NO_TARGET_NAME_SIGNAL"})

    def test_opaque_archives_and_uncertain_names_reach_router(self):
        from tender_documents_research.document_processor.file_skip_list import should_skip_file
        self.assertFalse(should_skip_file(None))
        self.assertFalse(should_skip_file("scan without suffix"))
        self.assertFalse(should_skip_file("Смета.xml"))
        self.assertTrue(should_skip_file("Смета.pdf.sig"))
        selected, plan = self.selected(["package_2026.zip", ""])
        self.assertEqual([x[1] for x in selected], ["package_2026.zip"])
        self.assertTrue(plan["review_required"])
        self.assertEqual(plan["decisions"][1]["reason"], "NO_NAME_OR_EXTENSION_REVIEW")

    def test_target_name_with_unsupported_format_requires_review(self):
        selected, plan = self.selected(["ЛСР.unknown"])
        self.assertEqual(selected, [])
        self.assertTrue(plan["review_required"])
        self.assertEqual(plan["decisions"][0]["reason"], "UNSUPPORTED_DOCUMENT_FORMAT")

    def test_native_estimate_selected_regardless_of_name_and_mode(self):
        for context in (self.construction, RoutingContext(title="Поставка компьютеров"),
                        RoutingContext(title="Проектирование школы"), RoutingContext(title="Поставка")):
            selected, plan = self.selected(["0137.GSFX", "1.pdf"], context)
            self.assertEqual([x[1] for x in selected], ["0137.GSFX"])
            self.assertIn("NATIVE_ESTIMATE_GSFX", [r["reason"] for r in plan["decisions"]])

    def test_unsupported_archive_requires_review_not_false_completion(self):
        selected, plan = self.selected(["Сметы.7z", "Чертеж.pdf"])
        self.assertEqual(selected, [])
        self.assertTrue(plan["review_required"])
        self.assertEqual(plan["decisions"][0]["reason"], "UNSUPPORTED_ARCHIVE_FORMAT")

    def test_gsfx_integrity_validation(self):
        from tender_documents_research.document_processor.file_validator import validate_open
        from tender_documents_research.document_processor.archive_extractor import ArchiveExtractor
        with tempfile.TemporaryDirectory() as tmp:
            valid = Path(tmp) / "valid.gsfx"
            broken = Path(tmp) / "broken.gsfx"
            nonestimate = Path(tmp) / "nonestimate.gsfx"
            with zipfile.ZipFile(valid, "w") as archive:
                archive.writestr("Data.xml", "<Estimate/>")
            with zipfile.ZipFile(nonestimate, "w") as archive:
                archive.writestr("readme.txt", "not an estimate")
            broken.write_bytes(b"invalid zip")
            self.assertTrue(validate_open(valid, Mock()))
            self.assertFalse(validate_open(broken, Mock()))
            self.assertFalse(validate_open(nonestimate, Mock()))
            self.assertFalse(ArchiveExtractor(Mock()).is_archive(valid))

    def test_same_name_standalone_rars_are_distinct_physical_documents(self):
        import hashlib
        first_key, second_key = hashlib.sha256(b"v5-41").hexdigest(), hashlib.sha256(b"v5-42").hexdigest()
        first = ("http://fixture.invalid/41", "Документация.rar", 41, first_key)
        second = ("http://fixture.invalid/42", "Документация.rar", 42, second_key)
        recovery = {"version": "STAGE4_RECOVERY_V1", "manifest_sha256": "a" * 64,
                    "original_queue_id": 100,
                    "acquire": [{"source_document_id": 41, "physical_download_key": first_key}],
                    "retain": []}
        selected, plan = self.router.select_target_links([first, second], self.construction,
                                                          recovery=recovery)
        self.assertEqual(selected, [first])
        self.assertEqual(plan["selected_link_count"], 1)

    def test_recovery_requires_all_numbered_rar_volumes(self):
        import hashlib
        first_key, second_key = hashlib.sha256(b"v5-a").hexdigest(), hashlib.sha256(b"v5-b").hexdigest()
        first = ("http://fixture.invalid/51", "Сметы.rar", 51, first_key)
        second = ("http://fixture.invalid/52", "Сметы.r00", 52, second_key)
        recovery = {"version": "STAGE4_RECOVERY_V1", "manifest_sha256": "b" * 64,
                    "original_queue_id": 101,
                    "acquire": [{"source_document_id": 51, "physical_download_key": first_key}],
                    "retain": []}
        with self.assertRaisesRegex(ValueError, "recovery RAR set is split"):
            self.router.select_target_links([first, second], self.construction, recovery=recovery)

    def test_missing_archive_entry_not_silently_selected(self):
        selected, plan = self.selected(["Сметы.part2.rar"])
        self.assertEqual(selected, [])
        self.assertEqual(plan["decisions"][0]["reason"], "ARCHIVE_ENTRY_MISSING")

    def test_project_and_supply(self):
        selected, _ = self.selected(["ТЗ.docx", "Исходные данные.pdf", "Протокол.pdf"],
                                    RoutingContext(title="Проектирование школы", okpd_code="71.12"))
        self.assertEqual({x[1] for x in selected}, {"ТЗ.docx", "Исходные данные.pdf"})
        selected, _ = self.selected(["Спецификация.xlsx", "Описание объекта закупки.docx",
                                     "Смета.pdf", "Протокол.pdf"],
                                    RoutingContext(title="Поставка компьютеров", okpd_code="26.20"))
        self.assertEqual({x[1] for x in selected}, {"Спецификация.xlsx", "Описание объекта закупки.docx"})

    def test_real_pipeline_persists_plan_before_downloader(self):
        downloader = Mock()
        selected, plan = self.selected(["ЛСР.xlsx", "Протокол.pdf"])
        downloader.plan_target_download.return_value = selected, plan
        order = []
        downloader.download_and_extract.side_effect = lambda *args, **kw: (
            order.append("download") or Mock(files=[Path("fixture.xlsx")]))
        pipeline = TaskPipeline(Mock(), downloader, None, None, None, 1, Path("/tmp"), Mock(), lambda: False)
        pipeline.prefetch_task(1, "C1", "reestr_contract_44_fz", procurement_id=19,
                               download_plan_callback=lambda p: order.append("persist"))
        self.assertEqual(order, ["persist", "download"])
        self.assertEqual(downloader.download_and_extract.call_args.args[1], selected)
        downloader.download_and_extract.reset_mock()
        downloader.plan_target_download.return_value = self.selected(["Протокол.pdf"])
        with self.assertRaises(NoTargetDocumentsError):
            pipeline.prefetch_task(1, "C1", "reestr_contract_44_fz",
                                   download_plan_callback=lambda p: None)
        downloader.download_and_extract.assert_not_called()


if __name__ == "__main__":
    unittest.main()
