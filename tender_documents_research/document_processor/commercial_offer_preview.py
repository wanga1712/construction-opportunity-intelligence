"""Read-only preview adapter for the existing document commercial extractor.

This is an operator acceptance command, not a worker or a second pipeline.
Parsed PDF pages use their original one-based coordinates. No DB is opened.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from document_processor.commercial_offer_extractor import extract_offer_preview

OFFER_HEADER = re.compile(
    r"технико[\s-]*коммерческ|коммерческое\s+предложение|исх\.|\bNo\s*\d",
    re.I,
)


def offer_page_windows(pages: dict[int, str]) -> list[dict[int, str]]:
    """Locate quote headers, then retain continuation pages up to next quote.

    Candidate discovery is deliberately recorded separately from completeness:
    sparse/scanned pages still require the existing OCR/parser path.
    """
    starts = []
    for number, text in pages.items():
        head = " ".join(text.split())[:500]
        if head.lower().startswith("согласно") or re.search(
            r"условия\s+оплаты\s+и\s+поставки", head, re.I,
        ):
            continue
        if OFFER_HEADER.search(head):
            # A short title page belongs to the next page's repeated heading.
            if starts and number == starts[-1] + 1 and len(pages[starts[-1]]) < 350:
                continue
            starts.append(number)
    windows = []
    for index, start in enumerate(starts):
        stop = starts[index + 1] if index + 1 < len(starts) else max(pages) + 1
        # Keep continuation pages without truncating a quote silently.
        window = {n: pages[n] for n in range(start, stop) if n in pages}
        # OCR-damaged headers can lose material names; retain such offers too.
        # Category selection belongs after extraction, not before reading КП.
        if window:
            windows.append(window)
    return windows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--procurement-id", type=int, required=True)
    parser.add_argument("--source-document-id", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--crm-root", type=Path, required=True)
    parser.add_argument("--discover-only", action="store_true")
    parser.add_argument("--priority", action="store_true",
                        help="Owner-authorized diagnostic: retain GPU lock, skip routing-depth defer")
    args = parser.parse_args()
    import pdfplumber

    with pdfplumber.open(args.pdf) as pdf:
        pages = {i: page.extract_text() or "" for i, page in enumerate(pdf.pages, 1)}
    windows = offer_page_windows(pages)
    manifest = {
        "procurement_id": args.procurement_id,
        "source_document_id": args.source_document_id,
        "document_name": args.pdf.name,
        "document_sha256": hashlib.sha256(args.pdf.read_bytes()).hexdigest(),
        "total_pages": len(pages),
        "sparse_pages_requiring_ocr_review": [n for n, t in pages.items() if len(t.strip()) < 100],
        "candidate_windows": [sorted(w) for w in windows],
        "coverage_status": "PARTIAL_CANDIDATE_DISCOVERY_REQUIRES_REVIEW",
        "crm_write": False,
        "priority": args.priority,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False), flush=True)
    if args.discover_only:
        return 0
    sys.path.insert(0, str(args.crm_root))
    from src.services.ai_client import generate_with_meta
    from document_processor.docs_gpu_arbiter_lock import acquire_document_gpu

    def generate(prompt: str) -> tuple[str, dict]:
        # Reuse the existing estimate-normalizer model/timeout; no context override.
        with acquire_document_gpu(defer_when_routing=not args.priority, max_wait_sec=120):
            return generate_with_meta(
                prompt, model=os.getenv("ESTIMATE_ROW_NORMALIZER_MODEL", "qwen2.5:7b"),
                timeout=180, num_predict=1800, format_json=True,
            )

    for window in windows:
        checkpoint = args.output / f"pages_{min(window)}_{max(window)}.json"
        result = extract_offer_preview(
            pages=window, procurement_id=args.procurement_id,
            source_document_id=args.source_document_id, document_name=args.pdf.name,
            document_sha256=manifest["document_sha256"], checkpoint=checkpoint,
            generate=generate,
        )
        print(json.dumps({
            "pages": sorted(window), "status": result["status"],
            "offers": len(result.get("offers", [])),
            "contacts": sum(len(o.get("contacts", [])) for o in result.get("offers", [])),
            "rejected": len(result.get("rejected_facts", [])),
            "usage": result.get("usage"),
        }, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
