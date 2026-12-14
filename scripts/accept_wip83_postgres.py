"""Offline PostgreSQL acceptance. Run only against the dedicated S13 test DB."""
import copy
import hashlib
import json
import socket
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import psycopg2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.services.primary_qualification_v2.projection import SCOPE, canonical_fingerprint
from src.services.primary_qualification_v2.store import AssessmentStore
from src.services.primary_qualification_v2.worker import process_candidate

DB = "crm_wip83_acceptance_20261214_final"


def connect():
    # Approved peer admin route; all acceptance DML runs as the runtime DB role.
    conn = psycopg2.connect(dbname=DB)
    with conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        assert cur.fetchone()[0] == DB
        cur.execute("SET ROLE crm_app")
    conn.commit()
    return conn


def rows(conn, sql, args=()):
    with conn.cursor() as cur:
        cur.execute(sql, args)
        result = cur.fetchall()
    conn.commit()
    return result


def snapshot(conn):
    return rows(conn, "SELECT to_jsonb(a) FROM procurement_ai_assessments a ORDER BY id")


def forbidden(*args, **kwargs):
    raise AssertionError("Network/provider/repeated input call forbidden")


def main(bundle, output):
    records = json.loads(bundle.read_text())
    assert len(records) == len({r['canonical']['id'] for r in records}) == 484
    assert len({(r['canonical']['source_table'], str(r['canonical']['source_id']))
                for r in records}) == 484
    conn, observer = connect(), connect()
    store, other = AssessmentStore(conn), AssessmentStore(observer)
    assert not snapshot(conn), "Requires a fresh test database"
    # Seed a category consumer fixture with the SAME fingerprint and current flag.
    r = records[0]
    with conn.cursor() as cur:
        cur.execute("""INSERT INTO procurement_ai_assessments
            (authoritative_id, procurement_id, assessment_version, is_current,
             status, input_fingerprint, rules_version, proposed_level, normalized_result)
            VALUES (0,%s,1,true,'SUCCESS',%s,3,'GOLD',%s::jsonb)""",
                    (r['canonical']['id'], canonical_fingerprint(r['canonical']),
                     json.dumps({'scope': 'commercial_v3', 'fixture': True})))
    conn.commit()
    legacy = snapshot(conn)
    calls = 0

    def replay(record):
        def qualifier(source):
            nonlocal calls
            calls += 1
            pending = rows(observer, """SELECT normalized_result, is_current FROM
                procurement_ai_assessments WHERE procurement_id=%s AND status='PENDING'
                AND normalized_result->>'scope'=%s""", (record['canonical']['id'], SCOPE))
            assert len(pending) == 1 and not pending[0][1]
            assert pending[0][0]['source'] == source
            assert other.exists(record['canonical']['id'], canonical_fingerprint(record['canonical']))
            return record['result']
        return process_candidate(record['canonical'], store, lambda row: record['source'], qualifier)

    with patch.object(socket.socket, 'connect', forbidden), patch('urllib.request.urlopen', forbidden):
        # Two independent sessions: busy while held, including across commits.
        pid = r['canonical']['id']
        with store.lock(pid) as acquired:
            assert acquired
            assert process_candidate(r['canonical'], other, forbidden, forbidden) == 'busy'
        with other.lock(pid) as acquired:
            assert acquired
        first = Counter(replay(record) for record in records)
        before = snapshot(conn)
        second = Counter(process_candidate(record['canonical'], store, forbidden, forbidden)
                         for record in records)
        assert second == {'cached': 484} and before == snapshot(conn) and calls == 484
        primary = rows(conn, """SELECT procurement_id, normalized_result, is_current,
            assessment_version, status FROM procurement_ai_assessments
            WHERE normalized_result->>'scope'=%s ORDER BY id""", (SCOPE,))
        assert len(primary) == 484
        medals, characters, gates, clusters = Counter(), Counter(), Counter(), Counter()
        for record, (pid, p, current, version, status) in zip(records, primary):
            q = record['result']['qualification']
            assert pid == record['canonical']['id'] == record['canonical']['db_id']
            assert p['canonical_identity'] == dict(procurement_id=pid,
                source_table=record['canonical']['source_table'],
                source_id=str(record['canonical']['source_id']))
            assert p['source_table'] == record['result']['source_table']
            assert p['source_id'] == str(record['result']['source_id'])
            assert p['raw_result'] == record['result'] and p['source'] == record['source']
            assert p['cluster'] == q['object_classification']
            assert p['original_medal'] == p['final_preliminary_medal'] == record['expected']['medal']
            assert p['adjustments'] == [] and p['commercial_priority'] is None
            assert p['priority_status'] == 'NOT_APPLICABLE_PRIMARY_QUALIFICATION'
            assert not current
            gate = p['quality_gate']['quality_status']
            assert p['accepted'] == (gate in ('PASS', 'REVIEW'))
            assert status == ('SUCCESS' if p['accepted'] else 'FAILED')
            medals[p['original_medal']] += 1
            characters[p['procurement_character']] += 1
            gates[gate] += 1
            clusters[json.dumps(p['cluster'], sort_keys=True)] += 1
        assert medals == dict(GOLD=10, SILVER=156, BRONZE=41, WOOD=277)
        assert characters == dict(OBJECT_PROJECT=229, DIRECT_SUPPLY=175, DESIGN=31, OTHER=49)
        assert gates == dict(PASS=384, REVIEW=98, INVALID=2)
        assert first == dict(success=482, failed=2)
        # A controlled change to a real source fact creates a new history entry.
        changed = copy.deepcopy(r)
        changed['canonical']['initial_price'] = float(changed['canonical']['initial_price'] or 0) + 1
        changed['source']['acceptance_fact_change'] = 'initial_price + 1; saved model result reused'
        assert canonical_fingerprint(changed['canonical']) != canonical_fingerprint(r['canonical'])
        assert replay(changed) in ('success', 'failed')
        after = snapshot(conn)
        assert after[:-1] == before and len(after) == len(before) + 1
        assert after[-1][0]['assessment_version'] == primary[0][3] + 1
        # PENDING reservations survive connection loss and suppress a new request.
        pending_row = copy.deepcopy(r['canonical'])
        pending_row['initial_price'] = float(pending_row['initial_price'] or 0) + 2
        with store.lock(pid) as acquired:
            assert acquired
            store.reserve(pending_row, canonical_fingerprint(pending_row), r['source'])
        conn.close()
        conn = connect()
        assert process_candidate(pending_row, AssessmentStore(conn), forbidden, forbidden) == 'cached'
        # Session locks also release on disconnect.
        holder = connect()
        rows(holder, 'SELECT pg_advisory_lock(821,%s)', (pid,))
        holder.close()
        with other.lock(pid) as acquired:
            assert acquired
        assert rows(conn, 'SELECT to_jsonb(a) FROM procurement_ai_assessments a WHERE is_current') == legacy
    report = dict(database=DB, persistence='real PostgreSQL; cloned complete S13 schema',
                  input_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(), records=484,
                  first_pass=dict(first), second_pass=dict(second), medals=dict(medals),
                  procurement_characters=dict(characters), quality_gate=dict(gates),
                  clusters=dict(clusters), deepseek_calls=0, saved_result_callbacks=calls,
                  duplicate_assessments=0, changed_results_on_repeat=0,
                  fact_change_new_versions=1, prior_history_unchanged=True,
                  pending_disconnect_cached=True, advisory_lock_checks='passed',
                  legacy_current_unchanged=True, cohort_primary_rows=484,
                  final_primary_rows=486, extra_rows='1 fact-change version + 1 retained PENDING probe',
                  errors=[], production_writes=0)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    conn.close()
    observer.close()


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
