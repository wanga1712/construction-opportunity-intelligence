"""
document_processor/backends/factory.py

Backend factory for document processing pipeline.

PROCESSING_BACKEND env var:
  unset / "LEGACY" → returns None  (100% legacy behavior unchanged)
  "S13_V2"         → returns S13ProcessingBackend
                     FAIL FAST if document_intelligence unreachable.
                     NO automatic fallback to LEGACY.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from .queue_repository import QueueRepository, S13V2QueueRepository, LegacyQueueRepository, PIPELINE_DOWNLOAD_ONLY
from .state_repository import ProcessingStateRepository, LegacyStateRepository, S13V2StateRepository
from .physical_state_repository import PhysicalDownloadStateRepository

STAGE4_ARTIFACT_GENERATION = "S13_V5_PHYSICAL_IDENTITY"


@dataclass
class ProcessingBackend:
    """Holds queue, result, and state backends."""
    queue: QueueRepository
    results: object
    state: ProcessingStateRepository


def create_processing_backend(backend_name: str, db=None) -> ProcessingBackend:
    """
    Return ProcessingBackend for S13_V2 or S13_V4, or LEGACY fallback.
    Raises RuntimeError if selected S13 backend and DB unreachable.
    """
    if backend_name in ("S13_V2", "S13_V4"):
        dsn = _load_s13_dsn()
        gen = "S13_V4_EXHAUSTIVE_CONTEXT" if backend_name == "S13_V4" else "S13_V2"
        # Keep historical artifact generations untouched. Strict stage 4 writes V5 only.
        download_only = os.getenv("DOCUMENT_PROCESSING_MODE", "").strip().upper() == "DOWNLOAD_ONLY"
        queue_gen = PIPELINE_DOWNLOAD_ONLY if download_only else gen
        artifact_gen = STAGE4_ARTIFACT_GENERATION if download_only else gen
        queue_repo = S13V2QueueRepository(dsn, pipeline_generation=queue_gen)
        
        from .s13_results import S13V2ResultStore
        result_store = S13V2ResultStore(dsn, pipeline_generation=artifact_gen)
        state_cls = PhysicalDownloadStateRepository if download_only else S13V2StateRepository
        state_repo = state_cls(dsn, pipeline_generation=artifact_gen)
        
        _verify_s13_connection(queue_repo)
        if download_only:
            _verify_stage4_identity_schema(queue_repo)
        return ProcessingBackend(queue=queue_repo, results=result_store, state=state_repo)

    # Legacy fallback
    state_repo = LegacyStateRepository(db, db_alias='tender_monitor')
    queue_repo = LegacyQueueRepository(db, db_alias='tender_monitor')
    return ProcessingBackend(queue=queue_repo, results=None, state=state_repo)

def _load_s13_dsn() -> dict:
    return {
        "host":     os.getenv("S13_DOCUMENT_DB_HOST", "localhost"),
        "port":     int(os.getenv("S13_DOCUMENT_DB_PORT", "5432")),
        "dbname":   os.getenv("S13_DOCUMENT_DB_NAME", "document_intelligence"),
        "user":     os.getenv("S13_DOCUMENT_DB_USER", "doc_worker"),
        "password": os.getenv("S13_DOCUMENT_DB_PASSWORD", ""),
    }


def _verify_s13_connection(queue_repo: S13V2QueueRepository) -> None:
    """FAIL FAST: raise RuntimeError if S13 DB is unreachable."""
    try:
        queue_repo._get_conn() # Verify connection implicitly
    except Exception as exc:
        raise RuntimeError(
            f"[FATAL] PROCESSING_BACKEND=S13_V2 but document_intelligence "
            f"is unreachable: {exc}\n"
            f"NOT falling back to LEGACY. Fix DB or unset PROCESSING_BACKEND."
        ) from exc


def _verify_stage4_identity_schema(queue_repo: S13V2QueueRepository) -> None:
    """Do not claim or download V5 work before the scoped migration is present."""
    conn = queue_repo._get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    (SELECT count(*) FROM pg_index i
                     JOIN pg_class idx ON idx.oid=i.indexrelid
                     WHERE i.indrelid='public.document_files'::regclass
                       AND idx.relname IN ('uq_df_legacy_canonical_source_gen',
                                           'uq_df_legacy_url_gen',
                                           'uq_document_files_physical_key_gen')
                       AND i.indisunique AND i.indisvalid AND i.indisready
                       AND i.indpred IS NOT NULL),
                    EXISTS (SELECT 1 FROM pg_constraint
                            WHERE conrelid='public.document_files'::regclass
                              AND conname='ck_df_v5_physical_key_required'
                              AND convalidated),
                    EXISTS (SELECT 1 FROM pg_constraint
                            WHERE conrelid='public.document_files'::regclass
                              AND conname IN ('uq_canonical_source_file_gen','uq_file_url_gen'))
            """)
            row = cur.fetchone()
        if row != (3, True, False):
            raise RuntimeError("Stage 4 V5 identity schema is not ready; do not claim work")
    finally:
        conn.rollback()
