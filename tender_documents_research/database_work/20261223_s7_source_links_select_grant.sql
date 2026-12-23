-- S7 tender_monitor ONLY. Operator-approved persistent SELECT on four link tables.
-- Run through an existing authorized grant-capable administrator, not the peer reader.
-- Pass the exact verified current_user of the existing peer reader: -v reader_role=...
-- No role creation, grant option, membership or other privileges.
\set ON_ERROR_STOP on
\if :{?reader_role}
\else
\echo 'reader_role must be supplied from the verified peer session'
\quit
\endif

BEGIN;
SELECT current_database() = 'tender_monitor'
       AND EXISTS (
           SELECT 1 FROM pg_roles
           WHERE rolname = :'reader_role'
             AND rolcanlogin AND NOT rolsuper
             AND rolname <> 'public'
             AND rolname !~ '^pg_'
       ) AS approved_target
\gset
\if :approved_target
GRANT SELECT ON TABLE
    public.links_documentation_44_fz,
    public.links_documentation_223_fz,
    public.links_documentation_44_fz_archive,
    public.links_documentation_223_fz_archive
TO :"reader_role";
COMMIT;
\else
ROLLBACK;
\echo 'BLOCKED: wrong database or invalid existing reader role'
\quit
\endif
