BEGIN;
CREATE TABLE IF NOT EXISTS public.stage5_parse_jobs(
 id BIGSERIAL PRIMARY KEY,procurement_id BIGINT NOT NULL,input_fingerprint TEXT NOT NULL CHECK(length(input_fingerprint)=64),
 file_manifest JSONB NOT NULL CHECK(jsonb_typeof(file_manifest)='array'),medal TEXT CHECK(medal IS NULL OR medal IN('GOLD','SILVER','BRONZE','WOOD')),
 status TEXT NOT NULL DEFAULT 'QUEUED' CHECK(status IN('QUEUED','PROCESSING','COMPLETED','FAILED')),
 attempt_count INTEGER NOT NULL DEFAULT 0 CHECK(attempt_count>=0),max_attempts INTEGER NOT NULL DEFAULT 4 CHECK(max_attempts>0),
 available_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),worker_id TEXT,lease_token UUID,lease_until TIMESTAMPTZ,heartbeat_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),started_at TIMESTAMPTZ,
 completed_at TIMESTAMPTZ,last_error TEXT,CONSTRAINT uq_stage5_parse_job_input UNIQUE(procurement_id,input_fingerprint),
 CONSTRAINT ck_stage5_parse_lease CHECK((status='PROCESSING' AND worker_id IS NOT NULL AND lease_token IS NOT NULL AND lease_until IS NOT NULL) OR status<>'PROCESSING'));
CREATE TABLE IF NOT EXISTS public.stage5_parse_attempts(
 id BIGSERIAL PRIMARY KEY,job_id BIGINT NOT NULL REFERENCES public.stage5_parse_jobs(id) ON DELETE CASCADE,
 attempt_number INTEGER NOT NULL CHECK(attempt_number>0),worker_id TEXT NOT NULL,lease_token UUID NOT NULL,
 status TEXT NOT NULL CHECK(status IN('RUNNING','SUCCEEDED','FAILED','LEASE_EXPIRED')),
 started_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),heartbeat_at TIMESTAMPTZ,finished_at TIMESTAMPTZ,error_code TEXT,error_message TEXT,
 CONSTRAINT uq_stage5_parse_attempt UNIQUE(job_id,attempt_number),CONSTRAINT uq_stage5_parse_attempt_token UNIQUE(lease_token));
CREATE TABLE IF NOT EXISTS public.stage5_parse_results(
 id BIGSERIAL PRIMARY KEY,procurement_id BIGINT NOT NULL,document_file_id BIGINT,physical_download_key TEXT,
 content_sha256 TEXT NOT NULL CHECK(length(content_sha256)=64),parser_name TEXT,parser_version TEXT NOT NULL,
 outcome TEXT NOT NULL CHECK(outcome IN('TARGET_READY','NON_TARGET','CONTAINER_ONLY','NEEDS_OCR','REVIEW_REQUIRED','UNSUPPORTED_FORMAT','MISSING_FILE','DAMAGED_FILE','PARSE_ERROR')),
 text_content TEXT NOT NULL DEFAULT '',structured_data JSONB NOT NULL DEFAULT '{}'::jsonb,source_path TEXT,archive_member_path TEXT,
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb,created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
 CONSTRAINT uq_stage5_parse_result_content UNIQUE(document_file_id,content_sha256,parser_version));
CREATE INDEX IF NOT EXISTS ix_stage5_parse_claim ON public.stage5_parse_jobs(available_at,created_at,id) WHERE status='QUEUED';
CREATE INDEX IF NOT EXISTS ix_stage5_parse_lease ON public.stage5_parse_jobs(lease_until) WHERE status='PROCESSING';
CREATE INDEX IF NOT EXISTS ix_stage5_parse_result_procurement ON public.stage5_parse_results(procurement_id,created_at);
COMMIT;
