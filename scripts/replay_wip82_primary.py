"""Replay saved WIP-7.13 through the primary worker, with no network or CRM writes.

Input: private saved484.json assembled from original inputs, final rows, recovery
audit, original/retry results and canonical_db_rows on S13. SQLite below is only
an isolated replay test double, not a proposed production storage mechanism.
"""
import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.services.primary_qualification_v2.worker import process_candidate


class ReplayStore:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.execute("""CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY, procurement_id INTEGER, fingerprint TEXT,
            source TEXT, projection TEXT, UNIQUE(procurement_id, fingerprint))""")
        self.conn.commit()

    @contextmanager
    def lock(self, procurement_id):
        yield True  # Offline, one sequential process; PG lock is tested separately.

    def exists(self, procurement_id, fingerprint):
        return self.conn.execute("SELECT 1 FROM assessments WHERE procurement_id=? AND fingerprint=?",
                                 (procurement_id, fingerprint)).fetchone() is not None

    def reserve(self, row, fingerprint, source):
        cur = self.conn.execute("INSERT INTO assessments(procurement_id,fingerprint,source) VALUES(?,?,?)",
                                (row["id"], fingerprint, json.dumps(source, ensure_ascii=False)))
        self.conn.commit()
        return cur.lastrowid

    def finish(self, assessment_id, projection, source):
        self.conn.execute("UPDATE assessments SET projection=? WHERE id=?",
                          (json.dumps(projection, ensure_ascii=False), assessment_id))
        self.conn.commit()


def replay(bundle, output):
    records = json.loads(bundle.read_text(encoding="utf-8"))
    identities = {(r["result"]["source_table"], r["result"]["source_id"]) for r in records}
    assert len(records) == len(identities) == 484
    output.mkdir(parents=True, exist_ok=True)
    db_path = output / "replay.sqlite"
    if db_path.exists():
        raise ValueError("Use a new output directory; previous replay must remain unchanged")
    store = ReplayStore(db_path)
    first, second = Counter(), Counter()
    with patch("urllib.request.urlopen", side_effect=AssertionError("Network forbidden in replay")):
        for r in records:
            first[process_candidate(r["canonical"], store, lambda row: r["source"],
                                    lambda source: r["result"])] += 1
        for r in records:
            second[process_candidate(r["canonical"], store,
                                     lambda row: (_ for _ in ()).throw(AssertionError("Repeated input build")),
                                     lambda source: (_ for _ in ()).throw(AssertionError("Repeated model call")))] += 1
    projections = [json.loads(row[0]) for row in store.conn.execute("SELECT projection FROM assessments ORDER BY id")]
    medals, scenarios, gates = Counter(), Counter(), Counter()
    for r, p in zip(records, projections):
        q = r["result"]["qualification"]
        assert p["raw_result"] == r["result"]
        assert p["cluster"] == q["object_classification"]
        assert p["original_medal"] == p["final_preliminary_medal"] == r["expected"]["medal"]
        assert p["procurement_id"] == r["canonical"]["db_id"]
        medals[p["original_medal"]] += 1
        scenarios[p["procurement_character"]] += 1
        gates[p["quality_gate"]["quality_status"]] += 1
    assert medals == dict(GOLD=10, SILVER=156, BRONZE=41, WOOD=277)
    assert second == {"cached": 484}
    report = dict(records=484, api_requests=0, input_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
                  first_pass=dict(first), second_pass=dict(second), medals=dict(medals),
                  scenarios=dict(scenarios), original_quality_gate=dict(gates),
                  assessment_date="2026-12-09", crm_writes=0, cluster_mismatches=0,
                  medal_mismatches=0, priority_status="BLOCKED_APPROVED_PROCUREMENT_RULE_MISSING",
                  persistence="isolated SQLite replay double; production PostgreSQL write not executed")
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (output / "results484.json").write_text(json.dumps(projections, ensure_ascii=False, indent=2), encoding="utf-8")
    store.conn.close()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.bundle, args.output), indent=2))
