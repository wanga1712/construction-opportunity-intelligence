"""Populate only the fixed cohort through existing planning and queue writers."""
import collections
from historical_priority import compute_historical_priority
import json
import shutil
import time
from pathlib import Path
from context import ART, GEN, event, initialize


def main():
    iso, prod, cohort = initialize()
    import psycopg2
    import psycopg2.extras
    from src.services.commercial_routing_v3 import queue_plan_v2 as qp
    from src.services.commercial_routing_v3.reconciliation_document_plan import prepare_document_plans, plan_queue_status
    from src.services.commercial_routing_v3.reconciliation_queue_writer import write_queue_plan
    from document_processor.backends.state_repository import S13V2StateRepository
    original_priority = qp.compute_queue_priority_v2
    qp.compute_queue_priority_v2 = lambda **kw: compute_historical_priority(original_priority, **kw)
    start = time.monotonic()
    conn = psycopg2.connect(**iso)
    with conn.cursor() as cur:
        cur.execute('SELECT count(*) FROM document_processing_queue')
        assert cur.fetchone()[0] == 0, 'Refusing duplicate population'
    sources, opportunities = {}, {}
    for item in cohort:
        source = dict(item['canonical'])
        q = item['result']['qualification']
        pid = int(source['id'])
        medal = q['preliminary_medal']
        character = q['procurement_character']
        source['document_discovery'] = True
        source['document_route'] = dict(procurement_mode=character,
            route_source='WIP84_SAVED_PRIMARY_QUALIFICATION_V2',
            route_reason='HISTORICAL_AS_OF_2026_12_03',
            evidence=[dict(saved_result=item['result'], expected=item['expected'],
                           primary_quality_gate_accepted=False,
                           primary_acceptance='NOT_GRANTED_BY_DOCUMENT_ADMISSION')])
        sources[pid] = source
        track = {'DIRECT_SUPPLY': 'DIRECT_SUPPLY', 'DESIGN': 'DESIGN'}.get(character, 'EMBEDDED_MATERIAL')
        opportunities[pid] = [dict(source, procurement_id=pid,
            opportunity_track=track, commercial_state='OPEN',
            candidate_initial_medal=medal, current_effective_medal=medal,
            commercial_category_code=None, category_code=None, planning_context_only=True)]
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        plans, stats = prepare_document_plans(cur, generation=GEN,
            candidates=[(pid, None, 'WIP84_FIXED_COHORT') for pid in sources],
            sources=sources, opportunities=opportunities, apply=True)
        statuses = collections.Counter()
        for pid, plan in plans.items():
            medal = opportunities[pid][0]['candidate_initial_medal']
            status = plan_queue_status(plan)
            write_queue_plan(cur, row=None, source=sources[pid],
                priority=dict(queue_medal=medal, queue_initial_medal=medal, queue_current_medal=medal),
                plan=plan, generation=GEN, reason='WIP84_HISTORICAL_COHORT',
                status=status, policy_version='WIP84_NATIVE_HISTORICAL_V1')
            statuses[status] += 1
    conn.commit()
    event('population', seconds=time.monotonic()-start, statuses=dict(statuses), **stats)
    (ART / 'cohort.saved.json').write_text(json.dumps(cohort, ensure_ascii=False))
    (ART / 'plans.json').write_text(json.dumps(plans, default=str, ensure_ascii=False))
    # Copy reusable originals; parsers/converters must never write beside prod files.
    copy_start = time.monotonic()
    source_conn = psycopg2.connect(**prod)
    with source_conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT procurement_id,url_hash,file_name,local_path FROM document_files WHERE procurement_id=ANY(%s) AND local_path IS NOT NULL AND local_deleted_at IS NULL", (list(sources),))
        reusable = {(x['procurement_id'], x['url_hash'], x['file_name']): x['local_path'] for x in cur.fetchall() if Path(x['local_path']).is_file()}
    source_conn.close()
    state = S13V2StateRepository(iso, pipeline_generation=GEN)
    count = size = 0
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute('SELECT id,procurement_id,url_hash,file_name,physical_download_key FROM document_files')
        docs = cur.fetchall()
    for doc in docs:
        path = reusable.get((doc['procurement_id'], doc['url_hash'], doc['file_name']))
        if not path:
            continue
        dst = ART / 'cache' / str(doc['id']) / Path(path).name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dst)
        state.mark_local_artifact(doc['id'], str(dst), doc['physical_download_key'], dst.stat().st_size)
        count += 1
        size += dst.stat().st_size
    event('cache_copy', seconds=time.monotonic()-copy_start, files=count, bytes=size)
    conn.close()
    print(json.dumps(dict(population=stats, statuses=dict(statuses), cached_files=count, cached_bytes=size)))


if __name__ == '__main__':
    main()
