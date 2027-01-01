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

    def test_primary_reason_does_not_hide_overlapping_obligations(self):
        record = dict(outcome=dict(independent=False, certified=False),
                      point=dict(proved=dict.fromkeys(("domain", "expected", "different"))))
        table = dict(independent="False", retain="False")
        self.assertEqual(audit.unmet_checks(record, table), ["violation", "retain"])
        with self.assertRaisesRegex(ValueError, "Obligation"):
            audit.unmet_checks(record, dict(table, independent="True"))


class TimingTests(unittest.TestCase):
    def test_first_pass_does_not_serialize_workers(self):
        tasks = [fixture_task(v) for v in (41, 31, 21, 11)]
        # The fourth dispatch can follow the fastest earlier task. Three
        # workers can fit 100ms of credited work in a 45ms wall interval.
        broad = audit.prefix_windows(tasks, 45, 3, tighten=False)
        self.assertEqual(broad, [(40, 46), (30, 46), (20, 46), (16, 46)])
        self.assertEqual(audit.prefix_windows(tasks, 45, 3), broad)
        queue = audit.FIFO((40, 30, 20, 10), 3, 46)
        self.assertEqual(queue.schedule(), [40, 30, 20, 30])
        with self.assertRaisesRegex(ValueError, "Impossible total worker time"):
            audit.prefix_windows(tasks, 28, 3)

    def test_slack_upper_is_attainable_in_small_serial_example(self):
        tasks = [fixture_task(11), fixture_task(11), fixture_task(11)]
        self.assertEqual(audit.prefix_windows(tasks, 30, 1), [(10, 11), (20, 21), (30, 31)])
        self.assertEqual(audit.prefix_windows(tasks, 30, 1, tighten=False)[0], (10, 31))
        self.assertEqual(audit.FIFO((10, 10, 10), 1, 31).windows(), [(10, 11), (20, 21), (30, 31)])

    def test_fifo_deadline_exact_equality_and_unattainable_joint_misses(self):
        # Either first job can slip to 3, but both cannot miss 1: the last
        # job needs two full units to finish at the inclusive ceiling of 3.
        queue = audit.FIFO((1, 1, 2), 2, 3)
        windows = queue.windows()
        self.assertEqual(windows, [(1, 3), (1, 3), (3, 3)])
        self.assertEqual(queue.count(windows, [0, 1], 1), (1, 2))
        self.assertEqual(queue.count(windows, [0, 1, 2], 3), (3, 3))
        with self.assertRaisesRegex(ValueError, "FIFO"):
            audit.FIFO((1, 1, 2), 2, 2)

    def test_fifo_against_exhaustive_duration_vectors(self):
        # Enumerate service durations directly. Use labeled dispatch slots
        # instead of the reconstruction's sorted availability vector.
        for workers in (1, 2, 3):
            for durations in itertools.product((0, 1, 2), repeat=4):
                finishes = []
                for lengths in itertools.product(*(range(t, 4) for t in durations)):
                    free = [0] * workers
                    ends = []
                    for length in lengths:
                        worker = free.index(min(free))
                        free[worker] += length
                        ends.append(free[worker])
                    if max(ends) <= 3:
                        finishes.append(ends)
                if not finishes:
                    with self.assertRaises(ValueError):
                        audit.FIFO(durations, workers, 3)
                    continue
                queue = audit.FIFO(durations, workers, 3)
                bounds = queue.windows()
                self.assertEqual(bounds, [(min(col), max(col)) for col in zip(*finishes)])
                for cutoff in range(4):
                    for indices in ([0, 2], [1, 2, 3], range(4)):
                        counts = [sum(row[i] <= cutoff for i in indices) for row in finishes]
                        self.assertEqual(queue.count(bounds, indices, cutoff),
                                         (min(counts), max(counts)))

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

    def test_timed_operation_precedes_batch_release(self):
        tasks = [fixture_task(8) for _ in range(4)]
        tasks[3]["b"] = (False, "abstain")
        del tasks[3]["new"]["universal", "replay"]
        options = [{"Lean"}, {"Mathlib"}, {"Lean"}, {"Mathlib"}]
        decisions = audit.replay_windows(tasks, fixture_groups(), options, 168)
        self.assertEqual(decisions[0]["Lean"], dict(available=(76, 93), timed_end=(59, 91)))
        self.assertEqual(decisions[2]["Lean"], dict(available=(76, 93), timed_end=(61, 93)))
        self.assertEqual(decisions[1]["Mathlib"]["available"], (152, 169))
        self.assertIsNone(decisions[3]["Mathlib"]["timed_end"])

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

    def test_saved_misses_and_timed_operations(self):
        rows = self.report["rows"]
        missing = [r for r in rows if r["first_reason"] == "missing_proof"]
        for key in ("first_unmet", "replay_unmet"):
            self.assertEqual(sum(r[key] == ["retain"] for r in missing), 6)
            self.assertEqual([r["row"] for r in missing if r[key] == ["violation", "retain"]],
                             [49, 50])
        self.assertEqual(rows[41]["replay_timed_operation_end_ms"], (120150, 126415))
        self.assertEqual(self.report["gains"]["all_gains_available_ms"], (124954, 126415))
        self.assertNotIn("replay_proof_ms", rows[41])

    def test_published_fifo_windows_and_both_first_pass_clocks(self):
        rows = self.report["rows"]
        self.assertEqual(self.report["first"]["earliest_fifo_end_ms"], 1225498)
        self.assertEqual(max(row["first_finalization_ms"][1] for row in rows[1:13]), 38332)
        self.assertEqual(rows[13]["first_certificate_ms"][0], 121392)
        self.assertEqual([r["row"] for r in rows if r["first_finalization_ms"][0]
                          <= 1200000 < r["first_finalization_ms"][1]], [47])
        for m, certs, abstain, pending in (
            (1, 11, 1, (38, 38)), (2, 11, 1, (38, 38)), (3, 13, 1, (36, 36)),
            (5, 15, 4, (31, 31)), (10, 20, 7, (23, 23)), (20, 32, 10, (2, 3)),
        ):
            metrics = self.report["budgets"][m]
            for scope in ("first", "historical"):
                self.assertEqual(metrics["certificates"][scope], (certs, certs))
                self.assertEqual(metrics["certificates_per_budget_minute"][scope],
                                 [round(certs / m, 4)] * 2)
                self.assertEqual(metrics["intact_flags"][scope], (0, 0))
                self.assertEqual(metrics["intact_abstentions"][scope], (abstain, abstain))
                self.assertEqual(metrics["intact_pending"][scope], pending)
        self.assertEqual(self.report["budgets_prefix_slack"][2]["certificates"]["first"], (0, 13))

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
