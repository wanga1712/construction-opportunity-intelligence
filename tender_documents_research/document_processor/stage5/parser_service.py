"""Stage5 parsing without MatchEngine, matcher, or CRM projection."""
from __future__ import annotations

import hashlib
import os
import re
import threading
from pathlib import Path
from typing import Any

from document_processor.parser_factory import ParserFactory
from document_processor.pdf_processor import parse_pdf_incremental
from document_processor.stage5.format_parsers import CsvParser, OdsParser, TsvParser, XlsParser
from document_processor.stage5.prefilter import classify_content, classify_name, probe_file
from utils.logger_config import get_logger

PARSER_VERSION = "stage5-v3"


class Stage5Parser:
    def __init__(self):
        self.factory = ParserFactory()
        self.optional = {
            ".xls": XlsParser, ".ods": OdsParser, ".tsv": TsvParser, ".csv": CsvParser
        }
        self.logger = get_logger()

    def parse_file(self, procurement_id: int, item: dict[str, Any]) -> dict[str, Any]:
        path = Path(str(item.get("local_path") or ""))
        digest = hashlib.sha256()
        try:
            if not path.is_file():
                return self._result(procurement_id, item, "", "MISSING_FILE",
                                    {"reason": "LOCAL_FILE_NOT_FOUND"})
            stat = path.stat()
            expected = item.get("file_size_bytes")
            if expected is not None and int(expected) != stat.st_size:
                return self._result(procurement_id, item, "", "DAMAGED_FILE",
                                    {"reason": "SIZE_MISMATCH", "expected": int(expected),
                                     "actual": stat.st_size})
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            sha = digest.hexdigest()
            name_class = classify_name(
                str(item.get("file_name") or path.name), item.get("archive_member_path")
            )
            suffix = path.suffix.lower() or Path(
                str(item.get("file_name") or "")
            ).suffix.lower()
            # A positive filename signal already sends the document to the full
            # parser. Probing the entire file first would read large workbooks
            # and PDFs twice without changing that decision. Probe uncertain or
            # name-excluded files before deciding whether a full parse is needed.
            probe = (
                {"complete": False, "reason": "TARGET_NAME_SENT_TO_FULL_PARSER"}
                if name_class == "TARGET_BY_NAME"
                else probe_file(path, suffix)
            )
            if name_class == "NON_TARGET_BY_NAME" and probe.get("complete") and not probe.get("has_target_markers"):
                return self._result(
                    procurement_id, item, sha, "NON_TARGET",
                    {"prefilter": name_class,
                     "quick_probe": probe,
                     "decision": "CONFIRMED_NON_TARGET_NAME_AND_WHOLE_FILE_CONTENT"},
                    parser_name="Stage5Prefilter",
                )
            if suffix in {".zip", ".rar", ".7z"} or suffix.startswith(".part") or re.fullmatch(
                r"\.(?:z\d{2,}|r\d{2,}|\d{3})", suffix
            ):
                return self._result(
                    procurement_id, item, sha, "CONTAINER_ONLY",
                    {"reason": "ARCHIVE_CONTAINER_PROCESSED_BY_STAGE4"},
                    parser_name="ArchiveContainer",
                )
            text, structured, parser_name = "", {}, None
            if suffix == ".pdf" and name_class == "TARGET_BY_NAME":
                text, parsed, finished = parse_pdf_incremental(
                    path, None, "", None, self.logger, lambda: False
                )
                if not finished:
                    return self._result(procurement_id, item, sha, "PARSE_ERROR",
                                        {"reason": "PDF_INCOMPLETE"})
                structured = parsed or {}
                parser_name = "PdfParserIncremental"
            else:
                parser = self.optional[suffix]() if suffix in self.optional else self.factory.get_parser(path)
                if parser is None:
                    return self._result(procurement_id, item, sha, "UNSUPPORTED_FORMAT",
                                        {"suffix": suffix})
                parser_name = type(parser).__name__
                if hasattr(parser, "parse_with_meta"):
                    text, structured = parser.parse_with_meta(path)
                else:
                    text = parser.parse(path)
            content_class, details = classify_content(text, structured)
            if content_class == "TARGET_BY_CONTENT" or (suffix == ".gsfx" and bool(structured)):
                outcome = "TARGET_READY"
            elif suffix == ".pdf" and (name_class == "TARGET_BY_NAME" or content_class == "UNDETERMINED"):
                outcome = "NEEDS_OCR"
            else:
                # A promising filename is not evidence that parsing produced target data.
                outcome = "REVIEW_REQUIRED"
            metadata = {"prefilter": name_class, "quick_probe": probe, **details}
            if suffix == ".gsfx" and not (text.strip() or structured):
                metadata["reason"] = "GSFX_NATIVE_PARSER_NO_DATA"
            return self._result(procurement_id, item, sha, outcome, metadata,
                                text, structured, parser_name)
        except Exception as exc:
            return self._result(
                procurement_id, item, digest.hexdigest(), "PARSE_ERROR",
                {"error_type": type(exc).__name__, "error": str(exc)[:1000]},
            )

    @staticmethod
    def _result(procurement_id: int, item: dict[str, Any], sha: str, outcome: str,
                metadata: dict[str, Any], text: str = "",
                structured: dict | None = None, parser_name: str | None = None) -> dict[str, Any]:
        provenance = {
            key: item[key] for key in (
                "source_table", "source_id", "canonical_source_document_id",
                "archive_parent_document_file_id", "archive_member_path"
            ) if item.get(key) is not None
        }
        return {
            "procurement_id": int(procurement_id),
            "file_name": str(item.get("file_name") or Path(str(item.get("local_path") or "")).name),
            "document_file_id": item.get("document_file_id"),
            "physical_download_key": item.get("physical_download_key"),
            "content_sha256": sha or hashlib.sha256(b"").hexdigest(),
            "parser_name": parser_name,
            "parser_version": PARSER_VERSION,
            "outcome": outcome,
            "text_content": text,
            "structured_data": structured or {},
            "source_path": item.get("local_path"),
            "archive_member_path": item.get("archive_member_path"),
            "metadata": {"provenance": provenance, "file_name": str(item.get("file_name") or Path(str(item.get("local_path") or "")).name), **metadata},
        }


def process_claimed_job(repository, parser: Stage5Parser, job: dict) -> bool:
    stopped, lost = threading.Event(), threading.Event()
    period = max(10, int(repository.lease_seconds / 3))

    def renew() -> None:
        while not stopped.wait(period):
            try:
                if not repository.heartbeat(job["id"], job["lease_token"]):
                    lost.set()
                    return
            except Exception:
                parser.logger.exception("Stage5 lease heartbeat failed",
                                        extra={"job_id": job["id"]})

    thread = threading.Thread(target=renew, name=f"stage5-heartbeat-{job['id']}", daemon=True)
    thread.start()
    results = []
    try:
        items = job.get("file_manifest") or []
        total = len(items)
        for index, item in enumerate(items, 1):
            if lost.is_set():
                return False
            progress = {
                "status": "PROCESSING",
                "current_document_file_id": item.get("document_file_id"),
                "current_document_name": str(item.get("file_name") or "(без имени)")[:240],
                "completed": index - 1,
                "total": total,
            }
            if not repository.heartbeat_progress(job["id"], job["lease_token"], progress):
                return False
            result = parser.parse_file(job["procurement_id"], item)
            if not repository.save_document_progress(job["id"], job["lease_token"], result):
                return False
            results.append(result)
            progress.update({
                "current_document_file_id": None,
                "current_document_name": None,
                "completed": index,
                "last_outcome": result.get("outcome"),
            })
            if not repository.heartbeat_progress(job["id"], job["lease_token"], progress):
                return False
        if lost.is_set():
            return False
        errors = [r for r in results if r["outcome"] in {"MISSING_FILE", "DAMAGED_FILE", "PARSE_ERROR"}]
        if errors:
            first = errors[0]
            cause = first.get("metadata") or {}
            detail = {
                "document_file_id": first.get("document_file_id"),
                "source_path": first.get("source_path"),
                "outcome": first.get("outcome"),
                "cause": cause.get("reason") or cause.get("error") or cause,
            }
            return repository.fail(
                job["id"], job["lease_token"], first["outcome"],
                str(detail), results=results,
            )
        completed = repository.complete(job["id"], job["lease_token"], results)
        if completed and os.getenv("STAGE5_AUTO_CLEANUP", "0").strip().lower() in {"1", "true", "yes"}:
            root = os.getenv("DOCUMENT_STORAGE_ROOT")
            for result in results:
                try:
                    cleanup = repository.cleanup_persisted_file(result, root)
                    if cleanup != "DELETED":
                        parser.logger.info(
                            "Stage5 document retained after parse",
                            extra={"job_id": job["id"],
                                   "document_file_id": result.get("document_file_id"),
                                   "cleanup_state": cleanup},
                        )
                except Exception:
                    parser.logger.exception(
                        "Stage5 document cleanup failed",
                        extra={"job_id": job["id"],
                               "document_file_id": result.get("document_file_id")},
                    )
        return completed
    finally:
        stopped.set()
        thread.join(timeout=2)
