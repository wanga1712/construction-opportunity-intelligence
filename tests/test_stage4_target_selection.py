import unittest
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
        self.assertEqual({x[1] for x in selected}, {"ЛСР_01.xlsx", "ВОР-2.pdf", "Спецификация.docx"})
        self.assertEqual(plan["eligible_link_count"], 6)
        self.assertEqual(plan["selected_link_count"], 3)
        self.assertEqual(plan["deferred_link_count"], 3)
        self.assertTrue(plan["review_required"])
        self.assertEqual(len(plan["decisions"]), 6)

    def test_all_targeted_archive_volumes_selected(self):
        selected, _ = self.selected(["Сметы.part1.rar", "Сметы.part2.rar", "Протокол.pdf"])
        self.assertEqual({x[1] for x in selected}, {"Сметы.part1.rar", "Сметы.part2.rar"})

    def test_single_archive_fallback_not_whole_package(self):
        selected, plan = self.selected(["Приложение.zip", "Протокол.pdf", "Договор.docx"])
        self.assertEqual([x[1] for x in selected], ["Приложение.zip"])
        self.assertEqual(plan["selected_link_count"], 1)

    def test_multiple_unknown_archives_require_review(self):
        selected, plan = self.selected(["1.zip", "2.zip", "Договор.pdf"])
        self.assertEqual(selected, [])
        self.assertTrue(plan["review_required"])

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
