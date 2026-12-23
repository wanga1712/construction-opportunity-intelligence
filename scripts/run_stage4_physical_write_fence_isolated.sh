#!/usr/bin/env bash
# Dedicated disposable local PostgreSQL instance; never use runtime credentials.
set -euo pipefail
if [[ $(id -u) == 0 ]]; then
  echo "Run as the existing unprivileged S13 development user, not root." >&2
  exit 2
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${1:-python3}"
PG_BIN="${PG_BIN:-$(pg_config --bindir)}"
for f in initdb pg_ctl; do
  test -x "$PG_BIN/$f" || { echo "missing $PG_BIN/$f" >&2; exit 2; }
done
"$PYTHON" -c 'import psycopg2'
umask 077
TMP="$(mktemp -d /var/tmp/stage4-write-fence.XXXXXX)"
cleanup() {
  "$PG_BIN/pg_ctl" -D "$TMP/db" -m immediate stop >/dev/null 2>&1 || true
  rm -rf -- "$TMP"
}
trap cleanup EXIT
mkdir "$TMP/socket"
"$PG_BIN/initdb" -D "$TMP/db" -A trust -U stage4_test --no-locale -E UTF8 --no-sync >"$TMP/init.log" 2>&1 || { cat "$TMP/init.log"; exit 2; }
"$PG_BIN/pg_ctl" -D "$TMP/db" -l "$TMP/server.log" -o "-k $TMP/socket -p 55491 -c listen_addresses=''" -w start || { cat "$TMP/server.log"; exit 2; }
export STAGE4_ISOLATED_TEST_DSN="host=$TMP/socket port=55491 dbname=postgres user=stage4_test connect_timeout=5"
export PYTHONPATH="$ROOT/tender_documents_research:$ROOT${PYTHONPATH:+:$PYTHONPATH}"
cd "$ROOT"
"$PYTHON" -m unittest tests.test_stage4_physical_write_fence tests.test_document_files_identity_migration -v
