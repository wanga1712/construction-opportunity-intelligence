from unittest import TestCase
from document_processor.stage6.worker import qualified_evidence, line_meta, row_text

class Stage6EvidenceTests(TestCase):
    def test_exact_requires_phrase_in_source_line(self):
        self.assertTrue(qualified_evidence("кабель", "Кабель силовой", {"match_method":"EXACT"}, {}))
        self.assertFalse(qualified_evidence("кабель", "силовой провод", {"match_method":"EXACT"}, {}))

    def test_fuzzy_requires_high_score_and_real_cells(self):
        detail={"match_method":"FUZZY_RATIO","score":88,"row_number":4}
        self.assertTrue(qualified_evidence("мастика", "битумная мастика", detail, {"cells":[{"text":"мастика"}]}))
        self.assertFalse(qualified_evidence("мастика", "битумная мастика", {**detail,"score":87}, {"cells":[{"text":"мастика"}]}))
        self.assertFalse(qualified_evidence("мастика", "битумная мастика", detail, {}))
        self.assertFalse(qualified_evidence("мастика", "битумная мастика", detail, {"cells":[]}))

    def test_stem_prefix_fallback_is_not_category_evidence(self):
        self.assertFalse(qualified_evidence("техническая документация", "технический документ", {"match_method":"STEM_PREFIX","score":90}, {"cells":[{"text":"документ"}]}))

    def test_row_evidence_preserves_source_row(self):
        meta=line_meta({"17":{"row_index":42,"sheet_name":"Смета","cells":[{"text":"кабель","cell_address":"A17"}]}})
        text,extra=row_text(meta,{"row_number":17,"row_data":{}})
        self.assertEqual(extra["row_index"],42)
        self.assertEqual(extra["sheet_name"],"Смета")
        self.assertIn("кабель",text)
