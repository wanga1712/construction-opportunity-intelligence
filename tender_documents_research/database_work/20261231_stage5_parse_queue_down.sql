BEGIN;
DO $$
DECLARE
  has_data BOOLEAN;
BEGIN
  IF to_regclass('public.stage5_parse_results') IS NOT NULL THEN
    EXECUTE 'SELECT EXISTS (SELECT 1 FROM public.stage5_parse_results)' INTO has_data;
    IF has_data THEN RAISE EXCEPTION 'Stage5 rollback refused: parse results exist' USING ERRCODE='55000'; END IF;
  END IF;
  IF to_regclass('public.stage5_parse_attempts') IS NOT NULL THEN
    EXECUTE 'SELECT EXISTS (SELECT 1 FROM public.stage5_parse_attempts)' INTO has_data;
    IF has_data THEN RAISE EXCEPTION 'Stage5 rollback refused: attempt history exists' USING ERRCODE='55000'; END IF;
  END IF;
  IF to_regclass('public.stage5_parse_jobs') IS NOT NULL THEN
    EXECUTE 'SELECT EXISTS (SELECT 1 FROM public.stage5_parse_jobs)' INTO has_data;
    IF has_data THEN RAISE EXCEPTION 'Stage5 rollback refused: jobs exist' USING ERRCODE='55000'; END IF;
  END IF;
END $$;
DROP TABLE IF EXISTS public.stage5_parse_results;
DROP TABLE IF EXISTS public.stage5_parse_attempts;
DROP TABLE IF EXISTS public.stage5_parse_jobs;
COMMIT;