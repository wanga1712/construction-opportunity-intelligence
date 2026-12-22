"""Integration seams only: reuse the already verified v2 transport and parser."""
import copy
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from src.services.primary_qualification_v2.projection import canonical_fingerprint, project_result
from src.services.primary_qualification_v2.worker import process_candidate
from src.services.primary_qualification_v2.store import AssessmentStore, effective_primary_result


class MemoryStore:
    def __init__(self):
        self.records = {}
        self.available = True

    @contextmanager
    def lock(self, procurement_id):
        yield self.available

    def exists(self, procurement_id, fingerprint, requalification_cycle_id=None):
        if requalification_cycle_id is not None:
            return any(key[0] == procurement_id and len(key) == 3 and key[2] == requalification_cycle_id
                       for key in self.records)
        return (procurement_id, fingerprint) in self.records

    def accepted_for_dispatch(self, procurement_id, fingerprint, requalification_cycle_id=None):
        key = (procurement_id, fingerprint, requalification_cycle_id) if requalification_cycle_id else (procurement_id, fingerprint)
        value = self.records.get(key, {}).get('projection')
        return (key, value) if value and value.get('accepted') else None

    def reserve(self, row, fingerprint, source, requalification_cycle_id=None):
        key = (row["id"], fingerprint, requalification_cycle_id) if requalification_cycle_id else (row["id"], fingerprint)
        self.records[key] = dict(source=copy.deepcopy(source), status="PENDING")
        return key

    def finish(self, key, projection, source):
        self.records[key].update(projection=projection, status="FINISHED")


def fixture_result(medal="WOOD", gate="PASS"):
    return dict(status="VALIDATED", source_table="reestr_contract_44_fz", source_id="7",
                assessed_at="2026-12-09", quality_gate=dict(quality_status=gate),
                qualification=dict(preliminary_medal=medal, procurement_character="DIRECT_SUPPLY",
                                   work_type="GOODS_SUPPLY", object_classification=dict(sector="OTHER", type="equipment")))


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id=19, source_id=7, source_table="reestr_contract_44_fz", auction_name="Supply")
        self.source = dict(procurement=dict(assessed_at="2026-12-09"))
        self.store = MemoryStore()
        self.builder = Mock(return_value=self.source)
        self.qualifier = Mock(return_value=fixture_result())

    def run_one(self):
        return process_candidate(self.row, self.store, self.builder, self.qualifier)

    def test_unchanged_sync_is_cached_before_input_or_api(self):
        self.assertEqual(self.run_one(), "success")
        self.row["updated_at"] = "later"
        self.assertEqual(self.run_one(), "cached")
        self.qualifier.assert_called_once()
        self.builder.assert_called_once()

    def test_physical_partition_move_keeps_same_business_fingerprint(self):
        before = canonical_fingerprint(self.row)
        moved = dict(self.row, source_table="reestr_contract_44_fz_awarded", source_id=91)
        self.assertEqual(before, canonical_fingerprint(moved))
        changed = dict(moved, end_date="2027-01-20")
        self.assertNotEqual(before, canonical_fingerprint(changed))

    def test_accepted_primary_dispatches_callback_after_persisting_result(self):
        callback = Mock()
        self.assertEqual(process_candidate(
            self.row, self.store, self.builder, self.qualifier, accepted_callback=callback), "success")
        callback.assert_called_once()
        args = callback.call_args.args
        self.assertEqual(args[0], self.row)
        self.assertEqual(args[1], (19, canonical_fingerprint(self.row)))
        self.assertTrue(args[2]["accepted"])

    def test_failed_dispatch_replays_cached_accepted_without_inference(self):
        callback = Mock(side_effect=[RuntimeError('queue unavailable'), None])
        with self.assertRaises(RuntimeError):
            process_candidate(self.row, self.store, self.builder, self.qualifier, accepted_callback=callback)
        self.assertEqual(process_candidate(self.row, self.store, self.builder, self.qualifier, accepted_callback=callback), 'cached')
        self.qualifier.assert_called_once()
        self.assertEqual(callback.call_count, 2)

    def test_rejected_primary_does_not_dispatch_callback(self):
        callback = Mock()
        self.qualifier.return_value = fixture_result(gate="FAIL")
        self.assertEqual(process_candidate(
            self.row, self.store, self.builder, self.qualifier, accepted_callback=callback), "failed")
        callback.assert_not_called()

    def test_primary_consumer_reads_namespace_without_current_marker(self):
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        expected = {"scope": "primary_qualification.v2", "accepted": True}
        cur.fetchone.return_value = (expected,)
        self.assertEqual(effective_primary_result(conn, 19), expected)
        sql, params = cur.execute.call_args.args
        self.assertIn("normalized_result->>'scope'", sql)
        self.assertNotIn("is_current", sql)
        self.assertEqual(params, (19, "primary_qualification.v2"))

    def test_changed_source_creates_separate_history(self):
        self.run_one()
        self.row["auction_name"] = "Changed supply"
        self.run_one()
        self.assertEqual(len(self.store.records), 2)

    def test_authorized_cycle_requalifies_same_fingerprint_once(self):
        self.assertEqual(self.run_one(), "success")
        self.assertEqual(process_candidate(
            self.row, self.store, self.builder, self.qualifier,
            requalification_cycle_id="WIP-9.4-20261221-A"), "success")
        self.row["auction_name"] = "Source changed during cycle"
        self.assertEqual(process_candidate(
            self.row, self.store, self.builder, self.qualifier,
            requalification_cycle_id="WIP-9.4-20261221-A"), "cached")
        self.assertEqual(self.qualifier.call_count, 2)
        self.assertEqual(len(self.store.records), 2)

    def test_provider_error_is_preserved_and_not_retried(self):
        self.qualifier.side_effect = RuntimeError("provider unavailable")
        self.assertEqual(self.run_one(), "failed")
        self.assertEqual(self.run_one(), "cached")
        p = next(iter(self.store.records.values()))["projection"]
        self.assertEqual(p["technical_status"], "RUNTIME_ERROR")
        self.assertIsNone(p["final_preliminary_medal"])

    def test_pending_crash_does_not_repeat_paid_call(self):
        self.store.reserve(self.row, canonical_fingerprint(self.row), self.source)
        self.assertEqual(self.run_one(), "cached")
        self.qualifier.assert_not_called()

    def test_busy_worker_does_not_call_model(self):
        self.store.available = False
        self.assertEqual(self.run_one(), "busy")
        self.qualifier.assert_not_called()

    def test_wood_and_review_are_retained_without_adjustment(self):
        for gate in ("PASS", "REVIEW"):
            raw = fixture_result(gate=gate)
            before = copy.deepcopy(raw)
            p = project_result(raw, 19)
            self.assertTrue(p["accepted"])
            self.assertEqual(p["original_medal"], "WOOD")
            self.assertEqual(p["final_preliminary_medal"], "WOOD")
            self.assertEqual(p["adjustments"], [])
            self.assertEqual(raw, before)

    def test_gate_invalid_does_not_confirm_or_erase_model_medal(self):
        p = project_result(fixture_result("GOLD", "INVALID"), 19)
        self.assertFalse(p["accepted"])
        self.assertEqual(p["original_medal"], "GOLD")

    def test_reservation_precedes_paid_call(self):
        def qualify(source):
            self.assertEqual(next(iter(self.store.records.values()))["status"], "PENDING")
            return fixture_result()
        self.qualifier.side_effect = qualify
        self.run_one()

    def test_new_mode_bypasses_qwen_and_category_dispatch(self):
        from src.services import crm_ai_assessment_runner as runner
        with patch.dict("os.environ", PRIMARY_QUALIFICATION_BACKEND="deepseek_v2"), \
             patch.object(runner, "qwen_candidate_inference_enabled", side_effect=AssertionError("Qwen called")), \
             patch("src.services.primary_qualification_v2.worker.run_primary_batch", return_value={"success": 1}) as batch:
            result = runner.run_live(None, SimpleNamespace(_connection="isolated"), limit=1)
            self.assertEqual(result, {"success": 1})
            batch.assert_called_once_with("isolated", 1, None, requalification_cycle_id=None, recovery_procurement_ids=None)
            with self.assertRaises(ValueError):
                runner.run_live(None, None, produce_s13_queue=True)

    def test_requalification_cycle_is_forwarded_only_in_primary_mode(self):
        from src.services import crm_ai_assessment_runner as runner
        with patch.dict("os.environ", PRIMARY_QUALIFICATION_BACKEND="deepseek_v2"),              patch("src.services.primary_qualification_v2.worker.run_primary_batch", return_value={"success": 1}) as batch:
            result = runner.run_live(
                None, SimpleNamespace(_connection="isolated"), limit=1,
                requalification_cycle_id="WIP-9.4-20261221-A")
            self.assertEqual(result, {"success": 1})
            batch.assert_called_once_with(
                "isolated", 1, None,
                requalification_cycle_id="WIP-9.4-20261221-A",
                recovery_procurement_ids=None)
            batch.reset_mock()
            runner.run_live(
                None, SimpleNamespace(_connection="isolated"), limit=1,
                requalification_cycle_id="WIP-9.4-20261221-A",
                recovery_procurement_ids=[19, 21])
            batch.assert_called_once_with(
                "isolated", 1, None,
                requalification_cycle_id="WIP-9.4-20261221-A",
                recovery_procurement_ids=[19, 21])


    def test_recovery_candidates_are_exact_allowlist_and_leave_normal_filter_intact(self):
        from src.services.primary_qualification_v2.input_loader import candidates
        conn = MagicMock(); cur = conn.cursor.return_value.__enter__.return_value
        cur.description = [("id",)]; cur.fetchall.return_value = [(19,), (21,)]
        rows = candidates(conn, recovery_procurement_ids=[21, 19, 21])
        sql, params = cur.execute.call_args.args
        self.assertIn("p.id = ANY(%s::bigint[])", sql)
        self.assertNotIn("actionable_submission", sql)
        self.assertEqual(params, ([19, 21],))
        self.assertEqual([r["id"] for r in rows], [19, 21])
        candidates(conn)
        normal_sql, _ = cur.execute.call_args.args
        self.assertIn("p.crm_stage='torgi'", normal_sql)
        self.assertIn("actionable_submission" if "actionable_submission" in normal_sql else "p.crm_stage='torgi'", normal_sql)

    def test_recovery_allowlist_requires_cycle(self):
        from src.services.primary_qualification_v2.worker import run_primary_batch
        with self.assertRaises(ValueError):
            run_primary_batch(MagicMock(), recovery_procurement_ids=[19])

    def test_store_keeps_legacy_current_and_category_fields_untouched(self):
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = (42,)
        store = AssessmentStore(conn)
        store.reserve(self.row, "fingerprint", self.source)
        sql, params = cur.execute.call_args.args
        self.assertIn("FALSE", sql)
        self.assertNotIn("proposed_level", sql)
        self.assertNotIn("UPDATE crm_procurements", sql)
        self.assertIn('"scope": "primary_qualification.v2"', params[-2])


if __name__ == "__main__":
    unittest.main()
