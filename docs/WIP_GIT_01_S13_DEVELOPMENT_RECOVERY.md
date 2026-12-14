# WIP-GIT-01: S13 development recovery

## Cause and original location

The agent created Windows worktree C:/Users/Lenovo/Projects/wip83_postgresql from the
requested baseline to isolate changes from unrelated dirty local work. Choosing that
development location was an agent workflow error. Source edits and commit creation
happened on Windows; real PostgreSQL acceptance ran on S13 in an isolated database.
The agent omitted push and incorrectly described a local commit as completed work.
Consequently neither branch nor commit was published in canonical GitHub.

Original commit: 4c5431c725cf09db38c672c9aa506d8c7aac25a4.
Its initial physical object store was the Windows canonical_repo common Git directory,
with branch wip-8.3-postgresql checked out in the linked Windows worktree.
A complete Git bundle was imported into the existing S13 repository without cherry-pick,
code rewriting or SHA changes. Bundle retained at .git/wip83_recovery.bundle.
Windows copies were retained and are recovery archives only.

## Environments

- Development: S13 /opt/construction-opportunity-intelligence.
- Production runtime: /opt/CRM_Streamlit; unchanged.
- Isolated testing: /opt/CRM_Streamlit_wip34_s2/primary_qualification_staging/.
- Acceptance database: crm_wip83_acceptance_20261214_final; acceptance not repeated.
- Canonical GitHub: https://github.com/wanga1712/construction-opportunity-intelligence.git.

No new independent checkout was created. Original S13 branch S13-GRAPHICAL-KIOSK-1
was preserved. Recovery work branch: wip-git-01-s13-development.
Switching exposed a root-owned tests directory that prevented tracked-file creation.
Its original contents were preserved at tests.wip-git-01-preserved; Git restored
tracked tests into a writable directory. Existing unrelated untracked files were retained.

## Acceptance preservation

The original commit carries the complete Markdown report, JSON distribution and replay
script. Checkout JSON exactly matches the original S13 report.json SHA-256:
39964dc696617c3e9b46cd4d48181750fd90a606168a9c4e74978ca41c25d2a6.
Original schema.sql, restore logs, code.zip, code and report.json remain on S13 at
staging diagnostics/wip8_3/. Saved cohort remains at diagnostics/wip8_2/saved484.json.
Private input records and SQL schema are retained on S13 rather than published.
No database acceptance rerun, production changes or merge into main occurred.

## Publication and rules

The original WIP-8.3 branch is published unchanged. WIP-GIT-01 documentation is a
separate descendant commit. Full remote SHA is checked after each push.
Initial push was rejected because the configured SSH deploy key is read-only.
Publication uses the existing owner GitHub CLI authorization passed temporarily over
SSH: no token is written on S13 or printed. This does not provision permanent S13
write credentials. If that authorization is unavailable later, publication is blocked.
Mandatory Linux development and verified-push completion rules are recorded in root
AGENTS.md, the active development plan and operating rules.

Verified original publication: S13 and GitHub branch wip-8.3-postgresql both resolve to
4c5431c725cf09db38c672c9aa506d8c7aac25a4. The published branch contains the complete
acceptance report and JSON. Recovery descendant HEAD is verified after its commit/push
and returned in the final structured report (avoids a self-referential commit SHA).

Commit creation also exposed root-owned object fanout directories in the existing
repository. Original objects were preserved as .git/objects.wip-git-01-preserved;
a writable .git/objects references them through standard Git alternates. Original
commit resolution was confirmed. No objects were deleted or ownership changed.
