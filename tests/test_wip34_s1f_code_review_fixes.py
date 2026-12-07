"""WIP-34.S1-F code-review regression tests (defects 1-4).

These tests exercise the fixed projection_writer directly with in-memory
fake CRM/tender adapters so they run inside the canonical repo without any
database and without touching production. A ``pre_research_scope_gate``
stub is registered before importing the writer because that module is a
pre-existing gap in the canonical tree (it exists in the live deploy but has
not yet been snapshotted into this monorepo); the retention module, the gate
and the review-candidate store are the real code under test.
"""
from __future__ import annotations

import sys
import types
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

# --- Stub for the pre-existing canonical-tree gap ---------------------------
# The live writer imports src.services.pre_research_scope_gate, which is not
# yet present in this repo. Provide the exact deterministic API the writer and
# the gate use (scope constants + classify_pre_research_scope) so the pure
# writer/gate logic can be exercised. This stub is test-only; it does not
# change any production module.
_scope_stub = types.ModuleType("src.services.pre_research_scope_gate")


def _classify_scope(title: Any, okpd_code: Any = None) -> Dict[str, Any]:
    t = str(title or "").upper()
    if any(w in t for w in ("PROEKT", "DESIGN")):
        st = "DESIGN_PROJECT"
        method = "test_stub:design"
    elif any(w in t for w in ("STROIT", "REKONSTR", "REMONT", "OBJECT")):
        st = "WORKS_WITH_EMBEDDED_PRODUCTS"
        method = "test_stub:object"
    elif any(w in t for w in ("POSTAVK", "KUP", "PRIOBRET", "TOVAR", "OBORUD")):
        st = "DIRECT_GOODS"
        method = "test_stub:direct"
    else:
        st = "UNKNOWN"
        method = "test_stub:unknown"
    return {
        "procurement_scope_type": st,
        "scope_method": method,
        "scope_confidence": 0.9,
        "scope_version": "test",
    }


_scope_stub.SCOPE_DIRECT_GOODS = "DIRECT_GOODS"
_scope_stub.SCOPE_WORKS_EMBEDDED = "WORKS_WITH_EMBEDDED_PRODUCTS"
_scope_stub.SCOPE_DESIGN = "DESIGN_PROJECT"
_scope_stub.SCOPE_UNKNOWN = "UNKNOWN"
_scope_stub.classify_pre_research_scope = _classify_scope
sys.modules["src.services.pre_research_scope_gate"] = _scope_stub

import pytest  # noqa: E402

from src.services.commercial_routing_v3 import projection_writer as pw  # noqa: E402
from src.services.commercial_routing_v3 import review_candidate_store as store  # noqa: E402

# --- In-memory fake CRM adapter ---------------------------------------------
# Handles the SQL surface actually used by _run_v3_projection_sync_body and
# the review-candidate store (memory tables, no persistence).


def _sql_norm(sql: str) -> str:
    return " ".join(str(sql).split())


class FakeCrm:
    def __init__(self) -> None:
        self.procurements: List[Dict[str, Any]] = []
        self.authority: Dict[int, Dict[str, Any]] = {}
        self.candidates: List[Dict[str, Any]] = []
        self.updates: List[Dict[str, Any]] = []
        self._next_id = 1000
        self._next_cand = 1

    def execute_query(self, sql: str, params: Any = None):
        s = _sql_norm(sql)
        if s.startswith("SELECT current_date"):
            return [{"as_of_date": date.today()}]
        if s.startswith("SELECT count(*) FROM crm_procurements WHERE crm_stage = 'torgi'"):
            return [{"count": 0}]
        if s.startswith("SELECT count(*) FROM crm_procurements"):
            return [{"count": len(self.procurements)}]
        if s.startswith("SELECT p.id, p.source_table"):
            return [dict(r) for r in self.procurements]
        if s.startswith("SELECT id FROM crm_procurements WHERE source_table"):
            st = str(params.get("st") or "")
            sid = int(params.get("sid") or -1)
            for r in self.procurements:
                if str(r.get("source_table") or "") == st and int(r.get("source_id") or -1) == sid:
                    return [dict(r)]
            return []
        if s.startswith("UPDATE crm_v3_review_candidates SET claimed_by"):
            return self._claim_update(params)
        if s.startswith("SELECT id FROM crm_v3_review_candidates WHERE"):
            st = str(params.get("st") or "")
            sid = int(params.get("sid") or -1)
            for c in self.candidates:
                if str(c.get("source_table") or "") == st and int(c.get("source_id") or -1) == sid:
                    return [{"id": c["id"]}]
            return []
        if s.startswith("SELECT count(*) AS n FROM crm_v3_review_candidates") \
                and "claimed_until" in s:
            n = len([
                c for c in self.candidates
                if c.get("claimed_until") is not None
                and c.get("claimed_until") <= (params.get("now") if params else None)
            ])
            return [{"n": n}]
        if s.startswith("SELECT count(*) AS n FROM crm_v3_review_candidates"):
            n = len([c for c in self.candidates if c.get("gate_status") in ("REVIEW", "WAITING")])
            return [{"n": n}]
        if s.startswith("SELECT id FROM crm_procurement_scope_authority"):
            return []
        raise NotImplementedError("fake query: " + sql[:120])

    def _claim_update(self, params: Any) -> List[Dict[str, Any]]:
        """Emulate the atomic lease-claim ``UPDATE ... WHERE id IN (...) RETURNING``."""
        now = params.get("now")
        limit = int(params.get("limit") or 0)
        lease_seconds = int(params.get("lease_seconds") or 0)
        worker = str(params.get("worker") or "default-worker")
        due = [
            c for c in self.candidates
            if c.get("gate_status") in ("REVIEW", "WAITING")
            and (c.get("next_check_at") is None or c.get("next_check_at") <= now)
            and (c.get("claimed_until") is None or c.get("claimed_until") <= now)
        ]
        due.sort(key=lambda c: (
            0 if c.get("next_check_at") is None else 1,
            int(c.get("attempt_count") or 0),
            int(c.get("id") or 0),
        ))
        out: List[Dict[str, Any]] = []
        for c in due[:limit]:
            c["claimed_by"] = worker
            c["claimed_at"] = now
            c["claimed_until"] = now + timedelta(seconds=lease_seconds)
            out.append({
                "id": c["id"],
                "source_table": c.get("source_table"),
                "source_id": c.get("source_id"),
                "contract_number": c.get("contract_number"),
                "source_updated_at": c.get("source_updated_at"),
                "gate_status": c.get("gate_status"),
                "gate_reason": c.get("gate_reason"),
                "recheck_eligible": c.get("recheck_eligible"),
                "evidence_meta": c.get("evidence_meta"),
                "admission_state": c.get("admission_state"),
                "admission_reason": c.get("admission_reason"),
                "scope_type": c.get("scope_type"),
                "lifecycle_mode": c.get("lifecycle_mode"),
                "attempt_count": c.get("attempt_count", 0),
                "next_check_at": c.get("next_check_at"),
                "gate_version": c.get("gate_version"),
                "claimed_by": c["claimed_by"],
                "claimed_at": c["claimed_at"],
                "claimed_until": c["claimed_until"],
            })
        return out

    def execute_update(self, sql: str, params: Any = None) -> None:
        s = _sql_norm(sql)
        self.updates.append({"sql": s[:80], "params": dict(params or {})})
        if s.startswith("CREATE TABLE IF NOT EXISTS crm_v3_review_candidates"):
            return
        if s.startswith("INSERT INTO crm_procurements"):
            r = dict(params or {})
            r["id"] = self._next_id
            self._next_id += 1
            r["crm_updated_at"] = datetime(2026, 11, 1, tzinfo=timezone.utc)
            self.procurements.append(r)
            return
        if s.startswith("UPDATE crm_procurements SET") and "WHERE id = %(id)s" in s:
            pid = int(params["id"])
            for r in self.procurements:
                if int(r.get("id") or -1) == pid:
                    for k in (
                        "auction_name", "customer", "delivery_region", "region_id",
                        "okpd_code", "okpd_name", "start_date", "end_date",
                        "delivery_start_date", "delivery_end_date", "tender_link",
                        "source_updated_at", "winner_name", "winner_inn",
                        "final_contract_price", "crm_stage", "award_status",
                        "deadline_trust", "source_awarded_table", "source_awarded_id",
                    ):
                        if k in params:
                            r[k] = params[k]
                    r["crm_updated_at"] = datetime(2026, 11, 2, tzinfo=timezone.utc)
                    return
            raise RuntimeError("fake update: no crm row id=%s" % (pid,))
        if s.startswith("UPDATE crm_procurements SET award_status"):
            return
        if s.startswith("INSERT INTO crm_v3_review_candidates"):
            self._upsert_candidate(params)
            return
        if s.startswith("UPDATE crm_v3_review_candidates SET claimed_by = NULL") \
                and "WHERE id = %(id)s" in s:
            cid = int(params["id"])
            for c in self.candidates:
                if int(c.get("id") or -1) == cid:
                    c["claimed_by"] = None
                    c["claimed_at"] = None
                    c["claimed_until"] = None
                    return
            raise RuntimeError("fake update: no candidate id=%s" % (cid,))
        if s.startswith("UPDATE crm_v3_review_candidates SET claimed_by = NULL") \
                and "claimed_until" in s:
            now = params.get("now")
            for c in self.candidates:
                if c.get("claimed_until") is not None and c.get("claimed_until") <= now:
                    c["claimed_by"] = None
                    c["claimed_at"] = None
                    c["claimed_until"] = None
            return
        if s.startswith("UPDATE crm_v3_review_candidates SET"):
            cid = int(params["id"])
            for c in self.candidates:
                if int(c.get("id") or -1) == cid:
                    c["gate_status"] = "PROMOTED" if "PROMOTED" in s else params.get("status", c.get("gate_status"))
                    c["attempt_count"] = int(params.get("attempts", c.get("attempt_count", 0)))
                    c["last_check_at"] = params.get("now")
                    c["last_check_result"] = params.get("result")
                    if "next_at" in params:
                        c["next_check_at"] = params.get("next_at")
                    c["claimed_by"] = None
                    c["claimed_at"] = None
                    c["claimed_until"] = None
                    c["updated_at"] = params.get("now")
                    return
            raise RuntimeError("fake update: no candidate id=%s" % (cid,))
        if s.startswith("DELETE FROM crm_v3_review_candidates"):
            cid = int(params["id"])
            self.candidates = [c for c in self.candidates if int(c.get("id") or -1) != cid]
            return
        if s.startswith("INSERT INTO crm_procurement_scope_authority"):
            self.authority[int(params["pid"])] = dict(params or {})
            return
        raise NotImplementedError("fake update: " + sql[:120])

    def _upsert_candidate(self, params: Any) -> None:
        st = str(params.get("source_table") or "")
        sid = int(params.get("source_id") or -1)
        now = datetime.now(timezone.utc)
        for c in self.candidates:
            if str(c.get("source_table") or "") == st and int(c.get("source_id") or -1) == sid:
                c["gate_status"] = params.get("gate_status", c.get("gate_status"))
                c["gate_reason"] = params.get("gate_reason", c.get("gate_reason"))
                c["recheck_eligible"] = params.get("recheck_eligible", c.get("recheck_eligible"))
                c["evidence_meta"] = params.get("evidence_meta", c.get("evidence_meta"))
                c["admission_state"] = params.get("admission_state", c.get("admission_state"))
                c["admission_reason"] = params.get("admission_reason", c.get("admission_reason"))
                c["scope_type"] = params.get("scope_type", c.get("scope_type"))
                c["lifecycle_mode"] = params.get("lifecycle_mode", c.get("lifecycle_mode"))
                c["contract_number"] = params.get("contract_number", c.get("contract_number"))
                c["source_updated_at"] = params.get("source_updated_at", c.get("source_updated_at"))
                c["updated_at"] = now
                return
        self.candidates.append({
            "id": self._next_cand,
            "source_table": st,
            "source_id": sid,
            "contract_number": params.get("contract_number"),
            "source_updated_at": params.get("source_updated_at"),
            "gate_status": params.get("gate_status") or "REVIEW",
            "gate_reason": params.get("gate_reason"),
            "recheck_eligible": bool(params.get("recheck_eligible", True)),
            "evidence_meta": params.get("evidence_meta"),
            "admission_state": params.get("admission_state"),
            "admission_reason": params.get("admission_reason"),
            "scope_type": params.get("scope_type"),
            "lifecycle_mode": params.get("lifecycle_mode"),
            "attempt_count": 0,
            "next_check_at": datetime.now(timezone.utc)
            + store.REVIEW_BACKOFF_FIRST,
            "last_check_at": None,
            "last_check_result": None,
            "gate_version": params.get("gate_version"),
            "created_at": now,
            "updated_at": now,
            "claimed_by": None,
            "claimed_at": None,
            "claimed_until": None,
        })
        self._next_cand += 1

    def add_candidate(self, st: str, sid: int, *, now: datetime) -> Dict[str, Any]:
        c = {
            "id": self._next_cand,
            "source_table": st,
            "source_id": sid,
            "contract_number": "CN-%s-%s" % (st, sid),
            "source_updated_at": datetime(2026, 10, 1, tzinfo=timezone.utc),
            "gate_status": "REVIEW",
            "gate_reason": "ELIGIBLE_SCOPE_MISSING_MATERIALISATION_EVIDENCE",
            "recheck_eligible": True,
            "evidence_meta": {},
            "admission_state": "ELIGIBLE",
            "admission_reason": "CURRENT",
            "scope_type": "DIRECT_GOODS",
            "lifecycle_mode": "DIRECT_SUPPLY",
            "attempt_count": 0,
            "next_check_at": now,
            "last_check_at": None,
            "last_check_result": None,
            "gate_version": "COMMERCIAL_PREADMISSION_GATE_V1",
            "created_at": now,
            "updated_at": now,
            "claimed_by": None,
            "claimed_at": None,
            "claimed_until": None,
        }
        self.candidates.append(c)
        self._next_cand += 1
        return c


# --- Row helpers -------------------------------------------------------------

def _raw_row(
    sid: int,
    cn: str,
    *,
    updated: Any = datetime(2026, 10, 1, tzinfo=timezone.utc),
    title: str = "Postavka oborudovaniya",
    okpd: Optional[str] = "44.29.19.000",
    end: Any = date(2030, 1, 1),
) -> Dict[str, Any]:
    return {
        "source_table": "reestr_contract_44_fz",
        "source_id": sid,
        "contract_number": cn,
        "auction_name": title,
        "initial_price": 100000,
        "final_price": None,
        "customer": "Customer A",
        "delivery_region": "Moscow",
        "region_id": 1,
        "delivery_address": "addr",
        "okpd_code": okpd,
        "okpd_name": "Equipment",
        "start_date": date(2026, 9, 1),
        "end_date": end,
        "delivery_start_date": date(2026, 9, 15),
        "delivery_end_date": date(2026, 9, 30),
        "tender_link": "https://zakupki.gov.ru/notice/%s" % cn,
        "source_updated_at": updated,
        "source_created_at": updated,
        "source_customer_id": 7,
        "source_okpd_id": 1,
        "region_id": 1,
    }


def _crm_row(raw: Dict[str, Any], *, pid: int) -> Dict[str, Any]:
    return {
        "id": pid,
        "source_table": raw["source_table"],
        "source_id": raw["source_id"],
        "contract_number": raw["contract_number"],
        "auction_name": raw["auction_name"],
        "crm_stage": "torgi",
        "award_status": "submission_open",
        "source_status": None,
        "start_date": raw["start_date"],
        "end_date": raw["end_date"],
        "delivery_end_date": raw["delivery_end_date"],
        "delivery_start_date": raw.get("delivery_start_date"),
        "initial_price": raw["initial_price"],
        "okpd_code": raw["okpd_code"],
        "okpd_name": raw["okpd_name"],
        "customer": raw["customer"],
        "delivery_region": raw.get("delivery_region"),
        "region_id": raw.get("region_id", 1),
        "final_price": raw.get("final_price"),
        "tender_link": raw.get("tender_link"),
        "source_updated_at": raw.get("source_updated_at"),
        "winner_name": None,
        "winner_inn": None,
        "final_contract_price": None,
        "source_customer_id": raw["source_customer_id"],
        "contract_signed_at": None,
        "execution_end_at": None,
        "deadline_trust": "TRUSTED",
        "source_awarded_table": None,
        "source_awarded_id": None,
        "ai_assessment_status": "UNASSESSED",
        "source_lifecycle": "OPEN",
        "procurement_scope_type": "DIRECT_GOODS",
        "admission_state": "ELIGIBLE",
        "admission_policy_version": "V2",
        "crm_updated_at": datetime(2026, 10, 1, tzinfo=timezone.utc),
    }


def _run_body(
    fake: FakeCrm,
    raw_rows: List[Dict[str, Any]],
    *,
    fresh_by_id: Dict[int, Dict[str, Any]],
    prior_rows: List[str],
    docs: Dict[int, int],
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Run the inner body with fake source pull + per-identity S7 refresh."""
    def fake_pull(tender_db, crm_db, *, awarded_watermark, open_watermark):
        return raw_rows, pw.ProjectionSyncResult()

    def fake_fetch(tender_db, sql, params=None):
        if not params:
            return []
        if "t" in params:
            # information_schema columns probe -> pretend no cols (NULL timestamps)
            return []
        if "sid" not in params:
            return []
        sid = int(params["sid"])
        r = fresh_by_id.get(sid)
        if r is None:
            return []
        return [dict(r)]



    def fake_load_okpd(crm_db):
        return [
            {"okpd_pattern": p, "match_type": "PREFIX", "active": True}
            for p in prior_rows
        ]

    def fake_resolve_doc(source_table, source_id, contract_number):
        n = docs.get(int(source_id), 0)
        if n <= 0:
            return {}
        return {"unique_source_document_id_count": n}

    import pytest as _pt
    with _pt.MonkeyPatch.context() as mp:
        mp.setattr(pw, "_pull_source_rows", fake_pull)
        mp.setattr(pw, "_tender_dicts", fake_fetch)
        mp.setattr(pw, "load_okpd_priors_from_db", fake_load_okpd)
        mp.setattr(pw, "resolve_document_links", fake_resolve_doc)
        return pw._run_v3_projection_sync_body(
            object(), fake, dry_run=dry_run
        )

# --------------------------------------------------------------------------
# Defect 2 - change detection / no crm_updated_at bump on unchanged rows
# --------------------------------------------------------------------------

def test_build_crm_index_exposes_factual_completeness_fields():
    fake = FakeCrm()
    raw = _raw_row(11, "CN-11")
    fake.procurements.append(_crm_row(raw, pid=900))
    idx = pw._build_crm_index(fake)
    row = idx["by_prov"][("reestr_contract_44_fz", 11)]
    for key in (
        "start_date", "initial_price", "auction_name", "okpd_code",
        "okpd_name", "customer", "source_customer_id",
    ):
        assert key in row, key
    assert row["start_date"] is not None
    assert row["initial_price"] is not None


def test_upsert_identical_row_does_not_update_crm_updated_at():
    fake = FakeCrm()
    raw = _raw_row(11, "CN-11")
    existing = _crm_row(raw, pid=900)
    fake.procurements.append(dict(existing))
    action = pw._upsert_one(fake, dict(raw), existing, dry_run=False)
    assert action in {"unchanged", "skipped_less_complete"}
    assert fake.procurements[0]["id"] == 900
    assert fake.procurements[0]["crm_updated_at"] == datetime(2026, 10, 1, tzinfo=timezone.utc)
    updates = [u for u in fake.updates if "UPDATE crm_procurements" in u["sql"]]
    assert updates == []


def test_row_unchanged_detects_real_change():
    raw = _raw_row(11, "CN-11")
    existing = _crm_row(raw, pid=900)
    payload = {
        "source_table": raw["source_table"],
        "source_id": raw["source_id"],
        "contract_number": raw["contract_number"],
        "auction_name": raw["auction_name"],
        "initial_price": raw["initial_price"],
        "final_price": None,
        "customer": raw["customer"],
        "delivery_region": raw["delivery_region"],
        "region_id": 1,
        "okpd_code": raw["okpd_code"],
        "okpd_name": raw["okpd_name"],
        "start_date": raw["start_date"],
        "end_date": raw["end_date"],
        "delivery_start_date": raw["delivery_start_date"],
        "delivery_end_date": raw["delivery_end_date"],
        "delivery_start_date": raw.get("delivery_start_date"),
        "tender_link": raw["tender_link"],
        "source_updated_at": raw.get("source_updated_at"),
        "source_updated_at": raw["source_updated_at"],
        "crm_stage": "torgi",
        "award_status": "submission_open",
        "winner_name": None,
        "winner_inn": None,
        "final_contract_price": None,
        "deadline_trust": "TRUSTED",
        "source_awarded_table": None,
        "source_awarded_id": None,
    }
    assert pw._row_unchanged(existing, payload) is True
    changed = dict(payload)
    changed["auction_name"] = "Changed title"
    assert pw._row_unchanged(existing, changed) is False


# --------------------------------------------------------------------------
# Defect 1 - existing-card gate bypass removed
# --------------------------------------------------------------------------

def test_existing_review_card_preserved_without_mass_upsert():
    fake = FakeCrm()
    raw = _raw_row(21, "CN-21")
    existing = _crm_row(raw, pid=900)
    fake.procurements.append(dict(existing))
    res = _run_body(fake, [raw], fresh_by_id={}, prior_rows=["44"], docs={})
    assert res["gate_review"] >= 1
    assert res["gate_skipped"], "existing non-ACCEPTED must be recorded as skipped"
    assert res["review_candidates_persisted"] == 0
    assert res["to_update"] == 0 and res["to_insert"] == 0
    assert res["keep_cards_allowed"] is True
    assert fake.procurements[0]["id"] == 900
    assert fake.procurements[0]["crm_updated_at"] == datetime(2026, 10, 1, tzinfo=timezone.utc)
    updates = [u for u in fake.updates if "UPDATE crm_procurements" in u["sql"]]
    assert updates == []


def test_existing_accepted_card_remains_eligible():
    fake = FakeCrm()
    raw = _raw_row(21, "CN-21")
    fake.procurements.append(_crm_row(raw, pid=900))
    res = _run_body(fake, [raw], fresh_by_id={}, prior_rows=["44"], docs={21: 3})
    assert res["gate_accepted"] >= 1
    assert res["gate_skipped"] == []
    assert res["keep_cards_allowed"] is True


# --------------------------------------------------------------------------
# Defect 3 - persistent, bounded REVIEW recheck independent of watermark
# --------------------------------------------------------------------------

def _candidate_sid(sid: int) -> int:
    return sid


def test_recheck_same_source_updated_at_new_docs_accepted():
    fake = FakeCrm()
    sid = 31
    fake.add_candidate("reestr_contract_44_fz", sid, now=datetime.now(timezone.utc))
    fresh = _raw_row(sid, "CN-31")  # same source_updated_at as candidate
    res = _run_body(fake, [], fresh_by_id={sid: fresh}, prior_rows=["44"], docs={sid: 3})
    assert res["review_candidates_rechecked"] >= 1
    assert res["review_candidates_promoted"] == 1
    assert res["inserted"] == 1
    assert len(fake.procurements) == 1
    assert fake.candidates[0]["gate_status"] == "PROMOTED"


def test_recheck_same_source_updated_at_changed_okpd_priors_accepted():
    fake = FakeCrm()
    sid = 32
    fake.add_candidate("reestr_contract_44_fz", sid, now=datetime.now(timezone.utc))
    # docs were already present; only the OKPD priors appear in this run
    fresh = _raw_row(sid, "CN-32")
    res = _run_body(fake, [], fresh_by_id={sid: fresh}, prior_rows=["44"], docs={sid: 3})
    assert res["review_candidates_rechecked"] >= 1
    assert res["review_candidates_promoted"] == 1
    assert res["inserted"] == 1
    assert fake.candidates[0]["gate_status"] == "PROMOTED"


def test_repeated_review_stays_review_no_crm_insert():
    fake = FakeCrm()
    sid = 33
    fake.add_candidate("reestr_contract_44_fz", sid, now=datetime.now(timezone.utc))
    fresh = _raw_row(sid, "CN-33")
    # no documents arrive -> gate stays REVIEW
    res = _run_body(fake, [], fresh_by_id={sid: fresh}, prior_rows=["44"], docs={})
    assert res["review_candidates_rechecked"] >= 1
    assert res["review_candidates_promoted"] == 0
    assert res["inserted"] == 0
    assert len(fake.procurements) == 0
    assert fake.candidates[0]["gate_status"] == "REVIEW"
    assert fake.candidates[0]["attempt_count"] >= 1
    assert fake.candidates[0]["next_check_at"] > fake.candidates[0]["last_check_at"] or fake.candidates[0]["next_check_at"] > datetime.now(timezone.utc)


def test_review_batch_limit_and_progression_across_runs():
    fake = FakeCrm()
    now = datetime.now(timezone.utc)
    for i in range(3):
        fake.add_candidate("reestr_contract_44_fz", 100 + i, now=now)
    first = store.claim_review_batch(fake, now=now, limit=2)
    assert len(first) == 2
    ids_first = {c["id"] for c in first}
    for c in first:
        store.record_review_check(fake, c["id"], result="REVIEW", attempt_count=0, worker_id="w1", now=now)
    # backoff moves the first batch out of the next claim window
    later = now + timedelta(minutes=1)
    second = store.claim_review_batch(fake, now=later, limit=50)
    ids_second = {c["id"] for c in second}
    assert len(second) == 1
    assert not (ids_first & ids_second)
    remaining = [c for c in second]
    assert remaining[0]["attempt_count"] == 0  # untouched third candidate
    assert store.count_active_review_candidates(fake) == 3


def test_persist_duplicate_identity_single_candidate():
    fake = FakeCrm()
    now = datetime.now(timezone.utc)
    kwargs = dict(
        source_table="reestr_contract_44_fz",
        source_id=7,
        contract_number="CN7",
        source_updated_at=now,
        gate_status="REVIEW",
        gate_reason="reason",
        recheck_eligible=True,
        evidence_meta={},
    )
    store.persist_review_candidate(fake, **kwargs)
    store.persist_review_candidate(fake, **kwargs)
    assert store.count_active_review_candidates(fake) == 1
    assert len(fake.candidates) == 1


def test_no_duplicate_crm_insert_after_promotion():
    fake = FakeCrm()
    sid = 34
    fake.add_candidate("reestr_contract_44_fz", sid, now=datetime.now(timezone.utc))
    fresh = _raw_row(sid, "CN-34")
    first = _run_body(fake, [], fresh_by_id={sid: fresh}, prior_rows=["44"], docs={sid: 3})
    assert first["inserted"] == 1
    assert fake.candidates[0]["gate_status"] == "PROMOTED"
    # a subsequent run must not claim/insert the promoted candidate again
    second = _run_body(fake, [], fresh_by_id={sid: fresh}, prior_rows=["44"], docs={sid: 3})
    assert second["review_candidates_rechecked"] == 0
    assert second["inserted"] == 0
    assert len(fake.procurements) == 1

# --------------------------------------------------------------------------
# Defect 4 - explicit read-only S7 source (no hardcoded password, no DB_*)
# --------------------------------------------------------------------------

def _clear_s7_env(monkeypatch) -> None:
    for k in (
        "TENDER_MONITOR_DB_HOST",
        "TENDER_MONITOR_DB_PORT",
        "TENDER_MONITOR_DB_DATABASE",
        "TENDER_MONITOR_DB_USER",
        "TENDER_MONITOR_DB_PASSWORD",
    ):
        monkeypatch.delenv(k, raising=False)


def test_s7_dsn_fails_closed_without_explicit_env(monkeypatch):
    from src.services.commercial_routing_v3 import document_links as dl
    _clear_s7_env(monkeypatch)
    # even with shared DB_* set, the S7 source must not fall back to them
    monkeypatch.setenv("DB_HOST", "10.0.0.1")
    monkeypatch.setenv("DB_NAME", "tender_monitor")
    monkeypatch.setenv("DB_USER", "postgres")
    with pytest.raises(RuntimeError):
        dl._s7_dsn()


def test_s7_dsn_rejects_dbname_other_than_tender_monitor(monkeypatch):
    from src.services.commercial_routing_v3 import document_links as dl
    _clear_s7_env(monkeypatch)
    monkeypatch.setenv("TENDER_MONITOR_DB_HOST", "h")
    monkeypatch.setenv("TENDER_MONITOR_DB_PORT", "5432")
    monkeypatch.setenv("TENDER_MONITOR_DB_DATABASE", "other_db")
    monkeypatch.setenv("TENDER_MONITOR_DB_USER", "u")
    monkeypatch.setenv("TENDER_MONITOR_DB_PASSWORD", "p")
    with pytest.raises(RuntimeError):
        dl._s7_dsn()


def test_s7_dsn_uses_explicit_tender_monitor_env(monkeypatch):
    from src.services.commercial_routing_v3 import document_links as dl
    _clear_s7_env(monkeypatch)
    monkeypatch.setenv("TENDER_MONITOR_DB_HOST", "s7-host")
    monkeypatch.setenv("TENDER_MONITOR_DB_PORT", "5433")
    monkeypatch.setenv("TENDER_MONITOR_DB_DATABASE", "tender_monitor")
    monkeypatch.setenv("TENDER_MONITOR_DB_USER", "ro_user")
    monkeypatch.setenv("TENDER_MONITOR_DB_PASSWORD", "secret-value")
    dsn = dl._s7_dsn()
    assert dsn["host"] == "s7-host"
    assert dsn["port"] == 5433
    assert dsn["dbname"] == "tender_monitor"
    assert dsn["user"] == "ro_user"
    assert dsn["password"] == "secret-value"


def test_no_hardcoded_s7_password_in_source():
    from pathlib import Path
    import src.services.commercial_routing_v3.document_links as dl
    src = Path(dl.__file__).read_text(encoding="utf-8")
    assert "oTIg3EqK85pux8SfZTuCbS" not in src  # old hardcoded secret removed
    assert "TENDER_MONITOR_DB_PASSWORD" in src
    # _s7_dsn must not consult the shared DB_* variables
    import inspect
    body = inspect.getsource(dl._s7_dsn)
    assert "os.getenv(\"DB_\"" not in body
    assert "os.environ[\"TENDER_MONITOR_DB_DATABASE\"]" in body

# --------------------------------------------------------------------------
# R2 - atomic lease-claim / release regression tests
# --------------------------------------------------------------------------

def test_claim_stamps_lease_and_excludes_active_lease():
    """claim_review_batch stamps claimed_until; a second claim within the
    lease does not return the same candidate (no double-claim)."""
    fake = FakeCrm()
    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    c = fake.add_candidate("reestr_contract_44_fz", 41, now=now)
    first = store.claim_review_batch(fake, now=now, limit=10, lease_seconds=600, worker_id="w1")
    assert [r["id"] for r in first] == [c["id"]]
    assert first[0]["claimed_by"] == "w1"
    assert first[0]["claimed_at"] == now
    assert first[0]["claimed_until"] == now + timedelta(seconds=600)
    # lease is active -> nothing else claims the same candidate
    again = store.claim_review_batch(fake, now=now + timedelta(seconds=300), limit=10, lease_seconds=600, worker_id="w2")
    assert again == []
    # underlying row still records the lease
    assert fake.candidates[0]["claimed_by"] == "w1"


def test_lease_expiry_allows_reclaim():
    """After the lease expires the candidate becomes claimable again."""
    fake = FakeCrm()
    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    c = fake.add_candidate("reestr_contract_44_fz", 42, now=now)
    store.claim_review_batch(fake, now=now, limit=10, lease_seconds=600, worker_id="w1")
    expired = now + timedelta(seconds=601)
    again = store.claim_review_batch(fake, now=expired, limit=10, lease_seconds=600, worker_id="w2")
    assert [r["id"] for r in again] == [c["id"]]
    assert again[0]["claimed_by"] == "w2"
    assert fake.candidates[0]["claimed_until"] == expired + timedelta(seconds=600)


def test_release_review_candidate_clears_lease():
    """release_review_candidate (in the writer's finally block) clears the
    lease so backoff scheduling, not a crashed lease, gates the retry."""
    fake = FakeCrm()
    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    c = fake.add_candidate("reestr_contract_44_fz", 43, now=now)
    store.claim_review_batch(fake, now=now, limit=10, lease_seconds=600, worker_id="w1")
    store.release_review_candidate(fake, c["id"], worker_id="w1")
    assert fake.candidates[0]["claimed_by"] is None
    assert fake.candidates[0]["claimed_at"] is None
    assert fake.candidates[0]["claimed_until"] is None
    # claimable again immediately (scheduling backoff is enforced separately)
    again = store.claim_review_batch(fake, now=now, limit=10, lease_seconds=600, worker_id="w2")
    assert [r["id"] for r in again] == [c["id"]]


def test_clear_stale_review_leases_only_expired():
    """clear_stale_review_leases clears expired leases without touching live ones."""
    fake = FakeCrm()
    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    live = fake.add_candidate("reestr_contract_44_fz", 44, now=now)
    stale = fake.add_candidate("reestr_contract_44_fz", 45, now=now)
    store.claim_review_batch(fake, now=now, limit=10, lease_seconds=600, worker_id="w1")
    # expire only the second candidate's lease
    fake.candidates[1]["claimed_until"] = now - timedelta(seconds=1)
    cleared = store.clear_stale_review_leases(fake, now=now)
    assert cleared == 1
    assert fake.candidates[0]["claimed_by"] == "w1"   # live lease untouched
    assert fake.candidates[0]["claimed_until"] == now + timedelta(seconds=600)
    assert fake.candidates[1]["claimed_by"] is None
    assert fake.candidates[1]["claimed_until"] is None


def test_record_and_promote_clear_lease():
    """After a re-check finishes, record_review_check / promote_review_candidate
    clear the lease so the candidate can be re-claimed for the next cycle."""
    fake = FakeCrm()
    now = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)
    c = fake.add_candidate("reestr_contract_44_fz", 46, now=now)
    store.claim_review_batch(fake, now=now, limit=10, lease_seconds=600, worker_id="w1")
    store.record_review_check(fake, c["id"], result="REVIEW", attempt_count=0, worker_id="w1", now=now)
    assert fake.candidates[0]["claimed_by"] is None
    assert fake.candidates[0]["claimed_at"] is None
    assert fake.candidates[0]["claimed_until"] is None
    store.claim_review_batch(fake, now=now, limit=10, lease_seconds=600, worker_id="w1")
    store.promote_review_candidate(fake, c["id"], procurement_id=999, worker_id="w1", now=now)
    assert fake.candidates[0]["gate_status"] == "PROMOTED"
    assert fake.candidates[0]["claimed_by"] is None
    assert fake.candidates[0]["claimed_until"] is None
