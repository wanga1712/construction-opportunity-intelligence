"""Targeted native resume and historical metadata repair in the isolated cohort."""
import hashlib
import json
import subprocess
from context import ART, GEN, ROOT, event, initialize


def main():
    for name in ('WIP', 'WIP.md', 'docs/WIP', 'docs/WIP.md'):
        p = ROOT / name
        if p.exists() and 'STOP' in [x.strip() for x in p.read_text().splitlines()]:
            raise SystemExit('STOP')
    assert subprocess.run(['systemctl', 'is-active', '--quiet', 'wip84-worker.service']).returncode != 0
    assert subprocess.run(['systemctl', 'is-active', '--quiet', 'wip84-canary.service']).returncode != 0
    iso, _, cohort = initialize()
    from database_work.database_connection import DatabaseManager
    from document_processor.backends.queue_repository import S13V2QueueRepository
    cfg = dict(iso)
    cfg['name'] = cfg.pop('dbname')
    db = DatabaseManager({'document_intelligence': cfg})
    def query(sql, params=None):
        return db.execute_query('document_intelligence', sql, params, fetch=True)
    before = query('SELECT to_jsonb(q) FROM document_processing_queue q ORDER BY id')
    assert len(before) == 484
    ids = [int(x['canonical']['id']) for x in cohort
           if not x['canonical'].get('award_status') and not x['canonical'].get('source_status')]
    changed = query("UPDATE document_processing_queue SET source_lifecycle='UNKNOWN' WHERE procurement_id=ANY(%s) AND pipeline_generation=%s AND source_lifecycle IS DISTINCT FROM 'UNKNOWN' RETURNING id", (ids, GEN))
    after = query('SELECT to_jsonb(q) FROM document_processing_queue q ORDER BY id')
    def strip(rows):
        return [{k:v for k,v in row[0].items() if k != 'source_lifecycle'} for row in rows]
    assert strip(before) == strip(after), 'Metadata repair changed queue execution state'
    rows_before = query('SELECT count(*) FROM structured_estimate_rows')[0][0]
    assert rows_before >= 275
    pending = query("SELECT id,claim_token,lease_expires_at<clock_timestamp() FROM document_processing_queue WHERE status='PROCESSING' AND pipeline_generation=%s", (GEN,))
    repository = S13V2QueueRepository(iso, pipeline_generation=GEN)
    resumed = []
    for task_id, token, expired in pending:
        assert task_id == 312 and token and expired, 'Unexpected unfinished task'
        repository._claim_tokens[int(task_id)] = token
        repository.mark_pending(task_id, 'WIP84_SHARED_THROTTLE_FIXED_NATIVE_RESUME')
        resumed.append(task_id)
    assert query('SELECT count(*) FROM structured_estimate_rows')[0][0] == rows_before
    report = dict(metadata_rows_updated=len(changed or []), non_lifecycle_fields_unchanged=True,
                  resumed_queue_ids=resumed, structured_rows_preserved=rows_before,
                  lifecycle_policy='UNKNOWN_WITHOUT_AWARD_OR_SOURCE_STATUS',
                  production_classifier_changed=False)
    (ROOT / 'docs/diagnostics/wip8_4/resume.json').write_text(json.dumps(report, indent=2)+'\n')
    event('targeted_resume', **report)
    print(json.dumps(report))

if __name__ == '__main__':
    main()
