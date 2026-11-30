"""Universal parse-time storage for object/project estimate rows."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from .embedded_extraction import (
    _header_mapping_candidates,
    _is_header,
    _iter_rows,
    _sheet_of,
    _split_row_cells,
    extract_attributes,
    extract_facts,
    normalize_name,
    normalize_unit,
    parse_number,
)
from .goods_fact_gate import GOODS, WORK, classify_fact_kind, is_aggregate_name

EXTRACTOR_VERSION = "UNIVERSAL_ESTIMATE_ROWS_V1"
_WORK_ACTION_RE = re.compile(
    r"(?:^|//\s*)(?:ежемесячн\w*\s+обслуживан|техническ\w*\s+обслуживан|"
    r"монтаж|демонтаж|очистк|копани|засыпк|штукатурк|сборк|"
    r"обследовани|окрашиван|ремонт|рыхлени|разработк\w*\s+грунт)",
    re.IGNORECASE,
)
_SPECIAL_WORK_PATTERNS = {
    "composite_product_installation": re.compile(
        r"^(?=.*(?:установк|монтаж|устройств))"
        r"(?=.*(?:композит|стеклопласт))(?=.*(?:перил|лотк|очистн))",
        re.IGNORECASE | re.DOTALL,
    ),
    "structural_reinforcement": re.compile(
        r"(?:армирован|усилен\w*\s+конструкц|углеродн\w*\s+волокн|"
        r"углеволок|хомут\w*|заделк\w*\s+трещин)",
        re.IGNORECASE,
    ),
    "waterproofing": re.compile(
        r"(?:гидроизоляц|гидрофоб|обмазочн|оклеечн|наплавляем|"
        r"рулонн\w*\s+гидроизоляц|водоизоляц)",
        re.IGNORECASE,
    ),
    "waterproofing_concrete_repair": re.compile(
        r"(?:ремонт\w*\s+бетон|безусадочн|инъекционн\w*\s+состав|"
        r"остановк\w*\s+протеч)",
        re.IGNORECASE,
    ),
    "ground_stabilization": re.compile(
        r"(?:укреплен\w*\s+грунт|стабилизац\w*\s+грунт|"
        r"цементац\w*\s+грунт|ground\s+stabilization)",
        re.IGNORECASE,
    ),
}
_TECHNICAL_PATTERNS = (
    ("power", r"мощност\w*\s*:?\s*([^|,;]{1,60})"),
    ("luminous_flux", r"светов\w*\s+поток\w*\s*:?\s*([^|,;]{1,60})"),
    ("color_temperature", r"цветов\w*\s+температур\w*\s*:?\s*([^|,;]{1,60})"),
    ("cri", r"(?:индекс\s+цветопередач|CRI)\w*\s*:?\s*([^|,;]{1,40})"),
    ("ip", r"\bIP\s*([0-9]{2})\b"),
    ("thickness", r"толщин\w*\s*:?\s*([^|,;]{1,40})"),
    ("height", r"высот\w*\s*:?\s*([^|,;]{1,40})"),
    ("width", r"ширин\w*\s*:?\s*([^|,;]{1,40})"),
    ("length", r"длин\w*\s*:?\s*([^|,;]{1,40})"),
    ("diameter", r"диаметр\w*\s*:?\s*([^|,;]{1,40})"),
    ("material", r"материал\w*\s*:?\s*([^|,;]{1,80})"),
)


@dataclass
class EstimateRow:
    procurement_id: int
    document_name: str
    source_document_id: Optional[int]
    sheet_or_page: Optional[str]
    row_ref: Optional[str]
    name_raw: str
    name_normalized: Optional[str]
    quantity_raw: Optional[str] = None
    quantity_value: Optional[float] = None
    unit_raw: Optional[str] = None
    unit_normalized: Optional[str] = None
    unit_price_raw: Optional[str] = None
    unit_price_value: Optional[float] = None
    total_raw: Optional[str] = None
    total_value: Optional[float] = None
    source_quote: str = ""
    section_code: Optional[str] = None
    section_name: Optional[str] = None
    section_total_value: Optional[float] = None
    section_total_raw: Optional[str] = None
    section_total_source: Optional[str] = None
    row_kind: str = "GOODS"
    special_work_family: Optional[str] = None
    layout_status: Optional[str] = None
    category_code: Optional[str] = None
    subcategory_code: Optional[str] = None
    category_resolution_attempted: bool = False
    technical_attributes: list[dict[str, Any]] = field(default_factory=list)
    category_decision: Optional[dict[str, Any]] = None


def _technical_attributes(name: str, quote: str) -> list[dict[str, Any]]:
    text = f"{name} {quote}"
    out = [
        {
            "attribute_name": attr.attribute_name,
            "attribute_name_normalized": attr.attribute_name_normalized,
            "raw_value": attr.raw_value,
            "normalized_value": attr.normalized_value,
            "numeric_value": attr.numeric_value,
            "unit_raw": attr.unit_raw,
            "unit_normalized": attr.unit_normalized,
            "source_quote": attr.source_quote,
        }
        for attr in extract_attributes(text, "unknown", quote)
    ]
    seen = {
        (row.get("attribute_name_normalized"), row.get("raw_value"))
        for row in out
    }
    for code, pattern in _TECHNICAL_PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            raw_value = match.group(0).strip()
            key = (code, raw_value)
            if key in seen:
                continue
            seen.add(key)
            out.append(
                {
                    "attribute_name": code.replace("_", " "),
                    "attribute_name_normalized": code,
                    "raw_value": raw_value,
                    "normalized_value": (
                        match.group(1).strip() if match.groups() else raw_value
                    ),
                    "numeric_value": None,
                    "unit_raw": None,
                    "unit_normalized": None,
                    "source_quote": quote[:500],
                }
            )
    return out


def classify_estimate_row(name: str, entity_type: str = "PRODUCT") -> tuple[str, Optional[str]]:
    if is_aggregate_name(name):
        return "AGGREGATE", None
    for family, pattern in _SPECIAL_WORK_PATTERNS.items():
        if pattern.search(name):
            return "SPECIAL_WORK_REVIEW", family
    if _WORK_ACTION_RE.search(name):
        return "GENERIC_WORK", None
    kind = classify_fact_kind(entity_type=entity_type, name=name)
    if kind == WORK:
        return "GENERIC_WORK", None
    if kind == GOODS:
        return "GOODS", None
    return "OTHER", None


def row_from_fact(
    fact: Any,
    *,
    procurement_id: int,
    document_name: str,
    source_document_id: Optional[int],
) -> EstimateRow:
    name = str(getattr(fact, "product_name_raw", "") or "")
    quote = str(getattr(fact, "source_quote", "") or "")
    unit_raw = getattr(fact, "unit_raw", None) or getattr(
        fact, "quantity_unit", None
    )
    unit_normalized = getattr(fact, "unit_normalized", None)
    if unit_normalized is None and unit_raw:
        unit_normalized = normalize_unit(str(unit_raw))[0]
    unit_price_raw = getattr(fact, "unit_price_raw", None)
    unit_price_value = getattr(fact, "unit_price_value", None)
    # Some unsupported table layouts shift a technical-description cell into
    # the price column. If its raw text is the item name itself, retain the
    # source evidence but never publish the parser's concatenated numeric guess.
    if (
        getattr(fact, "layout_status", None) == "UNSUPPORTED_LAYOUT"
        and unit_price_raw is not None
        and normalize_name(str(unit_price_raw)) == normalize_name(name)
    ):
        unit_price_value = None
    row_kind, work_family = classify_estimate_row(
        name, str(getattr(fact, "entity_type", "PRODUCT") or "PRODUCT")
    )
    return EstimateRow(
        procurement_id=procurement_id,
        document_name=document_name,
        source_document_id=source_document_id,
        sheet_or_page=(
            str(
                getattr(fact, "sheet", None)
                or getattr(fact, "sheet_name", None)
                or getattr(fact, "page_or_sheet", None)
            )
            if (
                getattr(fact, "sheet", None)
                or getattr(fact, "sheet_name", None)
                or getattr(fact, "page_or_sheet", None)
            )
            else None
        ),
        row_ref=(
            str(getattr(fact, "row", None))
            if getattr(fact, "row", None) is not None
            else (
                str(getattr(fact, "row_or_line", None))
                if getattr(fact, "row_or_line", None) is not None
                else None
            )
        ),
        name_raw=name,
        name_normalized=normalize_name(name),
        quantity_raw=(
            str(getattr(fact, "quantity_raw", None))
            if getattr(fact, "quantity_raw", None) is not None
            else (
                str(getattr(fact, "quantity_value"))
                if getattr(fact, "quantity_value", None) is not None else None
            )
        ),
        quantity_value=getattr(fact, "quantity_value", None),
        unit_raw=str(unit_raw) if unit_raw else None,
        unit_normalized=unit_normalized,
        unit_price_raw=(
            str(unit_price_raw)
            if unit_price_raw is not None
            else (
                str(unit_price_value)
                if unit_price_value is not None else None
            )
        ),
        unit_price_value=unit_price_value,
        total_raw=(
            str(getattr(fact, "total_price_raw", None))
            if getattr(fact, "total_price_raw", None) is not None
            else (
                str(getattr(fact, "line_total_raw", None))
                if getattr(fact, "line_total_raw", None) is not None
                else (
                    str(
                        getattr(
                            fact,
                            "total_raw",
                            getattr(
                                fact,
                                "total_price_value",
                                getattr(fact, "line_total_value", None),
                            ),
                        )
                    )
                    if getattr(
                        fact,
                        "total_raw",
                        getattr(
                            fact,
                            "total_price_value",
                            getattr(fact, "line_total_value", None),
                        ),
                    ) is not None
                    else None
                )
            )
        ),
        total_value=getattr(
            fact,
            "total_price_value",
            getattr(fact, "line_total_value", None),
        ),
        source_quote=quote,
        section_code=getattr(fact, "section_code", None),
        section_name=getattr(fact, "section_name", None),
        section_total_value=getattr(fact, "section_total_price_value", None),
        section_total_raw=getattr(fact, "section_total_price_raw", None),
        section_total_source=getattr(fact, "section_total_source", None),
        row_kind=row_kind,
        special_work_family=work_family,
        layout_status=getattr(fact, "layout_status", None),
        technical_attributes=_technical_attributes(name, quote),
    )


def extract_universal_estimate_rows(
    path: Path,
    *,
    procurement_id: int,
    document_name: str,
    source_document_id: Optional[int],
    text: Optional[str] = None,
    line_meta: Optional[dict[int, Any]] = None,
) -> list[EstimateRow]:
    """Extract rows without category resolution.

    XLS/XLSX, DOC/DOCX and recognized-template PDF structural branches are
    authoritative and never merge generic text-derived rows. An unmatched PDF
    uses the existing text/OCR result. GSFX uses its native record parser and
    ignores the optional text argument.
    """
    facts: list[Any] = []
    suffix = path.suffix.lower()
    structural_extraction_handled = False
    if suffix in {".xlsx", ".xlsm"}:
        from .smeta_forma_4b import detect_forma_4b, read_estimate, xlsx_sheet_names
        from .xlsx_table_reader import read_tables

        facts = (
            read_estimate(path, include_all_rows=True)
            if detect_forma_4b(xlsx_sheet_names(path))
            else read_tables(path, include_descriptive=True)
        )
        structural_extraction_handled = True
    elif suffix == ".xls":
        from .xls_structural_extraction import read_xls_tables

        facts = read_xls_tables(path)
        structural_extraction_handled = True
    elif suffix == ".doc":
        from .doc_structural_extraction import read_doc_tables

        facts = read_doc_tables(path)
        structural_extraction_handled = True
    elif suffix == ".docx":
        from .doc_structural_extraction import read_docx_tables

        facts = read_docx_tables(path)
        structural_extraction_handled = True
    elif suffix == ".pdf":
        from .pdf_template_router import extract_pdf_facts

        facts, structural_extraction_handled = extract_pdf_facts(
            path,
            procurement_id=procurement_id,
            document_name=document_name,
            source_document_id=source_document_id,
            text=text,
            line_meta=line_meta,
        )
    elif suffix == ".gsfx":
        # GSFX has a native record parser. Its records are authoritative; the
        # optional generic text argument is intentionally ignored.
        from .parsers.gsfx_parser import GsfxParser

        records = GsfxParser().extract_estimate_records(path)
        rows = []
        for record in records:
            name = str(record.get("name_raw") or "").strip()
            unit_raw = record.get("unit_raw")
            unit_normalized, _family = normalize_unit(unit_raw or "")
            quantity_raw = record.get("quantity_raw")
            price_raw = record.get("unit_price_raw")
            row_kind = str(record.get("row_kind") or "GOODS")
            rows.append(
                EstimateRow(
                    procurement_id=procurement_id,
                    document_name=document_name,
                    source_document_id=source_document_id,
                    sheet_or_page=None,
                    row_ref=record.get("row_ref"),
                    name_raw=name,
                    name_normalized=normalize_name(name),
                    quantity_raw=quantity_raw,
                    quantity_value=parse_number(quantity_raw),
                    unit_raw=unit_raw,
                    unit_normalized=unit_normalized,
                    unit_price_raw=price_raw,
                    unit_price_value=parse_number(price_raw),
                    total_raw=record.get("total_raw"),
                    total_value=parse_number(record.get("total_raw")),
                    source_quote=str(record.get("source_quote") or ""),
                    section_name=record.get("section_name"),
                    row_kind=row_kind,
                    layout_status=(
                        "PARTIAL_VALUES"
                        if quantity_raw or price_raw
                        else "UNSUPPORTED_LAYOUT"
                    ),
                    technical_attributes=_technical_attributes(name, str(record.get("source_quote") or "")),
                )
            )
        return rows
    elif text:
        facts = extract_facts(
            procurement_id=procurement_id,
            category_code="unknown",
            document_name=document_name,
            text=text,
            line_meta=line_meta,
            source_document_id=source_document_id,
        )
    rows = [
        row_from_fact(
            fact,
            procurement_id=procurement_id,
            document_name=document_name,
            source_document_id=source_document_id,
        )
        for fact in facts
        if str(getattr(fact, "product_name_raw", "") or "").strip()
    ]
    if text and not structural_extraction_handled:
        captured_quotes = {
            str(getattr(fact, "source_quote", "") or "")
            for fact in facts
        }
        mappings: dict[Any, Any] = {}
        for line_no, row_text, meta in _iter_rows(text, line_meta):
            if row_text[:500] in captured_quotes:
                continue
            cells = _split_row_cells(row_text, meta)
            if not cells:
                continue
            layout_cells = (
                [
                    str(cell.get("text", "")).strip()
                    for cell in meta.get("cells") or []
                ]
                if meta.get("cells")
                else cells
            )
            table_key = (
                meta.get("table_index"),
                meta.get("sheet_name"),
                meta.get("file", ""),
            )
            mapping = _header_mapping_candidates(layout_cells, meta)
            if mapping:
                mappings[table_key] = mapping
                continue
            active = mappings.get(table_key)
            if active is None and all(_is_header(cell) for cell in layout_cells):
                continue
            name = ""
            if active and active.by_index.get("name"):
                index = active.by_index["name"][0]
                if index < len(layout_cells):
                    name = layout_cells[index]
            if not name:
                name = max(
                    layout_cells,
                    key=lambda cell: sum(ch.isalpha() for ch in cell),
                )
            if sum(ch.isalpha() for ch in name) < 3:
                continue
            quantity = unit_raw = unit_normalized = price = total = None
            quantity_raw = unit_price_raw = total_raw = None
            if active:
                for index in active.by_index.get("qty", ()):
                    if index < len(layout_cells):
                        raw = layout_cells[index]
                        if raw.strip() and quantity_raw is None:
                            quantity_raw = raw
                        quantity = parse_number(raw)
                        if quantity is not None:
                            quantity_raw = raw
                            break
                for index in active.by_index.get("unit", ()):
                    if index < len(layout_cells) and layout_cells[index]:
                        unit_raw = layout_cells[index]
                        break
                for index in active.by_index.get("price", ()):
                    if index < len(layout_cells):
                        raw = layout_cells[index]
                        if raw.strip() and unit_price_raw is None:
                            unit_price_raw = raw
                        price = parse_number(raw)
                        if price is not None:
                            unit_price_raw = raw
                            break
                for index in active.by_index.get("total", ()):
                    if index < len(layout_cells):
                        raw = layout_cells[index]
                        if raw.strip() and total_raw is None:
                            total_raw = raw
                        total = parse_number(raw)
                        if total is not None:
                            total_raw = raw
                            break
            if unit_raw:
                unit_normalized = normalize_unit(unit_raw)[0]
            row_kind, work_family = classify_estimate_row(name)
            technical_attributes = _technical_attributes(name, row_text)
            if (
                active is None
                and not technical_attributes
                and row_kind not in {"SPECIAL_WORK_REVIEW", "AGGREGATE"}
                and quantity is None
                and price is None
                and total is None
            ):
                continue
            rows.append(
                EstimateRow(
                    procurement_id=procurement_id,
                    document_name=document_name,
                    source_document_id=source_document_id,
                    sheet_or_page=_sheet_of(meta),
                    row_ref=f"line{line_no}",
                    name_raw=name,
                    name_normalized=normalize_name(name),
                    quantity_raw=(
                        quantity_raw
                        if quantity_raw is not None
                        else (str(quantity) if quantity is not None else None)
                    ),
                    quantity_value=quantity,
                    unit_raw=unit_raw,
                    unit_normalized=unit_normalized,
                    unit_price_raw=(
                        unit_price_raw
                        if unit_price_raw is not None
                        else (str(price) if price is not None else None)
                    ),
                    unit_price_value=price,
                    total_raw=(
                        total_raw
                        if total_raw is not None
                        else (str(total) if total is not None else None)
                    ),
                    total_value=total,
                    source_quote=row_text,
                    row_kind=row_kind,
                    special_work_family=work_family,
                    layout_status="RAW_ROW_CAPTURE",
                    technical_attributes=technical_attributes,
                )
            )
    from .estimate_row_section_context import attach_estimate_row_sections

    attach_estimate_row_sections(rows)
    return rows
