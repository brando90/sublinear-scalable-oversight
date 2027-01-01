"""Synthetic checks and a read-only integration check of the published receipts."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

import analyze as audit


def attempt(ms=3, status=0, fingerprint="a"):
    return audit.Attempt(ms, status, fingerprint * 64)


def timers(ms=3):
    return {phase: attempt(ms) for phase in audit.PHASES}


def fixture_task(ms, certified=True, intact="clear"):
    return dict(old={("point", "probe"): attempt(ms)}, new=timers(),
                a=(certified, intact), b=(certified, intact))


def fixture_groups():
    return {
        (group, *phase): (20, 2 if (group, *phase) != ("Mathlib", "universal", "replay") else 1)
        for group in audit.IMPORTS for phase in audit.PHASES
    }


class ClassificationTests(unittest.TestCase):
    def test_duplicate_join_refused(self):
        row = dict(id="verina_basic_1")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit.keyed([row, row])

    def test_invalid_join_key_refused(self):
        with self.assertRaisesRegex(ValueError, "Unexpected task identifier"):
            audit.keyed([dict(id="../run")])

    def test_both_probe_fingerprints_checked(self):
        old, new = timers(), timers()
        self.assertEqual(audit.compare_probes(old, new), "identical")
        for side in ("point", "universal"):
            changed = dict(new)
            changed[side, "probe"] = attempt(fingerprint="b")
            self.assertEqual(audit.compare_probes(old, changed), "changed")
        new["point", "replay"] = attempt(fingerprint="b")
        self.assertEqual(audit.compare_probes(old, new), "identical")

    def test_extraction_is_incomparable_not_hash_mismatch(self):
        self.assertEqual(audit.compare_probes({}, timers()), "no_first_source")
        self.assertEqual(audit.first_reason(False, True, {}), "extraction")

    def test_timeout_spend_not_completion(self):
        task = fixture_task(0)
        task["old"] = {("point", "probe"): attempt(90_212, 124),
                       ("universal", "replay"): attempt(400)}
        summary = audit.work_summary([task], "old")
        self.assertEqual(summary["probe"], dict(attempts=1, work_ms=90_212, timeouts=1,
                                                timeout_work_ms=90_212))
        self.assertEqual(summary["replay"]["timeout_work_ms"], 0)
        self.assertEqual(audit.first_reason(False, False, task["old"]), "timeout")

    def test_reason_when_no_timeout_or_extraction(self):
        self.assertEqual(audit.first_reason(False, False, timers()), "missing_proof")
        self.assertEqual(audit.first_reason(False, True, timers()), "proof_obligation")
        self.assertEqual(audit.first_reason(True, True, timers()), "hit")

    def test_certificate_needs_two_clean_replays(self):
        row = dict(outcome=dict(certified=True, flag=False, reject=True))
        table = dict(certified="True", flag="False", reject="True", abstain="False")
        self.assertEqual(audit.decisions(row, table, timers()), (True, "clear"))
        incomplete = timers()
        del incomplete["universal", "replay"]
        with self.assertRaisesRegex(ValueError, "no clean replay"):
            audit.decisions(row, table, incomplete)

    def test_disagreeing_abstention_rejected(self):
        row = dict(outcome=dict(certified=False, flag=False, reject=False))
        table = dict(certified="False", flag="False", reject="False", abstain="False")
        with self.assertRaisesRegex(ValueError, "Abstention disagrees"):
            audit.decisions(row, table, timers())


class TimingTests(unittest.TestCase):
    def test_first_pass_does_not_serialize_workers(self):
        tasks = [fixture_task(v) for v in (41, 31, 21, 11)]
        # The fourth dispatch can follow the fastest earlier task. Three
        # workers can fit 100ms of credited work in a 45ms wall interval.
        broad = audit.first_windows(tasks, 45, 3, tighten=False)
        self.assertEqual(broad, [(40, 46), (30, 46), (20, 46), (16, 46)])
        self.assertEqual(audit.first_windows(tasks, 45, 3), broad)
        with self.assertRaisesRegex(ValueError, "Impossible total worker time"):
            audit.first_windows(tasks, 28, 3)

    def test_slack_upper_is_attainable_in_small_serial_example(self):
        tasks = [fixture_task(11), fixture_task(11), fixture_task(11)]
        self.assertEqual(audit.first_windows(tasks, 30, 1), [(10, 11), (20, 21), (30, 31)])
        self.assertEqual(audit.first_windows(tasks, 30, 1, tighten=False)[0], (10, 31))

    def test_group_membership_forced_by_timing_and_missing_receipt(self):
        tasks = [fixture_task(8) for _ in range(4)]
        groups = fixture_groups()
        tasks[1]["new"]["point", "probe"] = attempt(30)
        groups["Mathlib", "point", "probe"] = (40, 2)
        del tasks[3]["new"]["universal", "replay"]
        options = audit.group_options(tasks, groups)
        self.assertEqual(options, [{"Lean"}, {"Mathlib"}, {"Lean"}, {"Mathlib"}])

    def test_multiple_feasible_groups_are_retained(self):
        tasks = [fixture_task(8) for _ in range(4)]
        del tasks[3]["new"]["universal", "replay"]
        choices = audit.group_options(tasks, fixture_groups())
        self.assertEqual(choices, [set(audit.IMPORTS)] * 3 + [{"Mathlib"}])

    def test_replay_proof_completion_precedes_batch_release(self):
        tasks = [fixture_task(8) for _ in range(4)]
        tasks[3]["b"] = (False, "abstain")
        del tasks[3]["new"]["universal", "replay"]
        options = [{"Lean"}, {"Mathlib"}, {"Lean"}, {"Mathlib"}]
        decisions = audit.replay_windows(tasks, fixture_groups(), options, 168)
        self.assertEqual(decisions[0]["Lean"], dict(available=(76, 93), verified=(59, 91)))
        self.assertEqual(decisions[2]["Lean"], dict(available=(76, 93), verified=(61, 93)))
        self.assertEqual(decisions[1]["Mathlib"]["available"], (152, 169))
        self.assertIsNone(decisions[3]["Mathlib"]["verified"])

    def test_group_capacity_bounds_match_exhaustive_synthetic_assignments(self):
        values = [
            {"Lean": (1, 1), "Mathlib": (0, 0)},
            {"Lean": (1, 1), "Mathlib": (0, 1)},
            {"Lean": (0, 0), "Mathlib": (1, 1)},
            {"Mathlib": (0, 1)},
        ]
        assignments = [selection for selection in itertools.product(*values)
                       if selection.count("Mathlib") == 2]
        for upper, extreme in ((False, min), (True, max)):
            expected = extreme(sum(entry[where][upper] for entry, where in zip(values, assignment))
                               for assignment in assignments)
            self.assertEqual(audit.capacity_count(values, 2, upper), expected)

    def test_deadline_inclusive_and_pending_is_not_abstention(self):
        task = fixture_task(8, certified=False, intact="abstain")
        windows = [{"Lean": {"available": (70, 80)}}]
        metric = audit.METRICS["intact_abstentions"]
        self.assertEqual(audit.batch_count([task], windows, 0, 69, metric), (0, 0))
        self.assertEqual(audit.batch_count([task], windows, 0, 70, metric), (0, 1))
        self.assertEqual(audit.batch_count([task], windows, 0, 80, metric), (1, 1))

    def test_historical_control_can_clear_or_abstain_during_replay(self):
        task = fixture_task(8, intact="abstain")
        task["b"] = (True, "clear")
        windows = [{"Lean": {"available": (70, 80)}}]
        metric = audit.METRICS["intact_abstentions"]
        for cutoff, expected in [(169, (1, 1)), (175, (0, 1)), (181, (0, 0))]:
            self.assertEqual(audit.batch_count([task], windows, 0, cutoff, metric, (100, 101)),
                             expected)

    def test_historical_certificates_count_each_task_once_and_keep_earlier_hits(self):
        task = fixture_task(8)
        task["b"] = (False, "clear")
        windows = [{"Lean": {"available": (70, 80)}}]
        metric = audit.METRICS["certificates"]
        self.assertEqual(audit.batch_count([task], windows, 0, 200, metric, (100, 101), True),
                         (1, 1))

    def test_shared_residual_does_not_become_task_work(self):
        self.assertEqual(audit.residual(100, [10, 20], 2),
                         dict(nominal_ms=70, bounds_ms=(66, 74)))
        with self.assertRaisesRegex(ValueError, "Negative elapsed-time residual"):
            audit.residual(10, [20])


class PublishedReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit.analyze(*audit.load())

    def test_frozen_paired_decisions_and_probe_statuses(self):
        self.assertEqual(self.report["panel_pairs"], 50)
        self.assertEqual(self.report["paired"], {"11": 32, "00": 10, "01": 8, "10": 0})
        self.assertEqual(self.report["source_comparison"],
                         {"identical": 49, "no_first_source": 1, "changed": 0})
        self.assertEqual(self.report["transitions_by_reason"]["timeout"], {"01": 7, "00": 1})
        self.assertEqual(self.report["transitions_by_reason"]["extraction"], {"01": 1})

    def test_published_timeouts_and_full_panel_elapsed(self):
        a, b = self.report["first"], self.report["replay"]
        self.assertEqual((a["ms"], b["ms"]), (1_228_095, 126_414))
        self.assertEqual(sum(x["timeouts"] for x in a["work"].values()), 15)
        self.assertEqual(sum(x["timeouts"] for x in b["work"].values()), 0)
        self.assertEqual(sum(x["attempts"] for x in a["work"].values()), 182)
        self.assertEqual(sum(x["attempts"] for x in b["work"].values()), 199)

    def test_fixed_budgets_use_recorded_schedule_and_full_denominator(self):
        budgets = self.report["budgets"]
        self.assertEqual(budgets[2]["certificates"]["replay"], (30, 30))
        self.assertEqual(budgets[2]["certificates_per_budget_minute"]["replay"], [15, 15])
        self.assertEqual(budgets[2]["intact_pending"]["replay"], (11, 11))
        self.assertEqual(budgets[22]["certificates"]["historical"], (32, 32))
        self.assertEqual(budgets[23]["certificates"]["historical"], (40, 40))
        self.assertEqual(budgets[23]["intact_flags"]["historical"], (0, 0))
        self.assertEqual(budgets[23]["intact_abstentions"]["historical"], (4, 4))

    def test_saved_result_reproduces_without_raw_fields(self):
        here = Path(__file__).resolve().parent
        result = subprocess.run([sys.executable, "-B", str(here / "analyze.py"),
                                 "--check", str(here / "results.json")],
                                check=True, capture_output=True, text=True)
        self.assertIn("50 paired rows", result.stdout)
        raw = (here / "results.json").read_text()
        self.assertEqual(len(json.loads(raw)["rows"]), 50)
        for marker in ("verina_basic_", "verina_advanced_", '"log"', '"sha256"', '"signature"'):
            self.assertNotIn(marker, raw)


if __name__ == "__main__":
    unittest.main()
