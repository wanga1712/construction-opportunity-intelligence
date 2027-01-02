from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
import zipfile
import os
from unittest.mock import Mock, patch
from pathlib import Path

from docx import Document
from openpyxl import Workbook

from tender_documents_research.document_processor.parsers.doc_parser import DocParser
from tender_documents_research.document_processor.parsers.excel_parser import ExcelParser
from tender_documents_research.document_processor.parsers.odt_parser import OdtParser
from tender_documents_research.document_processor.parsers.word_parser import WordParser
from tender_documents_research.document_processor.stage5.format_parsers import CsvParser, OdsParser, TsvParser, XlsParser
from tender_documents_research.document_processor.stage5.parser_service import Stage5Parser, process_claimed_job
from tender_documents_research.document_processor.stage5.prefilter import classify_content, classify_name, probe_file
from tender_documents_research.document_processor.stage5.queue_repository import Stage5ParseQueueRepository
from tender_documents_research.document_processor.stage5.producer import SQL as PRODUCER_SQL, manifest_fingerprint


def make_odf(path: Path, content: str) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "mimetype",
            "application/vnd.oasis.opendocument.spreadsheet"
            if path.suffix == ".ods"
            else "application/vnd.oasis.opendocument.text",
        )
        archive.writestr("content.xml", content)
        archive.writestr(
            "META-INF/manifest.xml",
            '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
            '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>'
            '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
            '</manifest:manifest>',
        )


class CaptureCursor:
    def __init__(self):
        self.calls = []

    def execute(self, sql, params):
        self.calls.append((sql, params))


class Stage5ParseContractTests(unittest.TestCase):
    def test_name_only_non_target_is_excluded_only_after_complete_content_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Протокол заседания.txt"
            path.write_text("Решение комиссии по закупке", encoding="utf-8")
            result = Stage5Parser().parse_file(
                9007, {"document_file_id": 107, "physical_download_key": "v5-protocol",
                       "local_path": str(path), "file_name": path.name}
            )
            self.assertEqual(result["outcome"], "NON_TARGET")
            self.assertEqual(
                result["metadata"]["decision"],
                "CONFIRMED_NON_TARGET_NAME_AND_WHOLE_FILE_CONTENT",
            )
            self.assertTrue(result["metadata"]["quick_probe"]["complete"])

    def test_name_only_non_target_with_target_content_is_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Протокол заседания.txt"
            path.write_text("Ведомость объемов работ\nНаименование работ; Количество; Единица измерения",
                            encoding="utf-8")
            result = Stage5Parser().parse_file(
                9008, {"document_file_id": 108, "physical_download_key": "v5-protocol-target",
                       "local_path": str(path), "file_name": path.name}
            )
            self.assertNotEqual(result["outcome"], "NON_TARGET")
            self.assertTrue(result["metadata"]["quick_probe"]["has_target_markers"])

    def test_scanned_pdf_without_text_layer_is_not_excluded_by_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Протокол заседания.pdf"
            from PyPDF2 import PdfWriter
            writer = PdfWriter()
            writer.add_blank_page(width=100, height=100)
            with path.open("wb") as stream:
                writer.write(stream)
            probe = probe_file(path, ".pdf")
            self.assertFalse(probe["complete"])
            self.assertEqual(probe["reason"], "NO_TEXT_LAYER")

    def test_generic_name_is_retained_and_admin_is_excluded(self):
        self.assertEqual(classify_name("Приложение 1.xlsx"), "UNKNOWN")
        self.assertEqual(classify_name("Протокол заседания.pdf"), "NON_TARGET_BY_NAME")
        self.assertEqual(classify_name("ПСД локальная смета.pdf"), "TARGET_BY_NAME")
        self.assertEqual(classify_name("~$Смета.xlsx"), "NON_TARGET_BY_NAME")

    def test_target_name_with_prose_is_not_successful_parse(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Локальная смета.docx"
            document = Document()
            document.add_paragraph("Общая информация о закупке без сметных таблиц")
            document.save(path)
            result = Stage5Parser().parse_file(
                9005, {"document_file_id": 106, "physical_download_key": "v5-prose",
                       "local_path": str(path), "file_name": path.name}
            )
            self.assertEqual(result["outcome"], "REVIEW_REQUIRED")
            self.assertEqual(result["file_name"], path.name)

    def test_cleanup_is_off_by_default_after_job_completion(self):
        class Repo:
            lease_seconds = 60
            def heartbeat(self, *args): return True
            def heartbeat_progress(self, *args): return True
            def save_document_progress(self, *args): return True
            def complete(self, *args): return True
            def cleanup_persisted_file(self, *args): raise AssertionError("cleanup must stay disabled")

        parser = Mock()
        parser.logger = Mock()
        parser.parse_file.return_value = {"document_file_id": 1, "outcome": "TARGET_READY"}
        item = {"document_file_id": 1, "file_name": "a.xlsx"}
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("STAGE5_AUTO_CLEANUP", None)
            self.assertTrue(process_claimed_job(
                Repo(), parser, {"id": 1, "lease_token": "token", "procurement_id": 2, "file_manifest": [item]}
            ))

    def test_result_metadata_persists_filename_for_cumulative_reporting(self):
        result=Stage5Parser._result(7,{"local_path":"/store/Смета.xlsx","file_name":"Смета.xlsx"},"a"*64,"TARGET_READY",{})
        self.assertEqual(result["metadata"]["file_name"],"Смета.xlsx")
        self.assertEqual(result["parser_version"],"stage5-v3")

    def test_parser_version_changes_queue_fingerprint(self):
        manifest=[{"document_file_id":1,"physical_download_key":"v5-a","file_size_bytes":42}]
        v1=manifest_fingerprint(manifest,"stage5-v1")
        v2=manifest_fingerprint(manifest,"stage5-v2")
        v3=manifest_fingerprint(manifest,"stage5-v3")
        self.assertEqual(v2,manifest_fingerprint(manifest,"stage5-v2"))
        self.assertNotEqual(v1,v2)
        self.assertNotEqual(v2,v3)

    def test_producer_excludes_already_resolved_current_version_files(self):
        self.assertIn("r.document_file_id=df.id", PRODUCER_SQL)
        self.assertIn("r.parser_version=%s", PRODUCER_SQL)
        self.assertNotIn("r.outcome IN", PRODUCER_SQL)
        self.assertIn("df.local_deleted_at IS NULL", PRODUCER_SQL)
        self.assertIn("r.physical_download_key=df.physical_download_key", PRODUCER_SQL)

    def test_enqueue_does_not_duplicate_active_procurement(self):
        class Cursor:
            def __init__(self): self.calls=[]
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def execute(self, sql, params=None): self.calls.append((sql,params))
            def fetchone(self): return (901,"QUEUED")
        class Connection:
            def __init__(self): self.cursor_instance=Cursor()
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def cursor(self): return self.cursor_instance
        connection=Connection()
        repository=Stage5ParseQueueRepository({})
        repository._connect=lambda: connection
        result=repository.enqueue(9006,"new-parser-fingerprint",[],"GOLD")
        self.assertEqual(result,{"result":"ALREADY_EXISTS","job_id":901,"status":"QUEUED"})
        self.assertEqual(len(connection.cursor_instance.calls),1)
        self.assertIn("status IN ('QUEUED','PROCESSING')",connection.cursor_instance.calls[0][0])

    def test_unknown_content_is_retained_for_review(self):
        self.assertEqual(classify_content("\u041e\u0431\u0449\u0430\u044f \u0438\u043d\u0444\u043e\u0440\u043c\u0430\u0446\u0438\u044f", {})[0], "REVIEW_REQUIRED")
        self.assertEqual(
            classify_content("\u041d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435 | \u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e | \u0426\u0435\u043d\u0430", {1: {}, 2: {}, 3: {}})[0],
            "REVIEW_REQUIRED",
        )
        table_rows={
            1:{"cells":[{"text":"\u041d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435"},{"text":"\u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e"},{"text":"\u0426\u0435\u043d\u0430"}]},
            2:{"cells":[{"text":"\u0429\u0435\u0431\u0435\u043d\u044c"},{"text":"12"},{"text":"100"}]},
        }
        self.assertEqual(
            classify_content("\u041d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435 | \u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e | \u0426\u0435\u043d\u0430", table_rows)[0],
            "TARGET_BY_CONTENT",
        )

    def test_gsfx_retains_native_fields_and_empty_is_not_success(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ЛСР.gsfx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(
                    "Data.xml",
                    '<Document><Position Caption="Щебень" Quantity="12.5" Units="м3" Code="01-02"/></Document>',
                )
            result = Stage5Parser().parse_file(
                9004, {"document_file_id": 104, "physical_download_key": "v5-test",
                       "local_path": str(path), "file_name": path.name}
            )
            self.assertEqual(result["outcome"], "TARGET_READY")
            self.assertEqual(result["structured_data"][1]["attributes"]["Quantity"], "12.5")
            empty = Path(directory) / "empty.gsfx"
            with zipfile.ZipFile(empty, "w"):
                pass
            self.assertEqual(
                Stage5Parser().parse_file(
                    9004, {"document_file_id": 105, "local_path": str(empty), "file_name": empty.name}
                )["outcome"],
                "REVIEW_REQUIRED",
            )

    def test_tsv_cells_provenance_and_standard_result_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "estimate.tsv"
            path.write_text("Наименование\tЕд.изм.\tКоличество\nЩебень\tм3\t12.5\n", encoding="utf-8")
            text, rows = TsvParser().parse_with_meta(path)
            self.assertIn("Щебень | м3 | 12.5", text)
            self.assertEqual(rows[2]["cells"][2]["cell_address"], "C2")
            result = Stage5Parser().parse_file(
                9001, {"document_file_id": 101, "physical_download_key": "v5:source:101",
                       "local_path": str(path), "file_name": path.name,
                       "archive_member_path": "root/estimate.tsv"}
            )
            self.assertEqual(result["document_file_id"], 101)
            self.assertEqual(result["physical_download_key"], "v5:source:101")
            self.assertEqual(result["source_path"], str(path))
            self.assertEqual(result["metadata"]["provenance"]["archive_member_path"], "root/estimate.tsv")
            self.assertEqual(result["content_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            cursor = CaptureCursor()
            Stage5ParseQueueRepository({})._save_results(cursor, [result])
            _, params = cursor.calls[0]
            self.assertEqual(params[0:8], (
                9001, 101, "v5:source:101", result["content_sha256"],
                "TsvParser", "stage5-v3", result["outcome"], result["text_content"],
            ))
            self.assertEqual(params[8].adapted, result["structured_data"])
            self.assertEqual(params[9], str(path))
            self.assertEqual(params[10], "root/estimate.tsv")

    def test_csv_rows_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "estimate.csv"
            path.write_text("Name,Unit,Qty\nStone,m3,12\n", encoding="utf-8")
            text, rows = CsvParser().parse_with_meta(path)
            self.assertIn("Stone | m3 | 12", text)
            self.assertEqual(rows[2]["cells"][2]["cell_address"], "C2")

    def test_xlsx_cells_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "estimate.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Local estimate"
            sheet.append(["Name", "Unit", "Qty", "Price", "Total"])
            sheet.append(["Stone", "m3", 12.5, 800, 10000])
            workbook.save(path)
            text, rows = ExcelParser().parse_with_meta(path)
            self.assertIn("Stone | m3 | 12.5 | 800 | 10000", text)
            self.assertEqual(rows[2]["sheet_name"], "Local estimate")
            self.assertEqual(rows[2]["cells"][2]["cell_address"], "C2")

    def test_ods_cells_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "estimate.ods"
            content = """<office:document-content
              xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
              xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
              xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
              <office:body><office:spreadsheet><table:table table:name="Estimate">
              <table:table-row><table:table-cell office:value-type="string"><text:p>Name</text:p></table:table-cell>
              <table:table-cell office:value-type="string"><text:p>Qty</text:p></table:table-cell></table:table-row>
              <table:table-row><table:table-cell office:value-type="string"><text:p>Stone</text:p></table:table-cell>
              <table:table-cell office:value-type="float" office:value="12.5"><text:p>12.5</text:p></table:table-cell>
              </table:table-row></table:table></office:spreadsheet></office:body></office:document-content>"""
            make_odf(path, content)
            text, rows = OdsParser().parse_with_meta(path)
            self.assertIn("Stone | 12.5", text)
            self.assertEqual(rows[2]["sheet_name"], "Estimate")
            self.assertEqual(rows[2]["cells"][1]["cell_address"], "B2")

    def test_odt_retains_table_cells_and_prose(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "estimate.odt"
            content = """<office:document-content
              xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
              xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
              xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
              <office:body><office:text><text:p>Estimate note</text:p>
              <table:table table:name="Estimate"><table:table-row>
              <table:table-cell><text:p>Name</text:p></table:table-cell>
              <table:table-cell><text:p>Qty</text:p></table:table-cell></table:table-row>
              <table:table-row><table:table-cell><text:p>Stone</text:p></table:table-cell>
              <table:table-cell><text:p>12.5</text:p></table:table-cell></table:table-row>
              </table:table></office:text></office:body></office:document-content>"""
            make_odf(path, content)
            text, rows = OdtParser().parse_with_meta(path)
            self.assertIn("Estimate note", text)
            self.assertIn("Stone | 12.5", text)
            self.assertEqual(rows[2]["cells"][1]["cell_address"], "B2")

    @unittest.skipUnless(shutil.which("libreoffice"), "LibreOffice is required to synthesize legacy office fixtures")
    def test_xls_and_doc_table_rows_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            xlsx = root / "estimate.xlsx"
            workbook = Workbook()
            workbook.active.append(["Name", "Qty"])
            workbook.active.append(["Stone", 12.5])
            workbook.save(xlsx)
            xls_dir = root / "xls"
            xls_dir.mkdir()
            subprocess.run(
                ["libreoffice", "--headless", f"-env:UserInstallation={(root / 'profile-xls').as_uri()}",
                 "--convert-to", "xls", "--outdir", str(xls_dir), str(xlsx)],
                check=True, capture_output=True, timeout=60,
            )
            text, rows = XlsParser().parse_with_meta(xls_dir / "estimate.xls")
            self.assertIn("Stone", text)
            self.assertEqual(rows[2]["cells"][1]["cell_address"], "B2")

            document = Document()
            table = document.add_table(rows=2, cols=2)
            table.cell(0, 0).text = "Name"
            table.cell(0, 1).text = "Qty"
            table.cell(1, 0).text = "Stone"
            table.cell(1, 1).text = "12.5"
            docx = root / "source.docx"
            document.save(docx)
            doc_dir = root / "doc"
            doc_dir.mkdir()
            subprocess.run(
                ["libreoffice", "--headless", f"-env:UserInstallation={(root / 'profile-doc').as_uri()}",
                 "--convert-to", "doc", "--outdir", str(doc_dir), str(docx)],
                check=True, capture_output=True, timeout=60,
            )
            doc_path = doc_dir / "source.doc"
            self.assertTrue(doc_path.is_file())
            text, rows = DocParser().parse_with_meta(doc_path)
            self.assertIn("Stone", text)
            # LibreOffice's synthetic DOC fixture flattens the table during DOC conversion;
            # real DocBook table preservation is exercised separately below.
            self.assertTrue("Stone" in text)

    @unittest.skipUnless(shutil.which("libreoffice"), "LibreOffice is required to synthesize PDF table fixture")
    def test_pdf_table_cells_and_addresses_are_retained(self):
        from tender_documents_research.document_processor.parsers.pdf_parser import PdfParser
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document = Document()
            table = document.add_table(rows=2, cols=2)
            table.style = "Table Grid"
            for cell, value in zip(
                [table.cell(0, 0), table.cell(0, 1), table.cell(1, 0), table.cell(1, 1)],
                ["Name", "Qty", "Stone", "12.5"],
            ):
                cell.text = value
            source = root / "estimate.docx"
            document.save(source)
            output = root / "pdf"
            output.mkdir()
            subprocess.run(
                ["libreoffice", "--headless",
                 f"-env:UserInstallation={(root / 'profile-pdf').as_uri()}",
                 "--convert-to", "pdf", "--outdir", str(output), str(source)],
                check=True, capture_output=True, timeout=60,
            )
            text, rows = PdfParser().parse_with_meta(output / "estimate.pdf")
            self.assertIn("Stone | 12.5", text)
            table_rows = [row for row in rows.values() if "cells" in row]
            self.assertEqual(len(table_rows), 2)
            self.assertEqual(table_rows[1]["cells"][1]["cell_address"], "B2")

    def test_docx_table_cells_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "estimate.docx"
            document = Document()
            table = document.add_table(rows=2, cols=2)
            table.cell(0, 0).text = "Name"
            table.cell(0, 1).text = "Qty"
            table.cell(1, 0).text = "Stone"
            table.cell(1, 1).text = "12.5"
            document.save(path)
            text, rows = WordParser().parse_with_meta(path)
            self.assertIn("Stone | 12.5", text)
            self.assertEqual(rows[2]["cells"][1]["cell_address"], "B2")

    def test_xlsm_table_cells_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "estimate.xlsm"
            workbook = Workbook()
            workbook.active.title = "Local estimate"
            workbook.active.append(["Name", "Qty"])
            workbook.active.append(["Stone", 12.5])
            workbook.save(path)
            text, rows = ExcelParser().parse_with_meta(path)
            self.assertIn("Stone | 12.5", text)
            self.assertEqual(rows[2]["sheet_name"], "Local estimate")
            self.assertEqual(rows[2]["cells"][1]["cell_address"], "B2")

    def test_document_progress_is_saved_under_current_lease(self):
        class FakeCursor:
            def __init__(self):
                self.calls=[]
                self.rowcount=1
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def execute(self,sql,params=None):
                self.calls.append((sql,params))
            def fetchone(self):
                return ([{"document_file_id": 303}],)
        class FakeConnection:
            def __init__(self): self.cur=FakeCursor()
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def cursor(self): return self.cur
        connection=FakeConnection()
        repository=Stage5ParseQueueRepository({})
        repository._connect=lambda: connection
        result={"procurement_id":9201,"document_file_id":303,
                "physical_download_key":"v5-test-303",
                "content_sha256":hashlib.sha256(b"table").hexdigest(),
                "parser_name":"TsvParser","parser_version":"stage5-v1",
                "outcome":"TARGET_READY","text_content":"Stone | 12.5",
                "structured_data":{"2":{"cells":[{"value":"Stone"}]}},
                "source_path":"/docs/estimate.tsv","archive_member_path":"root/estimate.tsv",
                "metadata":{"rows":1}}
        self.assertTrue(repository.save_document_progress(13,"lease-token",result))
        self.assertTrue(any("INSERT INTO public.stage5_parse_results" in sql for sql,_ in connection.cur.calls))
        self.assertTrue(any("UPDATE public.stage5_parse_jobs SET heartbeat_at" in sql for sql,_ in connection.cur.calls))
        self.assertTrue(any("UPDATE public.stage5_parse_attempts SET heartbeat_at" in sql for sql,_ in connection.cur.calls))

    def test_complete_archive_container_can_be_cleaned_after_manifest_result(self):
        from datetime import datetime, timezone
        class FakeCursor:
            def __init__(self): self.calls=[]; self.rowcount=1; self.next_row=None
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def execute(self,sql,params=None):
                self.calls.append((sql,params))
                if "has_column_privilege" in sql: self.next_row=(True,)
                elif "r.outcome IN ('TARGET_READY','NON_TARGET','CONTAINER_ONLY')" in sql: self.next_row=(1,)
                elif "CROSS JOIN LATERAL jsonb_array_elements" in sql: self.next_row=None
                elif "UPDATE public.document_files SET local_deleted_at" in sql: self.next_row=(datetime.now(timezone.utc),)
                else: self.next_row=None
            def fetchone(self): row,self.next_row=self.next_row,None; return row
        class FakeConnection:
            def __init__(self, cursors): self.cur=FakeCursor(); cursors.append(self.cur)
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def cursor(self): return self.cur
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); path=root/'bundle.zip'; path.write_bytes(b'validated archive')
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            expected_bytes=0 if path.stat().st_nlink > 1 else path.stat().st_blocks * 512
            cursors=[]; repository=Stage5ParseQueueRepository({})
            repository._connect=lambda: FakeConnection(cursors)
            result={"procurement_id":9202,"document_file_id":304,
                    "physical_download_key":"v5-test-304","content_sha256":digest,
                    "parser_version":"stage5-v1","outcome":"CONTAINER_ONLY",
                    "source_path":str(path)}
            self.assertEqual(repository.cleanup_persisted_file(result,str(root)),"DELETED")
            self.assertFalse(path.exists())
            self.assertTrue(any("UPDATE public.document_files SET local_deleted_at" in sql
                                for cursor in cursors for sql,_ in cursor.calls))
            cleanup_call=next((params for cursor in cursors for sql,params in cursor.calls
                               if "UPDATE public.stage5_parse_results" in sql),None)
            self.assertIsNotNone(cleanup_call)
            self.assertEqual(json.loads(cleanup_call[0])["bytes_freed"],expected_bytes)

    def test_failed_attempt_persists_document_error_path_and_retry_state(self):
        class FakeCursor:
            def __init__(self):
                self.calls = []
                self.rowcount = 1
                self.next_row = None
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def execute(self, sql, params=None):
                self.calls.append((sql, params))
                if "SELECT attempt_count,max_attempts,file_manifest" in sql:
                    self.next_row = (2, 4, [])
                elif "information_schema.columns" in sql:
                    self.next_row = (False,)
            def fetchone(self):
                row, self.next_row = self.next_row, None
                return row

        class FakeConnection:
            def __init__(self):
                self.cur = FakeCursor()
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def cursor(self):
                return self.cur

        connection = FakeConnection()
        repository = Stage5ParseQueueRepository({})
        repository._connect = lambda: connection
        result = {
            "procurement_id": 9200, "document_file_id": 302,
            "physical_download_key": "v5-test-302",
            "content_sha256": hashlib.sha256(b"broken").hexdigest(),
            "parser_name": "XlsParser", "parser_version": "stage5-v1",
            "outcome": "PARSE_ERROR", "text_content": "",
            "structured_data": {}, "source_path": "/docs/estimate.xls",
            "archive_member_path": "root/estimate.xls",
            "metadata": {"error_type": "ValueError", "error": "bad workbook"},
        }
        self.assertTrue(repository.fail(12, "lease-token", "PARSE_ERROR",
                                        "document 302: bad workbook", [result]))
        insert_call = next(call for call in connection.cur.calls
                           if "INSERT INTO public.stage5_parse_results" in call[0])
        saved = insert_call[1]
        metadata = saved[-1].adapted
        self.assertEqual(saved[9], "/docs/estimate.xls")
        self.assertEqual(saved[10], "root/estimate.xls")
        self.assertEqual(metadata["error_type"], "ValueError")
        self.assertEqual(metadata["retry_state"], "RETRY_SCHEDULED")
        self.assertEqual(metadata["job_error_code"], "PARSE_ERROR")
        self.assertTrue(any("UPDATE public.stage5_parse_jobs SET status=%s" in sql
                            and params[0] == "QUEUED"
                            for sql, params in connection.cur.calls))

    def test_docbook_table_cells_are_retained(self):
        xml = """<?xml version="1.0"?><article><table><row><entry>Name</entry><entry>Qty</entry></row>
        <row><entry>Stone</entry><entry>12.5</entry></row></table></article>"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "estimate.doc"
            path.write_bytes(b"fixture")
            parser = DocParser()
            original = subprocess.run
            try:
                subprocess.run = lambda *args, **kwargs: type(
                    "Result", (), {"returncode": 0, "stdout": xml}
                )()
                text, rows = parser.parse_with_meta(path)
            finally:
                subprocess.run = original
        self.assertIn("Stone | 12.5", text)
        self.assertEqual(rows[2]["cells"][1]["cell_address"], "B2")
        self.assertEqual(text, "Name | Qty\nStone | 12.5")

    def test_supported_formats_return_standard_identity_and_provenance_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixtures = {
                ".txt": ("estimate.txt", b"Local estimate\nStone 12.5"),
                ".csv": ("estimate.csv", b"Name,Qty\nStone,12.5"),
                ".tsv": ("estimate.tsv", "Name\tQty\nStone\t12.5".encode()),
            }
            for suffix, (filename, data) in fixtures.items():
                path = root / filename
                path.write_bytes(data)
                result = Stage5Parser().parse_file(
                    9100, {"document_file_id": 201, "physical_download_key": "v5-test-201",
                           "local_path": str(path), "file_name": path.name}
                )
                for key in ("procurement_id", "document_file_id", "physical_download_key",
                            "content_sha256", "parser_version", "outcome", "text_content",
                            "structured_data", "source_path", "metadata"):
                    self.assertIn(key, result, f"{suffix}: {key}")
                self.assertEqual(result["document_file_id"], 201)
                self.assertEqual(result["source_path"], str(path))

            # A syntactically valid blank PDF must be retained for OCR rather than
            # reported as a successful empty parse.
            from PyPDF2 import PdfWriter
            pdf = root / "scan.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=200, height=200)
            with pdf.open("wb") as stream:
                writer.write(stream)
            pdf_result = Stage5Parser().parse_file(
                9100, {"document_file_id": 202, "physical_download_key": "v5-test-202",
                       "local_path": str(pdf), "file_name": pdf.name}
            )
            self.assertEqual(pdf_result["outcome"], "NEEDS_OCR")
            self.assertEqual(pdf_result["document_file_id"], 202)

    def test_manifest_validation_requires_exact_ids(self):
        manifest = [{"document_file_id": 1}, {"document_file_id": 2}]
        results = [{"document_file_id": 1}, {"document_file_id": 2}]
        Stage5ParseQueueRepository._validate_results(results, manifest)
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_DOCUMENT_RESULT_SET"):
            Stage5ParseQueueRepository._validate_results(results[:1], manifest)
        with self.assertRaisesRegex(ValueError, "MANIFEST_MISSING_DOCUMENT_FILE_ID"):
            Stage5ParseQueueRepository._validate_results(results, [{"file_name": "missing-id"}])
        with self.assertRaisesRegex(ValueError, "RESULT_MISSING_DOCUMENT_FILE_ID"):
            Stage5ParseQueueRepository._validate_results([{"outcome": "PARSE_ERROR"}])
        with self.assertRaisesRegex(ValueError, "DUPLICATE_DOCUMENT_IN_MANIFEST"):
            Stage5ParseQueueRepository._validate_results(results, manifest + [manifest[0]])


if __name__ == "__main__":
    unittest.main()
