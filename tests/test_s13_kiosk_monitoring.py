import sys
import unittest
import sqlite3
import tempfile
from unittest.mock import patch
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deploy/s13/kiosk"))
import s13_kiosk_monitoring as monitor
import s13_kiosk_wip92_metrics as metrics
from s13_kiosk_wip92_metrics import _event_kind, _parse_stage_state

TZ=ZoneInfo("Europe/Moscow")

class MonitoringTests(unittest.TestCase):
    def setUp(self):
        self._event_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._event_tmp.cleanup)
        event_patch = patch.object(monitor, "EVENT_DB", str(Path(self._event_tmp.name) / "events.sqlite3"))
        event_patch.start()
        self.addCleanup(event_patch.stop)

    def test_post_baseline_sync_ids_join_without_admission_filter(self):
        from unittest.mock import patch
        baseline = "2026-12-28T21:15:06+03:00"
        with patch.object(metrics, "_psql", return_value=[["489709"], ["489710"]]) as query:
            self.assertEqual(metrics._post_baseline_sync_ids(baseline), {489709, 489710})
            sql = query.call_args.args[1]
            self.assertIn("crm_created_at >", sql)
            self.assertNotIn("admission", sql.lower())
        with patch.object(metrics, "_psql") as query:
            self.assertEqual(metrics._post_baseline_sync_ids(None), set())
            query.assert_not_called()

    def test_accumulated_stage_counts_keep_units_and_do_not_infer_category_or_product(self):
        inv={"crm":{"total":31674},"sources":{
          "admission":[{"state":"ELIGIBLE","unique_crm_ids":31674}],
          "primary_v2":[{"state":"SUCCESS","unique_crm_ids":375}],
          "document_queue":[{"state":"COMPLETED","unique_crm_ids":10690}],
          "parse_results":[{"state":"COMPLETED","unique_crm_ids":10974}],
          "confirmed_category_facts":[{"state":"ALL","unique_crm_ids":524}],
          "category_search_completed":[{"state":"COMPLETED","unique_crm_ids":12}],
          "commercial_projection":[{"state":"CURRENT","unique_crm_ids":44}],
          "normalization":[{"state":"COMPLETED","unique_crm_ids":1078}],
          "canonical_cards":[{"state":"EVIDENCE_FOUND","unique_crm_ids":44}],
        }}
        got=metrics._accumulated_stage_counts(inv)
        self.assertEqual(got,{"sync":31674,"admission":31674,"primary":375,"download":10690,"parse":10974,"category":12,"normalization":1078,"crm":44})
        self.assertEqual(inv["sources"]["confirmed_category_facts"][0]["unique_crm_ids"],524)
        self.assertEqual(inv["sources"]["canonical_cards"][0]["unique_crm_ids"],44)
    def test_kiosk_labels_historical_stages_inactive_and_keeps_download_medals(self):
        template=(Path(__file__).resolve().parents[1] / "deploy/s13/kiosk/s13_kiosk_main.html").read_text()
        metrics_source=(Path(__file__).resolve().parents[1] / "deploy/s13/kiosk/s13_kiosk_wip92_metrics.py").read_text()
        self.assertIn("key==='parse'", template)
        self.assertIn("Остаток: ", template)
        self.assertIn("F(d.incoming_total)+incomingNote", template)
        self.assertIn("key==='primary'?['GOLD','SILVER','BRONZE','WOOD']", template)
        self.assertIn("const doneNote=key==='admission'", template)
        self.assertIn("d.delayed_retries", template)
        self.assertIn("observed=z.monitoring?.observed_at||z.captured_at", template)
        self.assertIn("Суточная производительность · 8 этапов", template)
        self.assertNotIn("Накопительный контур · 8 этапов", template)
        self.assertNotIn(" ? ?????????", template)
        self.assertIn("if stage in ('primary','download'):", metrics_source)

    def test_daily_operations_uses_operation_timestamps_and_law_ids(self):
        crm_rows=[["sync.new","56"],["sync.law.44","46"],["sync.law.223","10"],
                  ["sync.updated","7"],["sync.source_updated","9"],["admission.checked","56"],
                  ["admission.ELIGIBLE","52"],["admission.EXCLUDED","2"],["admission.REJECTED","1"],
                  ["admission.FAILED","1"],["primary.started","54"],["primary.accepted","54"],
                  ["primary.completed","54"],["primary.error","1"],["primary.law.44","31"],
                  ["primary.law.223","23"],["primary.medal.GOLD","1"],["primary.medal.SILVER","29"],
                  ["primary.medal.BRONZE","6"],["primary.medal.WOOD","18"],
                  ["primary.new_without_accepted","3"],["sync.error_jobs","0"]]
        docs_rows=[["created","5"],["completed_ready","2"],["working","2"],["waiting","3"],
                   ["delayed","1"],["errors_today","1"],["errors_prior","46"],
                   ["excluded_today","2"],["completed_id","81001"],["completed_id","81002"]]
        law_rows=[["44","1"],["223","1"]]
        parse_rows=[["incoming_jobs","4","4"],["completed_jobs","2","2"],
                    ["completed_id","81011","81011"],["completed_id","81012","81012"],["working","1","1"],
                    ["ready","2","2"],["delayed","1","1"],["waiting","3","3"],
                    ["backlog","4","4"],["opening_backlog","2","2"],
                    ["failed_terminal_today","0","0"],["failed_prior","1","1"],
                    ["failed_attempt_today","0","0"],["fully_processed_today","1","1"],
                    ["fully_processed_total","3","3"],["primary_completed_total","5","5"],
                    ["ocr_files","7","2"],["additional_files","4","3"],
                    ["unleased_processing","0","0"]]
        parse_law=[["incoming","44","3"],["incoming","223","1"],["primary_pass","44","1"],["primary_pass","223","1"],["completed","44","1"]]
        with patch.object(metrics,"_psql",side_effect=[crm_rows,docs_rows,law_rows,parse_rows,[["TOTAL","",12,4,5,2,3,2,0,0],["NAME","Смета.xlsx",4,2,3,0,1,0,0,0]],[],parse_law]) as query:
            got=metrics._daily_operations()
        self.assertEqual(got["stages"]["sync"]["crm_updates_existing"],7)
        self.assertEqual(got["stages"]["sync"]["source_updates_existing"],9)
        self.assertEqual(got["stages"]["admission"]["errors"],1)
        self.assertEqual(got["stages"]["admission"]["excluded"],3)
        self.assertEqual(got["stages"]["primary"]["law_split"],{"44":31,"223":23,"?":None})
        self.assertEqual(got["stages"]["download"]["law_split"],{"44":1,"223":1,"?":None})
        parse=got["stages"]["parse"]
        self.assertEqual((parse["incoming"],parse["completed"],parse["primary_pass_today"],parse["fully_processed_today"]),(4,2,2,1))
        self.assertEqual((parse["waiting"],parse["working"],parse["backlog"]),(3,1,4))
        self.assertEqual((parse["ocr_files"],parse["additional_files"]),(7,4))
        self.assertEqual(parse["law_split"],{"44":1,"223":1,"?":None})
        self.assertEqual(parse["primary_pass_law_split"],{"44":1,"223":1,"?":None})
        self.assertEqual(parse["incoming_law_split"],{"44":3,"223":1,"?":None})
        self.assertEqual(parse["file_name_effectiveness"]["total"]["documents"],12)
        self.assertEqual(parse["file_name_effectiveness"]["top"][0]["file_name"],"Смета.xlsx")
        file_metric=parse["file_name_effectiveness"]["top"][0]
        self.assertEqual(file_metric["target_ready"],3)
        self.assertEqual(file_metric["container_only"],1)
        self.assertEqual(file_metric["target_ready_percent"],75.0)
        self.assertEqual(file_metric["resolved_percent"],100.0)
        crm_sql=query.call_args_list[0].args[1]
        doc_sql=query.call_args_list[1].args[1]
        law_sql=query.call_args_list[2].args[1]
        parse_sql=query.call_args_list[3].args[1]
        filename_sql=query.call_args_list[4].args[1]
        self.assertIn("crm_updated_at",crm_sql)
        self.assertIn("source_updated_at",crm_sql)
        self.assertIn("primary.law.",crm_sql)
        self.assertIn("completed_at>=s AND completed_at<e",doc_sql)
        self.assertNotIn("parse_handoff",doc_sql)
        self.assertIn("unnest(ARRAY[81001,81002]",law_sql)
        self.assertNotIn("_event_journal",crm_sql+doc_sql)
        self.assertIn("stage5_parse_jobs",parse_sql)
        self.assertIn("stage5_parse_results",parse_sql)
        self.assertIn("status_u='QUEUED'",parse_sql)
        self.assertIn("DISTINCT ON (procurement_id",filename_sql)
        self.assertIn("metadata->>'file_name'",filename_sql)
        parse_law_sql=query.call_args_list[6].args[1]
        self.assertIn("unnest(ARRAY[81011,81012]::bigint[]) x",parse_law_sql)
        self.assertIn("TARGET_READY",filename_sql)
        self.assertIn("CONTAINER_ONLY",filename_sql)
        self.assertIn("NON_TARGET",filename_sql)

    def test_daily_rollover_resets_day_counts_but_keeps_live_queue(self):
        def crm(new):
            return [["sync.new",str(new)],["sync.law.44",str(new)],["admission.checked",str(new)],
                    ["admission.ELIGIBLE",str(new)],["primary.started","0"],["primary.accepted","0"],
                    ["primary.completed","0"],["primary.error","0"],["primary.new_without_accepted","0"],
                    ["sync.error_jobs","0"]]
        day1=[["created","1"],["completed_ready","1"],["working","2"],["waiting","3"],
              ["delayed","1"],["errors_today","0"],["errors_prior","4"],["excluded_today","0"],
              ["completed_id","81001"]]
        day2=[["created","0"],["completed_ready","0"],["working","2"],["waiting","3"],
              ["delayed","1"],["errors_today","0"],["errors_prior","4"],["excluded_today","0"]]
        parse_day1=[["incoming_jobs","1","1"],["completed_jobs","1","1"],["completed_id","81001","81001"],
                    ["working","2","2"],["ready","2","2"],["delayed","1","1"],["waiting","3","3"],
                    ["backlog","5","4"],["opening_backlog","4","3"],["failed_terminal_today","0","0"],
                    ["failed_prior","4","4"],["failed_attempt_today","0","0"],["fully_processed_today","1","1"],
                    ["fully_processed_total","2","2"],["primary_completed_total","2","2"],
                    ["ocr_files","0","0"],["additional_files","0","0"],["unleased_processing","0","0"]]
        parse_day2=[["incoming_jobs","0","0"],["completed_jobs","0","0"],["working","2","2"],
                    ["ready","2","2"],["delayed","1","1"],["waiting","3","3"],["backlog","5","4"],
                    ["opening_backlog","4","3"],["failed_terminal_today","0","0"],["failed_prior","4","4"],
                    ["failed_attempt_today","0","0"],["fully_processed_today","0","0"],
                    ["fully_processed_total","2","2"],["primary_completed_total","2","2"],
                    ["ocr_files","0","0"],["additional_files","0","0"],["unleased_processing","0","0"]]
        parse_law=[["incoming","44","1"],["completed","44","1"]]
        with patch.object(metrics,"_psql",side_effect=[crm(1),day1,[["44","1"]],parse_day1,[],[],parse_law,
                                                        crm(0),day2,parse_day2,[],[],parse_law]) as query:
            first=metrics._daily_operations(datetime(2026,12,29,23,59,tzinfo=TZ))
            second=metrics._daily_operations(datetime(2026,12,30,0,1,tzinfo=TZ))
        self.assertEqual(first["date"],"2026-12-29")
        self.assertEqual(second["date"],"2026-12-30")
        self.assertEqual(first["stages"]["sync"]["incoming"],1)
        self.assertEqual(second["stages"]["sync"]["incoming"],0)
        self.assertEqual(first["stages"]["download"]["completed"],1)
        self.assertEqual(second["stages"]["download"]["completed"],0)
        self.assertEqual((first["stages"]["download"]["working"],first["stages"]["download"]["waiting"]),(2,3))
        self.assertEqual((second["stages"]["download"]["working"],second["stages"]["download"]["waiting"]),(2,3))
        self.assertEqual((first["stages"]["parse"]["completed"],second["stages"]["parse"]["completed"]),(1,0))
        self.assertEqual((first["stages"]["parse"]["waiting"],second["stages"]["parse"]["waiting"]),(3,3))
        sqls=[call.args[1] for call in query.call_args_list]
        self.assertTrue(any("2026-12-29T00:00:00+03:00" in sql and "2026-12-30T00:00:00+03:00" in sql for sql in sqls))
        self.assertTrue(any("2026-12-30T00:00:00+03:00" in sql and "2026-12-31T00:00:00+03:00" in sql for sql in sqls))

    def test_download_only_completion_waits_for_parser(self):
        self.assertEqual(_parse_stage_state("COMPLETED",0,"S13_V2_DOWNLOAD_ONLY",True),"WAITING")
        self.assertEqual(_parse_stage_state("COMPLETED",2,"S13_V2_DOWNLOAD_ONLY",True),"DONE")
        self.assertEqual(_parse_stage_state("COMPLETED",0,"LEGACY",True),"ERROR")
        self.assertEqual(_parse_stage_state("FAILED",0,"S13_V2_DOWNLOAD_ONLY",True),"ERROR")
    def test_workset_merge_includes_new_ids_and_latest_state(self):
        merged=metrics._merge_stage_records([{"id":1,"stages":{"download":"WAITING"}},{"id":2,"stages":{"download":"DONE"}}],[{"id":1,"stages":{"download":"DONE"}},{"id":3,"stages":{"download":"WAITING"}}])
        self.assertEqual({x["id"]:x["stages"]["download"] for x in merged},{1:"DONE",2:"DONE",3:"WAITING"})

    def test_all_eight_stages_have_a_monitoring_classification(self):
        self.assertEqual(set(monitor.STAGES),set(("sync","admission","primary","download","parse","category","normalization","crm")))
        self.assertEqual(set(monitor.UNQUEUED),{"parse","crm"})

    def test_stage5_monitoring_counts_waiting_ids_without_double_counting(self):
        rows=[["working","1","1"],["unleased_processing","0","0"],["ready","2","2"],
              ["delayed_retry","2","2"],["waiting","3","3"],["failed","1","1"],["active_total","5","4"],["active_ids","0","4"]]
        with tempfile.TemporaryDirectory() as td, patch.object(monitor,"EVENT_DB",str(Path(td)/"events.sqlite3")), patch.object(monitor,"_rows",return_value=rows) as query:
            payload=monitor.discover_and_poll()["stages"]["parse"]
        self.assertTrue(payload["available"])
        self.assertEqual(payload["waiting"],3)
        self.assertEqual(payload["ready_waiting"]+payload["delayed_retries"],4)
        self.assertEqual(payload["unique_crm_ids"],4)
        self.assertTrue(any("stage5_parse_jobs" in call.args[1] for call in query.call_args_list))

    def test_opening_balance_is_frozen_per_stage_and_per_msk_day(self):
        with tempfile.TemporaryDirectory() as td, patch.object(monitor, "EVENT_DB", str(Path(td)/"events.sqlite3")):
            first = {"stages": {
                "sync": {"available": True, "signal_supported": True, "remaining": 600, "source": "sync", "observed_at": "t1"},
                "admission": {"available": True, "signal_supported": True, "remaining": 20, "source": "admission", "observed_at": "t1"},
                "parse": {"available": True, "signal_supported": True, "remaining": 7, "source": "stage5", "observed_at": "t1"},
                "category": {"available": True, "signal_supported": False, "remaining": None},
            }}
            opening1 = monitor.freeze_daily_opening_balances(first, "2027-01-02")
            later = {"stages": {"sync": {"available": True, "signal_supported": True, "remaining": 620, "source": "sync", "observed_at": "t2"},
                                "parse": {"available": True, "signal_supported": True, "remaining": 3, "source": "stage5", "observed_at": "t2"}}}
            opening2 = monitor.freeze_daily_opening_balances(later, "2027-01-02")
            next_day = monitor.freeze_daily_opening_balances(later, "2027-01-03")
            self.assertEqual(opening1["sync"], 600)
            self.assertEqual(opening2["sync"], 600)
            self.assertEqual(opening2["parse"], 7)
            self.assertIsNone(opening1["category"])
            self.assertEqual(next_day["sync"], 620)
            self.assertEqual(next_day["parse"], 3)
            self.assertIsNone(next_day["category"])

    def test_opening_balance_corrects_later_freeze_to_earliest_saved_poll(self):
        day = "2027-01-02"
        with sqlite3.connect(monitor.EVENT_DB) as db:
            monitor._init(db)
            db.execute(
                "INSERT INTO kiosk_stage_poll(stage,observed_at,active,payload) VALUES(?,?,?,?)",
                ("parse", "2027-01-02T10:00:00+03:00", 1,
                 '{"available":true,"signal_supported":true,"remaining":595,"source":"stage5_parse_jobs"}'),
            )
            db.execute(
                "INSERT INTO kiosk_monitor_meta(key,value) VALUES(?,?)",
                (monitor._opening_balance_key(day, "parse"),
                 '{"count":593,"captured_at":"2027-01-02T10:55:16+03:00","source":"stage5_parse_jobs"}'),
            )
        current = {"stages": {"parse": {"available": True, "signal_supported": True,
                                          "remaining": 593, "source": "stage5_parse_jobs"}}}
        opening = monitor.freeze_daily_opening_balances(current, day)
        self.assertEqual(opening["parse"], 595)
        with sqlite3.connect(monitor.EVENT_DB) as db:
            saved = db.execute("SELECT value FROM kiosk_monitor_meta WHERE key=?",
                               (monitor._opening_balance_key(day, "parse"),)).fetchone()[0]
        self.assertIn('"count":595', saved)

    def test_immediate_refresh_ignores_schedule_and_does_not_mark_slot(self):
        class FakeMetrics:
            def collect_metrics(self, force=False):
                self.assert_forced = force
                return {"captured_at": "2027-01-02T00:01:00+03:00", "stages": {}}
        fake = FakeMetrics()
        discovery = {"stages": {name: {"available": True, "signal_supported": True, "remaining": 0,
                                              "statuses": [], "observed_at": "2027-01-02T00:01:00+03:00"}
                                     for name in ("sync", "admission", "primary", "download", "parse")}}
        with tempfile.TemporaryDirectory() as td, patch.object(monitor, "SNAPSHOT_FILE", str(Path(td)/"snapshot.json")), \
             patch.object(monitor, "EVENT_DB", str(Path(td)/"events.sqlite3")), \
             patch.object(monitor, "discover_and_poll", return_value=discovery), \
             patch.object(monitor, "_slot_seen") as slot_seen:
            result = monitor.run_immediate_refresh(fake, reason="service_start")
            saved = monitor.load_last_snapshot()
        self.assertTrue(fake.assert_forced)
        self.assertEqual(result["kind"], "immediate_full")
        self.assertEqual(saved["monitoring"]["refresh_trigger"], "service_start")
        slot_seen.assert_not_called()

    def test_resume_gap_detector_ignores_normal_poll_and_detects_suspend(self):
        self.assertFalse(monitor.resume_gap_detected(1000, 1000, 1020, 1020))
        self.assertTrue(monitor.resume_gap_detected(1000, 1000, 5000, 1040, threshold=60))

    def test_base_schedule_counts(self):
        weekday=[datetime(2026,12,16,h,m,tzinfo=TZ) for h in range(24) for m in (0,15,30,45) if monitor.is_base_snapshot_time(datetime(2026,12,16,h,m,tzinfo=TZ))]
        weekend=[datetime(2026,12,19,h,m,tzinfo=TZ) for h in range(24) for m in (0,15,30,45) if monitor.is_base_snapshot_time(datetime(2026,12,19,h,m,tzinfo=TZ))]
        self.assertEqual(len(weekday),12)
        self.assertEqual(len(weekend),9)
        self.assertFalse(monitor.in_monitor_window(datetime(2026,12,16,23,0,tzinfo=TZ)))
        self.assertTrue(monitor.in_monitor_window(datetime(2026,12,16,22,45,tzinfo=TZ)))
        self.assertTrue(monitor.is_base_snapshot_time(datetime(2026,12,16,0,0,tzinfo=TZ)))
        self.assertTrue(monitor.is_base_snapshot_time(datetime(2026,12,19,0,0,tzinfo=TZ)))
    def test_base_schedule_includes_evening_full_snapshots(self):
        for hour in (16,18,20,22):
            self.assertTrue(monitor.is_base_snapshot_time(datetime(2026,12,16,hour,0,tzinfo=TZ)))
            self.assertTrue(monitor.is_base_snapshot_time(datetime(2026,12,19,hour,0,tzinfo=TZ)))

    def test_workset_refresh_rechecks_selector_and_preserves_saved_members(self):
        old={"available":True,"member_ids":[101]}
        record={"id":101,"law":"LAW44","stages":{"sync":"PRESENT","admission":"DONE","primary":"DONE","download":"WAITING"}}
        with patch.object(metrics,"_pipeline_records",return_value=([record],{},1)) as pipeline, \
             patch.object(metrics,"_summarize_pipeline",return_value={"sync":{"passed":1}}), \
             patch.object(metrics,"_event_journal",return_value=({"stages":{"sync":{"arrived_today":0}}},None)):
            refreshed=metrics.refresh_stage_worksets(old)
        pipeline.assert_called_once_with(existing_ids=[101],include_selector=True)
        self.assertEqual(refreshed["member_ids"],[101])
        self.assertTrue(refreshed["available"])

    def test_stage_freshness_projects_refreshed_workset_as_one_snapshot(self):
        class FakeMetrics:
            def refresh_stage_worksets(self, _old):
                return {"available":True,"refresh_available":True,"events":{"primary":{"arrived_today":1}},
                        "stages":{"sync":{"passed":8},"admission":{"passed":7},
                                  "primary":{"passed":6,"accepted_results":6,"medals":{"GOLD":2}},
                                  "download":{"passed":5}}}
        data={"stage_worksets":{"available":True},"primary":{},"events":{"pipeline":{}},"stages":{}}
        result=monitor.stage_freshness(data,{"stages":{}},FakeMetrics())
        self.assertEqual(result["stage_accumulated"],{"sync":8,"admission":7,"primary":6,"download":5})
        self.assertEqual(result["primary"]["medals"],{"GOLD":2})
        self.assertEqual(result["events"]["pipeline"]["stages"],{"primary":{"arrived_today":1}})

    def test_daily_incoming_volume_is_frozen_opening_balance_plus_new_arrivals(self):
        stages = list(monitor.STAGES)
        class FakeMetrics:
            def __init__(self):
                self.calls = 0
            def refresh_daily_operations(self):
                self.calls += 1
                if self.calls == 1:
                    values = {name: {"incoming": 20 + i} for i, name in enumerate(stages)}
                else:
                    values = {name: {"incoming": 0} for name in stages}
                    values[stages[0]] = {"incoming": None}
                return {"available": True, "date": "2027-01-02", "stages": values}

        metrics_snapshot = FakeMetrics()
        first_discovery = {"stages": {
            name: {"available": True, "signal_supported": True, "remaining": 100 + i,
                   "observed_at": "2027-01-02T00:01:00+03:00", "source": "test"}
            for i, name in enumerate(stages)
        }}
        data = {}
        first = monitor.stage_freshness(data, first_discovery, metrics_snapshot)
        for i, name in enumerate(stages):
            daily = first["daily_operations"]["stages"][name]
            self.assertEqual(daily["incoming_total"], 120 + 2 * i)

        later_discovery = {"stages": {
            name: {"available": True, "signal_supported": True, "remaining": 70 + i,
                   "observed_at": "2027-01-02T12:00:00+03:00", "source": "test"}
            for i, name in enumerate(stages)
        }}
        second = monitor.stage_freshness(first, later_discovery, metrics_snapshot)
        for i, name in enumerate(stages):
            daily = second["daily_operations"]["stages"][name]
            self.assertEqual(daily["opening_balance"], 100 + i)
            if i == 0:
                self.assertIsNone(daily["incoming_total"])
            else:
                self.assertEqual(daily["incoming"], 0)
                self.assertEqual(daily["incoming_total"], 100 + i)

    def test_stage_freshness_refreshes_daily_operations_on_intermediate_poll(self):
        class FakeMetrics:
            def refresh_daily_operations(self):
                return {"available": True, "date": "2026-12-29", "stages": {"sync": {"incoming": 56}}}

            def refresh_stage_worksets(self, old):
                return {**old, "refresh_available": False}

        data = {
            "daily_operations": {"date": "2026-12-28", "stages": {}},
            "stage_worksets": {"available": True},
            "primary": {},
            "events": {},
            "stages": {},
        }
        result = monitor.stage_freshness(data, {"stages": {}}, FakeMetrics())
        self.assertEqual(result["daily_operations"]["date"], "2026-12-29")
        self.assertEqual(result["daily_operations"]["stages"]["sync"]["incoming"], 56)

    def test_stage_freshness_exposes_refresh_failure_without_replacing_with_old_snapshot(self):
        class FakeMetrics:
            def refresh_stage_worksets(self, old):
                return {**old,"refresh_available":False,"refresh_error":"RuntimeError"}
        old={"available":True,"member_ids":[7]}
        data={"stage_worksets":old,"primary":{},"events":{},"stages":{}}
        result=monitor.stage_freshness(data,{"stages":{}},FakeMetrics())
        self.assertFalse(result["stage_worksets"]["refresh_available"])
        self.assertEqual(result["stage_worksets"]["refresh_error"],"RuntimeError")
        self.assertEqual(result["stage_worksets"]["member_ids"],[7])

    def test_kiosk_renders_per_stage_freshness_from_saved_analytics(self):
        html=(Path(__file__).resolve().parents[1] / "deploy/s13/kiosk/s13_kiosk_main.html").read_text(encoding="utf-8")
        metrics_source=(Path(__file__).resolve().parents[1] / "deploy/s13/kiosk/s13_kiosk_wip92_metrics.py").read_text(encoding="utf-8")
        self.assertIn("z.monitoring?.stages", html)
        self.assertIn("freshness:z.monitoring?.stages", html)
        self.assertIn("cohortDate", html)
        self.assertIn("dailyOperations:z.daily_operations?.stages||{}", html)
        self.assertIn("Суточная производительность · 8 этапов", html)
        self.assertIn("source_updates_existing", html)
        self.assertIn("pipeline_generation", metrics_source)
        self.assertIn("S13_V2_DOWNLOAD_ONLY", metrics_source)
        self.assertNotIn("stageRows[4]", html)
        self.assertIn("freshness:z.monitoring?.stages", html)

    def test_analytics_timer_keeps_full_snapshot_slots_and_15m_discovery(self):
        unit=(Path(__file__).resolve().parents[1] / "deploy/s13/kiosk/s13-kiosk-analytics-refresh.timer").read_text(encoding="utf-8")
        self.assertIn("OnCalendar=Mon..Fri *-*-* 07..22:00/15", unit)
        self.assertIn("OnCalendar=Sat,Sun *-*-* 10..22:00/15", unit)
        self.assertIn("OnCalendar=*-*-* 00:00:00", unit)
        self.assertIn("Persistent=false", unit)
        self.assertIn("WakeSystem=false", unit)

    def test_scoped_journal_records_not_received_to_done_once(self):
        with tempfile.TemporaryDirectory() as td:
            original=metrics.EVENT_DB
            metrics.EVENT_DB=str(Path(td)/"events.sqlite3")
            try:
                baseline=[{"id":101,"law":"44-??","stages":{"parse":"NOT_RECEIVED"}}]
                first,_=metrics._event_journal(baseline,"workset")
                second,_=metrics._event_journal(baseline,"workset")
                done=[{"id":101,"law":"44-??","stages":{"parse":"DONE"}}]
                metrics._event_journal(done,"workset")
                metrics._event_journal(done,"workset")
                with sqlite3.connect(metrics.EVENT_DB) as db:
                    kinds=db.execute("SELECT kind,count(DISTINCT procurement_id) FROM stage_event_scoped WHERE scope=? GROUP BY kind",("workset",)).fetchall()
                    snapshots=db.execute("SELECT count(*),count(DISTINCT cohort_id) FROM stage_observation_snapshot WHERE scope=?",("workset",)).fetchone()
                    members=db.execute("SELECT count(*) FROM stage_observation_member").fetchone()[0]
                self.assertEqual({k:v for k,v in kinds},{"ARRIVAL_OBSERVED":1,"COMPLETION_OBSERVED":1})
                self.assertNotEqual(first["observation_id"],second["observation_id"])
                self.assertEqual(snapshots,(4,1))
                self.assertEqual(members,4)
                self.assertEqual(second["stage_counts"],{"parse":{"NOT_RECEIVED":1}})
            finally:
                metrics.EVENT_DB=original

    def test_classifier_change_rebases_without_fabricated_transition(self):
        with tempfile.TemporaryDirectory() as td:
            original=metrics.EVENT_DB
            metrics.EVENT_DB=str(Path(td)/"events.sqlite3")
            try:
                before=[{"id":202,"law":"223-??","stages":{"category":"WAITING"}}]
                metrics._event_journal(before,"workset")
                with sqlite3.connect(metrics.EVENT_DB) as db:
                    db.execute("UPDATE stage_classifier_baseline SET version='old-classifier' WHERE scope='workset'")
                changed=[{"id":202,"law":"223-??","stages":{"category":"DONE"}}]
                rebased,_=metrics._event_journal(changed,"workset")
                with sqlite3.connect(metrics.EVENT_DB) as db:
                    count=db.execute("SELECT count(*) FROM stage_event_scoped WHERE scope='workset'").fetchone()[0]
                self.assertEqual(count,0)
                self.assertEqual(rebased["stages"]["category"],{"arrived_today":0,"completed_today":0})
                running=[{"id":202,"law":"223-??","stages":{"category":"WAITING"}}]
                metrics._event_journal(running,"workset")
                with sqlite3.connect(metrics.EVENT_DB) as db:
                    kinds={x[0]:x[1] for x in db.execute("SELECT kind,count(*) FROM stage_event_scoped WHERE scope='workset' GROUP BY kind")}
                self.assertEqual(kinds,{"ARRIVAL_OBSERVED":1})
            finally:
                metrics.EVENT_DB=original

    def test_arrival_and_completion_are_independent(self):
        self.assertEqual(_event_kind("NOT_RECEIVED","DONE"),(True,True))
        self.assertEqual(_event_kind("NOT_RECEIVED","WAITING"),(True,False))
        self.assertEqual(_event_kind("RUNNING","DONE"),(False,True))
        self.assertEqual(_event_kind("DONE","DONE"),(False,False))
        self.assertEqual(_event_kind("DONE","WAITING"),(True,False))
        self.assertEqual(_event_kind("SUCCESS","COMPLETED"),(False,False))

    def test_full_snapshot_download_reuses_distinct_active_id_total(self):
        with tempfile.TemporaryDirectory() as td:
            original=monitor.EVENT_DB
            monitor.EVENT_DB=str(Path(td)/"polls.sqlite3")
            try:
                def fake_rows(_db, sql, _timeout=8):
                    if "date_trunc" in sql: return [["created","3","2"],["completed","2","1"]]
                    if "GROUP BY pipeline_generation" in sql: return [["S13_V2_DOWNLOAD_ONLY","COMPLETED","2","2"]]
                    if "SELECT 'working',count(*)" in sql:
                        return [["working","1","1"],["unleased","0","0"],["ready","1","1"],["delayed_retry","0","0"],["failed","0","0"]]
                    if "SELECT DISTINCT procurement_id" in sql: return [["101"],["102"]]
                    if "SELECT procurement_id,upper(status)" in sql: return [["101","PROCESSING","true","true"],["101","PENDING","true","false"]]
                    if "SELECT procurement_id,coalesce(normalized_result" in sql: return [["101","GOLD"]]
                    if "SELECT l.procurement_id FROM latest" in sql: return [["101"]]
                    return []
                full={"documents_global":{"__ACTIVE_TOTAL__":{"jobs":2,"procurements":1},"PENDING":{"jobs":1,"procurements":1},"RUNNING":{"jobs":1,"procurements":1}}}
                with patch.object(monitor,"_rows",side_effect=fake_rows):
                    result=monitor.discover_and_poll(full)
                self.assertEqual(result["stages"]["download"]["queue_jobs"],2)
                self.assertEqual(result["stages"]["download"]["unique_crm_ids"],1)
                self.assertEqual(result["stages"]["download"]["today"]["created"],{"jobs":3,"procurements":2})
                self.assertEqual(result["stages"]["download"]["by_generation"]["S13_V2_DOWNLOAD_ONLY"]["COMPLETED"]["jobs"],2)
            finally:
                monitor.EVENT_DB=original

if __name__=="__main__": unittest.main()
