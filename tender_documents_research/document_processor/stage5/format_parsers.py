"""Stage5-only adapters for spreadsheet and delimited text formats."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def _column_letter(index: int) -> str:
    out = ""
    while index:
        index, rem = divmod(index - 1, 26)
        out = chr(65 + rem) + out
    return out


def _row_meta(sheet: str | None, row_index: int, values: list[str],
              types: list[str | None] | None = None,
              formulas: list[str | None] | None = None) -> dict[str, Any]:
    cells = []
    for index, value in enumerate(values, 1):
        cell = {
            "text": value,
            "column_index": index,
            "column_letter": _column_letter(index),
            "cell_address": f"{_column_letter(index)}{row_index}",
        }
        if types and index - 1 < len(types) and types[index - 1]:
            cell["value_type"] = types[index - 1]
        if formulas and index - 1 < len(formulas) and formulas[index - 1]:
            cell["formula"] = formulas[index - 1]
        cells.append(cell)
    row = {"row_index": row_index, "cells": cells}
    if sheet is not None:
        row["sheet_name"] = sheet
    return row


class XlsParser:
    def parse_with_meta(self, path: Path) -> tuple[str, dict[int, dict[str, Any]]]:
        try:
            import xlrd
        except ImportError as exc:
            raise RuntimeError("OPTIONAL_DEPENDENCY_MISSING:xlrd") from exc
        book = xlrd.open_workbook(str(path), on_demand=True)
        parts, meta, sequence = [], {}, 0
        try:
            for sheet in book.sheets():
                for row_index in range(sheet.nrows):
                    values = [str(sheet.cell_value(row_index, col)).strip()
                              for col in range(sheet.ncols)]
                    if not any(values):
                        continue
                    sequence += 1
                    parts.append(" | ".join(values))
                    meta[sequence] = _row_meta(
                        sheet.name, row_index + 1, values,
                        [str(sheet.cell_type(row_index, col)) for col in range(sheet.ncols)],
                    )
        finally:
            book.release_resources()
        return "\n".join(parts), meta


class OdsParser:
    def parse_with_meta(self, path: Path) -> tuple[str, dict[int, dict[str, Any]]]:
        try:
            from odf.opendocument import load
            from odf.table import Table, TableRow
            from odf.teletype import extractText
        except ImportError as exc:
            raise RuntimeError("OPTIONAL_DEPENDENCY_MISSING:odfpy") from exc
        document = load(str(path))
        parts, meta, sequence = [], {}, 0
        for sheet in document.spreadsheet.getElementsByType(Table):
            for row_index, row in enumerate(sheet.getElementsByType(TableRow), 1):
                values, types, formulas = [], [], []
                for cell in row.childNodes:
                    if getattr(cell, "qname", None) not in {
                        ("urn:oasis:names:tc:opendocument:xmlns:table:1.0", "table-cell"),
                        ("urn:oasis:names:tc:opendocument:xmlns:table:1.0", "covered-table-cell"),
                    }:
                        continue
                    value = extractText(cell).strip()
                    cell_type = cell.getAttribute("valuetype")
                    formula = cell.getAttribute("formula")
                    repeat = max(1, min(10000, int(cell.getAttribute("numbercolumnsrepeated") or 1)))
                    values.extend([value] * repeat)
                    types.extend([cell_type] * repeat)
                    formulas.extend([formula] * repeat)
                if not any(values):
                    continue
                sequence += 1
                parts.append(" | ".join(values))
                meta[sequence] = _row_meta(
                    sheet.getAttribute("name"), row_index, values, types, formulas
                )
        return "\n".join(parts), meta


class DelimitedParser:
    def __init__(self, delimiter: str):
        self.delimiter = delimiter

    def parse_with_meta(self, path: Path) -> tuple[str, dict[int, dict[str, Any]]]:
        raw = path.read_bytes()
        text = None
        for encoding in ("utf-8-sig", "cp1251", "utf-16"):
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise ValueError("UNSUPPORTED_TEXT_ENCODING")
        parts, meta = [], {}
        for source_row, values in enumerate(
            csv.reader(text.splitlines(), delimiter=self.delimiter), 1
        ):
            values = [str(value).strip() for value in values]
            if not any(values):
                continue
            parts.append(" | ".join(values))
            meta[len(parts)] = _row_meta(None, source_row, values)
        return "\n".join(parts), meta


class TsvParser(DelimitedParser):
    def __init__(self):
        super().__init__("\t")


class CsvParser(DelimitedParser):
    def __init__(self):
        super().__init__(",")
