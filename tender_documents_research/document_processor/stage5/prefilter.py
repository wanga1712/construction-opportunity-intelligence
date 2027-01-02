"""Conservative name/content filter: unknown content is retained for review."""
from __future__ import annotations
import re
from zipfile import ZipFile
from xml.etree import ElementTree
TARGET=re.compile(r"смет|лср|лс\b|оср|сср|gsfx|ведомост.{0,20}(объ[её]м|материал|ресурс|дефект)|спецификац|проектн.{0,12}докум|рабоч.{0,12}докум|псд|пд\b|рд\b|сд\b|объект.{0,12}закуп|quantity|estimate|bill.of.quantities|specification",re.I)
NON_TARGET=re.compile(r"протокол|доверенност|декларац|подпис|лицензи|анкета|извещени|изменени.{0,8}извещени",re.I)
CONTENT=re.compile(r"смет|локальн.{0,10}(расчет|смет)|лср|оср|сср|ведомост.{0,20}(объ[её]м|ресурс|материал)|спецификац|наименован.{0,20}(работ|ресурс|материал)|количеств|единиц.{0,8}измер|цена|стоимост|итого|расценк|quantity|unit price|total",re.I)

def probe_file(path, suffix):
    """Cheap whole-file text probe. It never uses OCR or first-page-only evidence."""
    suffix = str(suffix or "").lower()
    try:
        if suffix in {".txt", ".csv", ".tsv"}:
            raw = path.read_bytes()
            for encoding in ("utf-8-sig", "cp1251", "utf-16"):
                try:
                    text = raw.decode(encoding)
                    break
                except UnicodeDecodeError:
                    text = None
            if text is None:
                return {"complete": False, "reason": "TEXT_ENCODING_UNSUPPORTED"}
            method = "whole_file_text"
        elif suffix == ".pdf":
            from PyPDF2 import PdfReader
            reader = PdfReader(str(path), strict=False)
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
            if not text.strip():
                return {"complete": False, "reason": "NO_TEXT_LAYER"}
            method = "all_pdf_pages_text_layer"
        elif suffix in {".docx", ".odt", ".ods"}:
            member = "word/document.xml" if suffix == ".docx" else "content.xml"
            with ZipFile(path) as archive:
                xml = archive.read(member)
            root = ElementTree.fromstring(xml)
            text = " ".join(x for x in root.itertext() if x)
            method = "whole_document_xml"
        elif suffix in {".xlsx", ".xlsm"}:
            from openpyxl import load_workbook
            book = load_workbook(path, read_only=True, data_only=True)
            try:
                text = "\n".join(" | ".join("" if value is None else str(value) for value in row)
                                   for sheet in book.worksheets for row in sheet.iter_rows(values_only=True))
            finally:
                book.close()
            method = "all_workbook_cells"
        elif suffix == ".gsfx":
            raw = path.read_bytes()
            if raw[:2] == b"PK":
                with ZipFile(path) as archive:
                    pieces = []
                    for name in archive.namelist():
                        if name.lower().endswith((".xml", ".txt")):
                            pieces.append(archive.read(name).decode("utf-8", "ignore"))
                    text = " ".join(pieces)
            else:
                text = raw.decode("utf-8", "ignore")
            method = "whole_gsfx_container_text"
        else:
            return {"complete": False, "reason": "NO_CHEAP_PROBE"}
        markers = sorted(set(m.group(0).lower() for m in CONTENT.finditer(text or "")))
        return {"complete": True, "method": method, "characters": len(text or ""),
                "target_marker_count": len(markers), "target_markers": markers[:30],
                "has_target_markers": bool(markers)}
    except Exception as exc:
        return {"complete": False, "reason": "PROBE_ERROR:" + type(exc).__name__}

def classify_name(name:str, member_path:str|None=None)->str:
    s=" ".join(x for x in (name,member_path or "") if x)
    if any(part.startswith("~$") for part in re.split(r"[/\\\\]+", s)):
        return "NON_TARGET_BY_NAME"
    if TARGET.search(s):return "TARGET_BY_NAME"
    if NON_TARGET.search(s):return "NON_TARGET_BY_NAME"
    return "UNKNOWN"
def classify_content(text:str,line_meta:dict|None)->tuple[str,dict]:
    markers=sorted(set(m.group(0).lower() for m in CONTENT.finditer(text or "")))
    # Parsers include plain prose lines in line_meta too. Count only records
    # carrying actual extracted cells, and require a multi-row table before
    # considering content markers evidence of a successful structured parse.
    table_rows=[]
    for row in (line_meta or {}).values():
        if not isinstance(row,dict):
            continue
        cells=row.get("cells")
        if isinstance(cells,list) and sum(
            1 for cell in cells
            if isinstance(cell,dict) and str(cell.get("text") or "").strip()
        ) >= 2:
            table_rows.append(row)
    details={"content_markers":markers[:30],"table_rows":len(table_rows)}
    if len(table_rows)>=2 and markers:
        return "TARGET_BY_CONTENT",details
    if not (text or "").strip() and not line_meta:
        return "UNDETERMINED",details
    return "REVIEW_REQUIRED",details
