from __future__ import annotations
import tempfile,unittest,zipfile
from pathlib import Path
from tender_documents_research.document_processor.stage5.format_parsers import TsvParser
from tender_documents_research.document_processor.stage5.prefilter import classify_name,classify_content
from tender_documents_research.document_processor.stage5.parser_service import Stage5Parser
class Stage5ParseContractTests(unittest.TestCase):
 def test_generic_name_is_not_excluded_and_admin_is(self):
  self.assertEqual(classify_name("Приложение 1.xlsx"),"UNKNOWN")
  self.assertEqual(classify_name("Протокол заседания.pdf"),"NON_TARGET_BY_NAME")
  self.assertEqual(classify_name("ПСД локальная смета.pdf"),"TARGET_BY_NAME")
 def test_office_lock_file_is_excluded(self):
  self.assertEqual(classify_name("~$Смета.xlsx"),"NON_TARGET_BY_NAME")
 def test_gsfx_xml_attributes_are_preserved(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"ЛСР.gsfx"
   with zipfile.ZipFile(p,"w") as archive:
    archive.writestr("Data.xml", '<Document><Position Caption="Щебень" Quantity="12.5" Units="м3" Code="01-02"/></Document>')
   result=Stage5Parser().parse_file(9004,{"local_path":str(p),"file_name":p.name})
   self.assertEqual(result["outcome"],"TARGET_READY")
   self.assertIn("Щебень",result["text_content"])
   self.assertEqual(result["structured_data"][1]["attributes"]["Quantity"],"12.5")
 def test_empty_gsfx_is_review_not_ocr(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"Смета.gsfx"
   with zipfile.ZipFile(p,"w"): pass
   result=Stage5Parser().parse_file(9003,{"local_path":str(p),"file_name":p.name})
   self.assertEqual(result["outcome"],"REVIEW_REQUIRED")
   self.assertEqual(result["metadata"]["reason"],"GSFX_NATIVE_PARSER_NO_DATA")
 def test_unknown_content_is_retained(self):
  self.assertEqual(classify_content("Общая информация",{})[0],"REVIEW_REQUIRED")
  self.assertEqual(classify_content("Наименование | Количество | Цена",{1:{},2:{},3:{}})[0],"TARGET_BY_CONTENT")
 def test_tsv_cells_and_provenance(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.tsv";p.write_text("Наименование\tЕд.изм.\tКоличество\nЩебень\tм3\t12.5\n",encoding="utf-8")
   text,meta=TsvParser().parse_with_meta(p);self.assertIn("Щебень | м3 | 12.5",text);self.assertEqual(meta[2]["row_index"],2)
if __name__=="__main__":unittest.main()
