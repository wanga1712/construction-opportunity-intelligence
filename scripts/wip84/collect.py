"""Read-only evidence snapshot after the experiment has stopped."""
import collections
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from context import ART, DB, ROOT


def query(db, sql):
    wrapped = "SELECT COALESCE(json_agg(t), '[]'::json) FROM (" + sql + ") t"
    result = subprocess.check_output(['sudo', '-n', '-u', 'postgres', 'psql',
        '-d', db, '-At', '-v', 'ON_ERROR_STOP=1', '-c', wrapped], text=True)
    return json.loads(result)


def main():
    events = [json.loads(l) for l in (ART / 'events.jsonl').read_text().splitlines()]
    cohort = json.loads((ART / 'cohort.saved.json').read_text())
    queues = query(DB, "SELECT id,procurement_id,status,work_tier,source_lifecycle,"
        "candidate_initial_medal,current_effective_medal,priority_score,attempt_count,"
        "started_at,completed_at,last_error,"
        "category_context->>'procurement_mode' AS procurement_character,"
        "category_context->'route_evidence' AS saved_qualification_evidence "
        "FROM document_processing_queue ORDER BY id")
    assert len(queues) == 484
    assert {q['procurement_id'] for q in queues} == {int(x['canonical']['id']) for x in cohort}
    expected = {int(x['canonical']['id']): x for x in cohort}
    assert all(q['candidate_initial_medal'] == q['current_effective_medal'] ==
               expected[q['procurement_id']]['result']['qualification']['preliminary_medal'] for q in queues)
    assert all(q['saved_qualification_evidence'][0]['saved_result'] ==
               expected[q['procurement_id']]['result'] for q in queues)
    claims = [e for e in events if e['stage'] == 'claimed']
    for c in claims:
        q = next(q for q in queues if q['id'] == c['queue_id'])
        c.update(procurement_character=q['procurement_character'], db_work_tier=q['work_tier'])
    hashes = {e['url_sha256'] for e in events if e['stage'] == 'http'}
    first = next(e['at'] for e in events if e['stage'] == 'run_started')
    reqs = query('document_intelligence', f"SELECT id,requested_at,finished_at,http_status,"
        f"bytes_received,duration_ms,concurrency_at_start,error_class,url "
        f"FROM eis_request_events WHERE requested_at >= to_timestamp({first}) ORDER BY id")
    reqs = [x for x in reqs if hashlib.sha256(x['url'].encode()).hexdigest() in hashes]
    for x in reqs:
        x['url_sha256'] = hashlib.sha256(x.pop('url').encode()).hexdigest()
    file_events = query('document_intelligence', f"SELECT id,requested_at,result,"
        f"bytes_received,duration_ms,error_class,http_status,source_url "
        f"FROM eis_file_events WHERE requested_at >= to_timestamp({first}) ORDER BY id")
    file_events = [x for x in file_events if hashlib.sha256((x['source_url'] or '').encode()).hexdigest() in hashes]
    for x in file_events:
        x['url_sha256'] = hashlib.sha256((x.pop('source_url') or '').encode()).hexdigest()
    run_windows = []
    for i, e in enumerate(events):
        if e['stage'] != 'run_started': continue
        tail = events[i+1:]
        end = next((x for x in tail if x['stage'] in ('run_finished', 'run_started')), events[-1])
        run_windows.append(dict(start=e['at'], end=end['at'], observed_span_seconds=end['at']-e['at'],
                                includes_unmeasured_pauses=end['stage'] != 'run_finished', end_stage=end['stage']))
    stages = {}
    for stage in sorted({e['stage'] for e in events}):
        values = [e['seconds'] for e in events if e['stage'] == stage and 'seconds' in e]
        if values:
            stages[stage] = dict(observations=len(values), sum_seconds=sum(values),
                                 min_seconds=min(values), max_seconds=max(values))
    files = query(DB, "SELECT download_status,count(*) AS files,"
        "COALESCE(sum(file_size_bytes),0) AS bytes FROM document_files GROUP BY download_status")
    rows = query(DB, "SELECT count(*) AS rows,count(DISTINCT procurement_id) AS procurements,"
        "count(DISTINCT (procurement_id,source_identity)) AS source_documents,"
        "count(*) FILTER(WHERE category_code IS NOT NULL) AS categorized_rows FROM structured_estimate_rows")[0]
    active_statuses = {'PENDING','PRE_RESEARCH_WAITING','CLAIMED','PROCESSING','RESEARCHING'}
    blockers = [json.loads(p.read_text()) for p in [ART/'network-blocker.json', ART/'http-start-boundary-blocker.json'] if p.exists()]
    finished = not any(q['status'] in active_statuses for q in queues)
    summary = dict(status=('COMPLETED' if finished else 'BLOCKED_INCOMPLETE' if blockers else 'RUNNING'), cohort=484,
        medals=dict(collections.Counter(q['current_effective_medal'] for q in queues)),
        characters=dict(collections.Counter(q['procurement_character'] for q in queues)),
        quality_gates=dict(collections.Counter(x['expected']['quality_status'] for x in cohort)),
        queue_statuses=dict(collections.Counter(q['status'] for q in queues)),
        claims=claims, files=files, raw_rows=rows, stages=stages,
        http_requests=len(reqs), http_statuses=dict(collections.Counter(str(x['http_status']) for x in reqs)),
        request_telemetry_bytes=sum(x.get('bytes_received') or 0 for x in reqs),
        retained_file_metadata_bytes_including_archive_members=query(DB, "SELECT sum(file_size_bytes) AS bytes FROM document_files WHERE local_path IS NOT NULL AND local_deleted_at IS NULL")[0]['bytes'],
        downloaded_file_event_bytes=sum(x.get('bytes_received') or 0 for x in file_events if x['result']=='DOWNLOADED'),
        file_event_attribution='Cohort URL hashes and experiment time window; shared consumers may overlap these URLs.',
        run_windows=run_windows,
        raw_rows_events=sum(e.get('rows',0) for e in events if e['stage']=='raw_rows'),
        raw_extraction_errors=[e for e in events if e['stage']=='raw_rows_error'],
        network_blocker=blockers,
        wire_starts=[e for e in events if e['stage']=='http_wire_start'],
        wire_violations=[e for e in events if e['stage']=='http_wire_interval_violation'],
        elapsed_wall_seconds=events[-1]['at']-first)
    dest=ROOT / 'docs/diagnostics/wip8_4'
    dest.mkdir(parents=True, exist_ok=True)
    for name,value in [('summary.json',summary),('cohort_queue_484.json',queues),
                        ('claim_order.json',claims),('eis_request_evidence.json',reqs),('eis_file_evidence.json',file_events)]:
        (dest / name).write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str))
    for name in ['events.jsonl','runtime_hashes.json','network-blocker.json']:
        if (ART / name).exists(): shutil.copy2(ART / name,dest / name)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('claims','wire_starts')},ensure_ascii=False,default=str))


if __name__ == '__main__':
    main()
