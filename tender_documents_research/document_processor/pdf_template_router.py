"""Choose PDF extraction by detected layout and preserve the existing OCR path."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional


def extract_pdf_facts(
    path: Path,
    *,
    procurement_id: int,
    document_name: str,
    source_document_id: Optional[int],
    text: Optional[str],
    line_meta: Optional[dict[int, Any]],
) -> tuple[list[Any], bool]:
    """Return template rows or generic text facts and whether structure handled it.

    The 116597 coordinate reader is authoritative only when it recognizes its
    labelled layout. Text from the caller may include the existing OCR result
    for scans; it is used for non-matching PDFs without pretending that the
    template scan found no estimate table.
    """
    from .pdf_structural_extraction import read_pdf_tables

    try:
        return read_pdf_tables(path), True
    except RuntimeError as exc:
        code = str(exc).split(":", 1)[0]
        if code not in {"UNSUPPORTED_TEMPLATE", "PDF_TEXT_LAYER_UNAVAILABLE"}:
            raise
        if text and text.strip():
            from .embedded_extraction import extract_facts

            return extract_facts(
                procurement_id=procurement_id,
                category_code="unknown",
                document_name=document_name,
                text=text,
                line_meta=line_meta,
                source_document_id=source_document_id,
            ), False
        if code == "PDF_TEXT_LAYER_UNAVAILABLE":
            raise RuntimeError("PDF_OCR_REQUIRED") from exc
        raise RuntimeError("UNSUPPORTED_TEMPLATE") from exc
