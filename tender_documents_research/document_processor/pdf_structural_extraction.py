"""Coordinate-preserving extraction of estimate rows from born-digital PDFs.

Uses Poppler's pdftotext bbox XML output (text layer only; never OCR).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .embedded_extraction import normalize_unit
from .embedded_extraction import parse_number

_NS = {"x": "http://www.w3.org/1999/xhtml"}
_ITEM = re.compile(r"^\d+(?:\.\d+)+\.?$")


@dataclass
class PdfTableFact:
    row: int
    sheet: str
    product_name_raw: str
    quantity_value: Optional[float]
    quantity_unit: str
    unit_price_value: Optional[float]
    total_price_value: Optional[float]
    source_quote: str
    confidence: float = 0.8
    quantity_raw: Optional[str] = None
    unit_raw: Optional[str] = None
    unit_price_raw: Optional[str] = None
    total_raw: Optional[str] = None
    layout_status: Optional[str] = None


def _run(args: list[str]) -> str:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError("TABLE_EXTRACTION_FAILED") from exc
    if result.returncode:
        raise RuntimeError("TABLE_EXTRACTION_FAILED: " + result.stderr[-500:])
    return result.stdout


def _read_bbox(path: Path) -> tuple[list[list[dict]], int]:
    if not shutil.which("pdftotext"):
        raise RuntimeError("TABLE_EXTRACTION_DEPENDENCY_MISSING: pdftotext")
    with tempfile.TemporaryDirectory(prefix="pdf_bbox_") as temp:
        target = Path(temp) / "bbox.xhtml"
        _run(["pdftotext", "-bbox-layout", str(path), str(target)])
        try:
            root = ET.parse(target).getroot()
        except (ET.ParseError, OSError) as exc:
            raise RuntimeError("TABLE_EXTRACTION_FAILED: invalid bbox XML") from exc
    pages = []
    for page in root.findall(".//x:page", _NS):
        words = []
        for line in page.findall(".//x:line", _NS):
            for word in line.findall("x:word", _NS):
                text = (word.text or "").strip()
                if text:
                    words.append({
                        "x0": float(word.get("xMin", "0")),
                        "x1": float(word.get("xMax", "0")),
                        "y0": float(word.get("yMin", "0")),
                        "y1": float(word.get("yMax", "0")),
                        "text": text,
                    })
        pages.append(words)
    if not pages:
        raise RuntimeError("TABLE_EXTRACTION_FAILED: no page elements in bbox XML")
    if not any(pages):
        raise RuntimeError("PDF_TEXT_LAYER_UNAVAILABLE")
    return pages, len(pages)


def _table_header(words: list[dict]) -> bool:
    full = " ".join(w["text"].lower() for w in words)
    return "наименование конструктивных" in full and "количество" in full and "итого" in full


def _detect_template_id(words: list[dict]) -> Optional[str]:
    """Return an explicit template identity; unmatched layouts are not empty estimates."""
    if _table_header(words):
        return "estimate_116597_v1"
    return None


def inspect_pdf(path: Path) -> tuple[list[PdfTableFact], dict]:
    """Extract numbered estimate rows and return page-level audit counters."""
    pages, pages_total = _read_bbox(Path(path))
    facts: list[PdfTableFact] = []
    audit = []
    table_idx = 0
    for page_no, words in enumerate(pages, 1):
        text_chars = sum(len(w["text"]) + 1 for w in words)
        template_id = _detect_template_id(words)
        header = template_id == "estimate_116597_v1"
        # This estimate template uses stable, visibly labelled x bands:
        # item/name/unit/qty/rate/total. Boundaries are kept in every citation.
        page_rows = 0
        if header:
            table_idx += 1
            markers = [w for w in words if w["x0"] < 48 and _ITEM.fullmatch(w["text"])]
            for marker in markers:
                y = marker["y0"]
                nearby = [w for w in words if abs(w["y0"] - y) <= 2.0]
                def cell(lo: float, hi: float) -> str:
                    return " ".join(w["text"] for w in sorted(
                        (z for z in nearby if lo <= (z["x0"] + z["x1"]) / 2 < hi),
                        key=lambda z: z["x0"],
                    )).strip() or None
                name = cell(48, 300)
                if not name:
                    continue
                unit = cell(300, 365)
                qty = cell(365, 435)
                # The printed rate and total cells touch at x≈513; keep the
                # boundary before the total's leftmost glyph (including its
                # thousands digit) to avoid joining two columns.
                rate = cell(435, 510)
                total = cell(510, 590)
                # Coordinates and raw values are recorded together for every selected cell.
                evidence = []
                for label, lo, hi, raw in (("item", 0, 48, marker["text"]), ("name", 48, 300, name),
                                           ("unit", 300, 365, unit), ("qty", 365, 435, qty),
                                           ("rate", 435, 510, rate), ("total", 510, 590, total)):
                    positions = [z for z in nearby if lo <= (z["x0"] + z["x1"]) / 2 < hi]
                    if positions:
                        x0 = min(z["x0"] for z in positions)
                        x1 = max(z["x1"] for z in positions)
                        y0 = min(z["y0"] for z in positions)
                        y1 = max(z["y1"] for z in positions)
                        evidence.append(
                            f"{label}[x={x0:.2f}:{x1:.2f},y={y0:.2f}:{y1:.2f};"
                            f"column={lo}:{hi}]={raw!r}"
                        )
                unit_norm = normalize_unit(unit or "")[0]
                qv, rv, tv = parse_number(qty), parse_number(rate), parse_number(total)
                status = "FULL_VALUES" if all(v is not None for v in (qv, unit_norm, rv, tv)) else "PARTIAL_VALUES"
                facts.append(PdfTableFact(
                    row=len(facts) + 1, sheet=f"page:{page_no}/table:{table_idx}",
                    product_name_raw=name, quantity_value=qv, quantity_unit=unit_norm or unit or "",
                    unit_price_value=rv, total_price_value=tv,
                    quantity_raw=qty, unit_raw=unit, unit_price_raw=rate, total_raw=total,
                    source_quote=(
                        f"page={page_no}; table={table_idx}; row={marker['text']}; "
                        "headers={item:'№ п/п',name:'Наименование конструктивных решений',"
                        "unit:'Единица измерения',qty:'Количество (объем работ)',"
                        "rate:'Цена за единицу',total:'Итого'}; " + "; ".join(evidence)
                    ),
                    layout_status=status,
                ))
                page_rows += 1
        audit.append({"page_number": page_no, "text_characters": text_chars,
                      "words_with_coordinates": len(words), "horizontal_rules": None,
                      "vertical_rules": None, "table_candidates": int(header),
                      "header_rows": int(header), "data_row_candidates": page_rows})
    if not table_idx:
        raise RuntimeError("UNSUPPORTED_TEMPLATE")
    if not facts:
        raise RuntimeError("NO_ESTIMATE_TABLE_FOUND")
    return facts, {"pages_total": pages_total, "pages_with_tables": sum(x["table_candidates"] for x in audit),
                   "page_audit": audit, "table_index_count": table_idx,
                   "coordinate_method": "pdftotext -bbox-layout; no OCR",
                   "template_id": "estimate_116597_v1"}


def read_pdf_tables(path: Path) -> list[PdfTableFact]:
    """Compatibility adapter for universal_estimate_rows dispatch."""
    return inspect_pdf(path)[0]
