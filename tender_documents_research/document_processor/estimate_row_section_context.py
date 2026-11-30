"""Attach deterministic section context to category-neutral estimate rows."""
from __future__ import annotations

import re
from typing import Iterable

from .section_detector import (
    SECTION_RESIDUE,
    SectionTracker,
    is_aggregate_row,
    is_summarizable,
)
from .universal_estimate_rows import EstimateRow


def _cells(quote: str) -> list[str]:
    cells = []
    for part in str(quote or "").split("|"):
        text = part.strip()
        if not text:
            continue
        if re.match(r"^[A-Z]{1,3}=", text):
            text = text.split("=", 1)[1].strip()
        cells.append(text)
    return cells


def attach_estimate_row_sections(rows: Iterable[EstimateRow]) -> None:
    """Fill section fields without inventing section totals."""
    items = list(rows)
    tracker = SectionTracker()
    row_codes = []
    for row in items:
        code = tracker.observe(
            row.sheet_or_page,
            _cells(row.source_quote),
            row.source_quote or row.name_raw,
        )
        if not row.section_code:
            row.section_code = code or SECTION_RESIDUE
        tracker.add_child(
            code,
            row.total_value,
            summarizable=is_summarizable(
                entity_type="PRODUCT" if row.row_kind == "GOODS" else "WORK",
                layout_status=row.layout_status,
                quantity_value=row.quantity_value,
                unit_normalized=row.unit_normalized,
                name=row.name_raw,
            ),
            aggregate=is_aggregate_row(
                name=row.name_raw,
                unit_normalized=row.unit_normalized,
                quantity_value=row.quantity_value,
            ),
        )
        row_codes.append((row, code))
    tracker.finalize()
    for row, code in row_codes:
        info = tracker.section(code)
        if info is None:
            continue
        if not row.section_name:
            row.section_name = info.name
        if row.section_total_value is None:
            row.section_total_value = info.total_value
        if not row.section_total_raw:
            row.section_total_raw = info.total_raw
        if not row.section_total_source:
            row.section_total_source = info.total_source
