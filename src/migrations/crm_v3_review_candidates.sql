-- WIP-34.S1-F defect-3: persistent compact REVIEW-candidate store for the
-- commercial pre-persistence gate. No full crm_procurements card is inserted
-- for a REVIEW decision; each candidate carries only the S7 identity plus the
-- gate reason / recheck eligibility / evidence-check metadata that a later
-- projection run needs to re-evaluate it independently of the S7 watermark.
BEGIN;

CREATE TABLE IF NOT EXISTS crm_v3_review_candidates (
    id BIGSERIAL PRIMARY KEY,
    source_table TEXT NOT NULL,
    source_id BIGINT NOT NULL,
    contract_number TEXT,
    source_updated_at TIMESTAMPTZ,
    gate_status TEXT NOT NULL DEFAULT 'REVIEW',
    gate_reason TEXT NOT NULL,
    recheck_eligible BOOLEAN NOT NULL DEFAULT TRUE,
    evidence_meta JSONB NOT NULL DEFAULT '{}'::jsonb,
    admission_state TEXT,
    admission_reason TEXT,
    scope_type TEXT,
    lifecycle_mode TEXT,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    next_check_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    claimed_by TEXT,
    claimed_at TIMESTAMPTZ,
    claimed_until TIMESTAMPTZ,
    last_check_at TIMESTAMPTZ,
    last_check_result TEXT,
    gate_version TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT crm_v3_review_candidates_status_ck
      CHECK (gate_status IN ('REVIEW','WAITING','REJECTED','PROMOTED')),
    CONSTRAINT crm_v3_review_candidates_attempts_ck
      CHECK (attempt_count >= 0),
    -- Compact identity key: one candidate per S7 row. With a source_updated_at
    -- unchanged, the S7 watermark could skip this row, so the store drives the
    -- re-check instead. Uniqueness also prevents duplicate CRM inserts.
    UNIQUE (source_table, source_id)
);

CREATE INDEX IF NOT EXISTS ix_crm_v3_review_candidates_claim
ON crm_v3_review_candidates (gate_status, next_check_at, claimed_until, attempt_count, id)
WHERE gate_status IN ('REVIEW','WAITING');

GRANT SELECT, INSERT, UPDATE, DELETE ON crm_v3_review_candidates TO crm_app;
GRANT USAGE, SELECT ON SEQUENCE crm_v3_review_candidates_id_seq TO crm_app;

COMMIT;
