"""Fail-closed DOC conversion and source-table row reconstruction."""
from __future__ import annotations

import re
import subprocess
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Optional

from .embedded_extraction import normalize_unit
from .xlsx_table_reader import (
    TableFact,
    _column_name,
    _select_row_values,
)

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class DocConversionError(RuntimeError):
    """DOC conversion or converted-document validation failed."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        super().__init__(f"{code}: {detail}" if detail else code)


def _stderr_text(result: subprocess.CompletedProcess) -> str:
    raw = result.stderr or b""
    if isinstance(raw, bytes):
        raw = raw.decode(errors="replace")
    return str(raw).strip()[-500:]


def _convert_docx(
    path: Path,
    output_dir: Path,
    profile_dir: Path,
    *,
    runner=subprocess.run,
) -> Path:
    command = [
        "soffice", "--headless", "--norestore", "--nolockcheck",
        "--nodefault", f"-env:UserInstallation={profile_dir.as_uri()}",
        "--convert-to", "docx", "--outdir", str(output_dir), str(path),
    ]
    try:
        result = runner(command, capture_output=True, timeout=240, check=False)
    except FileNotFoundError as exc:
        raise DocConversionError("SOFFICE_MISSING", str(exc)) from exc
    except subprocess.TimeoutExpired as exc:
        raise DocConversionError("CONVERSION_TIMEOUT", str(exc)) from exc
    except OSError as exc:
        raise DocConversionError("CONVERSION_EXECUTION_FAILED", str(exc)) from exc
    if result.returncode != 0:
        raise DocConversionError(
            "CONVERSION_NONZERO_EXIT",
            f"returncode={result.returncode}; stderr={_stderr_text(result)}",
        )
    outputs = sorted(output_dir.glob("*.docx"))
    if not outputs:
        raise DocConversionError("CONVERSION_OUTPUT_MISSING")
    if len(outputs) != 1:
        raise DocConversionError("CONVERSION_OUTPUT_AMBIGUOUS", f"docx_files={len(outputs)}")
    try:
        with zipfile.ZipFile(outputs[0]) as archive:
            if archive.testzip() is not None:
                raise ValueError("corrupt ZIP member")
            document = ET.fromstring(archive.read("word/document.xml"))
        if document.tag != f"{_W}document":
            raise ValueError("missing Word document root")
    except Exception as exc:
        raise DocConversionError("CONVERTED_DOCUMENT_INVALID", str(exc)) from exc
    return outputs[0]


def _cell_text(cell: ET.Element) -> str:
    return " ".join(
        text.strip()
        for text in (node.text or "" for node in cell.iter(f"{_W}t"))
        if text
    ).strip()


def _row_cells(row: ET.Element, grid_width: int, *, expand_spans: bool) -> list[str]:
    values: list[str] = []
    for cell in row.findall(f"{_W}tc"):
        text = _cell_text(cell)
        props = cell.find(f"{_W}tcPr")
        span_node = props.find(f"{_W}gridSpan") if props is not None else None
        span = int(span_node.get(f"{_W}val", "1")) if span_node is not None else 1
        values.append(text)
        values.extend([text if expand_spans else ""] * max(0, span - 1))
    return (values + [""] * grid_width)[:grid_width]


def _header_mapping(parent: list[str], child: list[str]) -> Optional[dict[str, list[str]]]:
    paths = [" ".join(v for v in (p, c) if v).lower() for p, c in zip(parent, child)]
    name = next((i for i, path in enumerate(paths) if "наименован" in path), None)
    unit = next((i for i, path in enumerate(paths) if "единиц" in path and "измер" in path), None)
    qty_group = [i for i, path in enumerate(paths) if "количеств" in path]
    qty = next((i for i in qty_group if "всего с учетом коэффициентов" in paths[i]), None)
    price = next((i for i, path in enumerate(paths) if "стоимост" in path and "на единицу измерения в текущем уровне цен" in path), None)
    total = next((i for i, path in enumerate(paths) if "всего в текущем уровне цен" in path), None)
    if name is None or unit is None or qty is None or price is None or total is None:
        return None
    return {
        "name": [_column_name(name + 1)],
        "unit": [_column_name(unit + 1)],
        "qty": [_column_name(qty + 1)],
        "price": [_column_name(price + 1)],
        "total": [_column_name(total + 1)],
    }


def _table_facts(document: ET.Element) -> list[TableFact]:
    facts: list[TableFact] = []
    tables = document.findall(f".//{_W}tbl")
    for table_index, table in enumerate(tables, start=1):
        grid = table.find(f"{_W}tblGrid")
        grid_width = len(grid.findall(f"{_W}gridCol")) if grid is not None else 0
        rows = table.findall(f"./{_W}tr")
        if not grid_width:
            grid_width = max((len(row.findall(f"{_W}tc")) for row in rows), default=0)
        values = [_row_cells(row, grid_width, expand_spans=False) for row in rows]
        mapping = None
        header_path = None
        data_start = 0
        for index in range(len(rows) - 1):
            parent = _row_cells(rows[index], grid_width, expand_spans=True)
            child = _row_cells(rows[index + 1], grid_width, expand_spans=False)
            candidate = _header_mapping(parent, child)
            if candidate:
                mapping = candidate
                header_path = {
                    _column_name(i + 1): " ".join(v for v in (parent[i], child[i]) if v)
                    for i in range(grid_width)
                    if parent[i] or child[i]
                }
                data_start = index + 2
                break
        if mapping is None:
            continue
        for row_index in range(data_start, len(rows)):
            row = values[row_index]
            cells = {_column_name(i + 1): v for i, v in enumerate(row) if v}
            name = str(cells.get(mapping["name"][0]) or "").strip()
            if not name:
                continue
            unit = str(cells.get(mapping["unit"][0]) or "").strip() or None
            unit_normalized = normalize_unit(unit)[0] if unit else None
            selected = _select_row_values(cells, mapping, unit_normalized)
            evidence_columns = [
                mapping["name"][0], mapping["unit"][0],
                selected["quantity_column"], selected["price_column"],
                selected["total_column"],
            ]
            ordered_columns = list(dict.fromkeys(
                [col for col in evidence_columns if col]
                + [col for col in sorted(cells) if col not in evidence_columns]
            ))
            quote = f"table_{table_index}/row_{row_index + 1} " + " | ".join(
                f"{column}={cells.get(column, '')}" for column in ordered_columns
            )
            pair = selected["pair"]
            if pair:
                status = "CONSISTENT"
            elif selected["rate_only"]:
                status = "UNIT_RATE_ONLY"
            elif selected["quantity_column"] and selected["price_column"] and selected["total_column"]:
                status = "INCONSISTENT_LAYOUT"
            else:
                status = "PARTIAL_VALUES"
            facts.append(TableFact(
                row=row_index + 1,
                sheet=f"table_{table_index}",
                product_name_raw=name,
                quantity_value=selected["quantity"],
                quantity_unit=unit,
                unit_price_value=selected["price"],
                total_price_value=selected["total"],
                quantity_raw=selected["quantity_raw"],
                unit_raw=unit or None,
                unit_price_raw=selected["unit_price_raw"],
                total_raw=selected["total_raw"],
                source_quote=quote,
                layout_status=status,
                header_path=header_path,
                confidence=0.8,
            ))
    return facts


def read_docx_tables(path: Path) -> list[TableFact]:
    """Extract estimate rows directly from a native DOCX OOXML table grid."""
    try:
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() is not None:
                raise ValueError("corrupt ZIP member")
            document = ET.fromstring(archive.read("word/document.xml"))
        if document.tag != f"{_W}document":
            raise ValueError("missing Word document root")
    except Exception as exc:
        raise DocConversionError("DOCX_INVALID", str(exc)) from exc
    return _table_facts(document)


def read_doc_tables(
    path: Path,
    *,
    runner=subprocess.run,
) -> list[TableFact]:
    """Convert DOC in a temp workspace and extract rows from OOXML table cells."""
    with tempfile.TemporaryDirectory(prefix="estimate-doc-structural-") as tmp:
        root = Path(tmp)
        output_dir = root / "converted"
        profile_dir = root / "profile"
        output_dir.mkdir()
        profile_dir.mkdir()
        converted = _convert_docx(path, output_dir, profile_dir, runner=runner)
        with zipfile.ZipFile(converted) as archive:
            document = ET.fromstring(archive.read("word/document.xml"))
        return _table_facts(document)
