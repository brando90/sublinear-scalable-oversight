"""Reconstruct timing from two published, exposed-panel receipt sets."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
import io
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess

SOURCE = "cb6485dd693cb21668dd702707ff61bef8749b26"
FIRST = "experiments/24_native_verina_omissions_start_30Dec2026"
REPLAY = "experiments/26_shared_import_native_replay_start_30Dec2026"
PHASES = tuple((s, p) for s in ("point", "universal") for p in ("probe", "replay"))
IMPORTS = ("Lean", "Mathlib")
BUDGETS = (1, 2, 3, 5, 10, 20, 21, 22, 23)
METRICS = {
    "certificates": lambda d: d[0],
    "intact_flags": lambda d: d[1] == "flag",
    "intact_abstentions": lambda d: d[1] == "abstain",
    "finalized": lambda d: True,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git_blobs(paths):
    """Read pinned local blobs without expanding the sparse checkout or fetching."""
    paths = tuple(paths)
    queries = [f"{SOURCE}:{path}" for path in paths]
    result = subprocess.run(
        ["git", "--no-lazy-fetch", "cat-file", "--batch"],
        input=("\n".join(queries) + "\n").encode(),
        stdout=subprocess.PIPE,
        check=True,
    )
    stream = io.BytesIO(result.stdout)
    blobs = {}
    for path in paths:
        header = stream.readline().split()
        require(len(header) == 3 and header[1] == b"blob", f"Missing local receipt: {path}")
        blobs[path] = stream.read(int(header[2])).decode()
        require(stream.read(1) == b"\n", "Truncated local Git response")
    return blobs


def load_json(text):
    return json.loads(text, parse_float=Decimal)


def keyed(rows):
    out = {}
    for row in rows:
        key = row["id"]
        require(re.fullmatch(r"verina_(?:basic|advanced)_\d+", key), "Unexpected task identifier")
        require(key not in out, "Duplicate task identifier")
        out[key] = row
    return out


def millis(seconds):
    value = seconds * 1000
    require(value == int(value) and value >= 0, "Invalid recorded seconds")
    return int(value)


def lower(ms):
    return max(0, ms - 1)


@dataclass(frozen=True)
class Attempt:
    ms: int
    status: int
    fingerprint: str


def attempts(record, batched):
    if "extraction" in record:
        require(not any(side in record for side, _ in PHASES), "Extraction has compiler receipts")
        return {}
    out = {}
    for side, phase in PHASES:
        entry = record[side][phase]
        if entry is None:
            require(phase == "replay", "Missing probe receipt")
            continue
        status = entry["code"]
        require(status in ((0, 1) if batched else (0, 1, 124)), "Unexpected compiler status")
        ms = entry["ms"] if batched else millis(entry["seconds"])
        require(type(ms) is int and ms >= 0, "Missing or invalid timing")
        require(re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]), "Invalid source fingerprint")
        out[side, phase] = Attempt(ms, status, entry["sha256"])
    return out


def decisions(record, table, timers):
    outcome = record["outcome"]
    for key in ("certified", "flag", "reject"):
        require(type(outcome[key]) is bool and table[key] == str(outcome[key]),
                "Decision disagrees with saved table")
    flag, reject = outcome["flag"], outcome["reject"]
    require(not (flag and reject), "Intact control both flagged and refuted")
    intact = "flag" if flag else "clear" if reject else "abstain"
    require(table["abstain"] == str(intact == "abstain"), "Abstention disagrees with saved table")
    if outcome["certified"] or flag:
        for side in ("point", "universal"):
            replay = timers.get((side, "replay"))
            require(replay is not None and replay.status == 0, "Decision has no clean replay")
    return outcome["certified"], intact


def compare_probes(old, new):
    if not old:
        return "no_first_source"
    if any(old[side, "probe"].fingerprint != new[side, "probe"].fingerprint
           for side, phase in PHASES if phase == "probe"):
        return "changed"
    return "identical"


def first_reason(certified, supplied, old):
    if certified:
        return "hit"
    if not old:
        return "extraction"
    if any(receipt.status == 124 for receipt in old.values()):
        return "timeout"
    return "proof_obligation" if supplied else "missing_proof"


def unmet_checks(record, table):
    """Use saved status fields only. An absent proof is not a disproof."""
    point = record.get("point", {}).get("proved", {})
    universal = record.get("universal", {}).get("proved", {})
    needed = ("domain", "expected", "different", "violation")
    independent = all(name in point for name in needed)
    retain = "retain" in universal
    require(record["outcome"]["independent"] is independent
            and table["independent"] == str(independent)
            and table["retain"] == str(retain)
            and record["outcome"]["certified"] is (independent and retain),
            "Obligation statuses disagree with saved decision")
    return [name for name in needed if name not in point] + ([] if retain else ["retain"])


def load():
    inventory = f"{FIRST}/inventory.json"
    panel = keyed(load_json(git_blobs([inventory])[inventory])["tasks"])
    require(len(panel) == 50, "Expected the original 50-task panel")
    paths = [f"{root}/results/{name}" for root in (FIRST, REPLAY)
             for name in ("run.json", "pairs.csv", *(f"{key}.json" for key in panel))]
    blobs = git_blobs(paths)
    runs, tables = [], []
    for root in (FIRST, REPLAY):
        runs.append(load_json(blobs[f"{root}/results/run.json"]))
        table = keyed(csv.DictReader(io.StringIO(blobs[f"{root}/results/pairs.csv"])))
        require(table.keys() == panel.keys(), "Decision table does not cover the panel")
        tables.append(table)
    require(runs[0]["manifest"] == runs[1]["manifest"], "Different build manifests")
    require(runs[0]["version"] == runs[1]["version"], "Different Lean versions")
    require([run["workers"] for run in runs] == [3, 1], "Unexpected scheduling")
    require(all(run["lean_threads"] == 1 for run in runs), "Unexpected Lean thread count")

    tasks = []
    for rank, (key, item) in enumerate(panel.items(), 1):
        records = [load_json(blobs[f"{root}/results/{key}.json"]) for root in (FIRST, REPLAY)]
        require(all(rec["id"] == key for rec in records), "Receipt ID mismatch")
        old, new = [attempts(rec, bool(i)) for i, rec in enumerate(records)]
        require(bool(new), "Unexpected replay extraction failure")
        a, b = [decisions(rec, table[key], timers)
                for rec, table, timers in zip(records, tables, (old, new))]
        supplied = item["supplied"]
        require(type(supplied) is bool and tables[0][key]["supplied"] == str(supplied),
                "Proof availability disagrees with saved table")
        reason = first_reason(a[0], supplied, old)
        saved_reason = "other" if reason in ("missing_proof", "proof_obligation") else reason
        require(tables[1][key]["first"] == saved_reason, "Failure reason differs from saved table")
        require(tables[1][key]["recovered"] == str(b[0] and reason in ("timeout", "extraction")),
                "Recovery disagrees with saved table")
        tasks.append(dict(rank=rank, old=old, new=new, a=a, b=b,
                          source=compare_probes(old, new), conversions=len(records[1]["converted"]),
                          reason=reason, first_unmet=unmet_checks(records[0], tables[0][key]),
                          replay_unmet=unmet_checks(records[1], tables[1][key])))
    return runs, tasks


def work(timers, bound=lambda ms: ms):
    return sum(bound(attempt.ms) for attempt in timers.values())


def prefix_windows(tasks, run_ms, workers, tighten=True):
    """Original outer bounds, retained for comparison with full FIFO constraints."""
    work_times = [work(task["old"], lower) for task in tasks]
    slack = workers * (run_ms + 1) - sum(work_times)
    require(slack >= 0, "Impossible total worker time")
    previous = []
    windows = []
    for own in work_times:
        # At most workers-1 preceding tasks are still running at dispatch.
        prefix = sum(previous)
        consumed = prefix - sum(sorted(previous, reverse=True)[:workers - 1])
        earliest = consumed // workers + own
        # Slack used before dispatch contributes at most slack/workers to
        # start time. Slack used by the task's worker after dispatch can
        # contribute its full duration. Charge the whole allowance once.
        latest = min(run_ms + 1, -(-prefix // workers) + own + slack) if tighten else run_ms + 1
        require(earliest <= latest, "Worker timing cannot fit the first run")
        windows.append((earliest, latest))
        previous.append(own)
    return windows


@dataclass(frozen=True)
class FIFO:
    """One queue, lower bounds on service, and a common elapsed-time ceiling in ms."""
    durations: tuple[int, ...]
    workers: int
    ceiling: int

    def __post_init__(self):
        require(self.workers >= 1 and self.durations and min(self.durations) >= 0,
                "Expected workers and nonnegative work durations")
        require(max(self.schedule()) <= self.ceiling, "FIFO timings exceed run ceiling")

    def schedule(self, delayed=(), floor=0):
        """Earliest componentwise completions with specified jobs finishing >= floor."""
        free = [0] * self.workers
        finishes = []
        for i, duration in enumerate(self.durations):
            end = free[0] + duration
            if i in delayed:
                end = max(end, floor)
            # Replacing the minimum and sorting preserves coordinatewise order.
            free[0] = end
            free.sort()
            finishes.append(end)
        return finishes

    def windows(self):
        """Latest per-row completion consistent with the *remaining* workload."""
        bounds = []
        for i, start in enumerate(self.schedule()):
            lo, hi = start, self.ceiling
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if max(self.schedule({i}, mid)) <= self.ceiling:
                    lo = mid
                else:
                    hi = mid - 1
            bounds.append((start, lo))
        return bounds

    def count(self, windows, indices, cutoff):
        """Exact deadline range. Individual upper endpoints need not coexist."""
        upper = sum(windows[i][0] <= cutoff for i in indices)
        uncertain = [i for i in indices if windows[i][0] <= cutoff < windows[i][1]]
        # Only one uncertain row at any published deadline. For synthetic
        # schedules, force candidate misses jointly, largest subsets first.
        # All constants are integer ms. Rounding any feasible real finishes
        # upward preserves service lower bounds, order and the run ceiling.
        for n in range(len(uncertain), 0, -1):
            for subset in combinations(uncertain, n):
                if max(self.schedule(set(subset), cutoff + 1)) <= self.ceiling:
                    return upper - n, upper
        return upper, upper


def batch_receipts(tasks, run):
    groups = {}
    for row in run["groups"]:
        key = row["group"], row["side"], row["phase"]
        require(key not in groups and row["code"] == 0, "Duplicate or failed group")
        require(type(row["size"]) is int and row["size"] > 0, "Empty group receipt")
        groups[key] = (millis(row["seconds"]), row["size"])
    require(list(groups) == [(g, *p) for g in IMPORTS for p in PHASES],
            "Unexpected serial group order")
    for phase in PHASES:
        observed = sum(phase in t["new"] for t in tasks)
        require(observed == sum(groups[g, *phase][1] for g in IMPORTS),
                "Group sizes disagree with observed attempts")
    return groups


def group_options(tasks, groups):
    """Eliminate impossible memberships by receipt presence and phase capacity."""
    options = [set(IMPORTS) for _ in tasks]
    changed = True
    while changed:
        changed = False
        for i, choices in enumerate(options):
            for group in sorted(choices):
                for phase in PHASES:
                    group_ms, size = groups[group, *phase]
                    cohort = groups[group, phase[0], "probe"][1]
                    mandatory, optional = [], []
                    absent = 0
                    for j, (peer, peers) in enumerate(zip(tasks, options)):
                        if group not in peers:
                            continue
                        required = j == i or len(peers) == 1
                        if phase in peer["new"]:
                            subset = mandatory if required else optional
                            subset.append(lower(peer["new"][phase].ms))
                        elif required:
                            absent += 1
                    slots = size - len(mandatory)
                    if (absent > cohort - size or slots < 0 or slots > len(optional)
                            or sum(mandatory) + sum(sorted(optional)[:slots]) > group_ms + 1):
                        choices.remove(group)
                        require(bool(choices), "No possible import-group assignment")
                        changed = True
                        break
    return options


def replay_windows(tasks, groups, options, run_ms):
    """Bound end of the timed universal replay and release of the group decision."""
    starts, ends = {}, {}
    prefix = 0
    suffix = sum(lower(ms) for ms, _ in groups.values())
    require(suffix <= run_ms + 1, "Serial group time exceeds full run")
    for key, (ms, _) in groups.items():
        starts[key] = prefix
        prefix += lower(ms)
        suffix -= lower(ms)
        ends[key] = (prefix, run_ms + 1 - suffix)

    windows = []
    for i, task in enumerate(tasks):
        possible = {}
        for group in sorted(options[i]):
            final = group, "universal", "replay"
            # The caller writes both-side decisions after universal replay and
            # before starting any later group.
            available = ends[final]
            timed_end = None
            if task["b"][0]:
                phase = "universal", "replay"
                _, size = groups[final]
                earlier, later = [], []
                for j, peer in enumerate(tasks):
                    if j == i or group not in options[j] or phase not in peer["new"]:
                        continue
                    subset = earlier if j < i else later
                    subset.append(lower(peer["new"][phase].ms))
                before = sum(sorted(earlier)[:max(0, size - 1 - len(later))])
                after = sum(sorted(later)[:max(0, size - 1 - len(earlier))])
                own = lower(task["new"][phase].ms)
                # Includes all selected declarations and rendering messages.
                # No timer isolates the theorem needed for certification.
                timed_end = (starts[final] + before + own, available[1] - after)
                require(timed_end[0] <= timed_end[1], "Impossible in-group timing")
            possible[group] = dict(available=available, timed_end=timed_end)
        windows.append(possible)
    return windows


def span(windows):
    return min(lo for lo, _ in windows), max(hi for _, hi in windows)


def count_by(windows, cutoff):
    return sum(hi <= cutoff for _, hi in windows), sum(lo <= cutoff for lo, _ in windows)


def capacity_count(values, mathlib_size, upper):
    """Bound a count over all assignments allowed by individual group choices."""
    total = 0
    deltas = []
    left = mathlib_size
    for entry in values:
        if "Lean" not in entry:
            total += entry["Mathlib"][upper]
            left -= 1
        elif "Mathlib" not in entry:
            total += entry["Lean"][upper]
        else:
            total += entry["Lean"][upper]
            deltas.append(entry["Mathlib"][upper] - entry["Lean"][upper])
    require(0 <= left <= len(deltas), "No assignment fits the replay cohort sizes")
    return total + sum(sorted(deltas, reverse=upper)[:left])


def batch_count(tasks, windows, size, cutoff, metric, offset=None, cumulative=False):
    values = []
    start_lo, start_hi = offset or (0, 0)
    for task, choices in zip(tasks, windows):
        old = metric(task["a"]) if offset else False
        new = metric(task["b"])
        if cumulative:
            new = old or new
        entry = {}
        for group, times in choices.items():
            lo, hi = times["available"]
            if cutoff < start_lo + lo:
                entry[group] = (old, old)
            elif cutoff >= start_hi + hi:
                entry[group] = (new, new)
            else:
                entry[group] = (min(old, new), max(old, new))
        values.append(entry)
    return tuple(capacity_count(values, size, upper) for upper in (False, True))


def fixed_budgets(tasks, first, replay, size, offset, first_end, queue=None):
    table = {}
    for minutes in BUDGETS:
        cutoff = minutes * 60_000
        metrics = {}
        for name, metric in METRICS.items():
            indices = [i for i, task in enumerate(tasks) if metric(task["a"])]
            a = (queue.count(first, indices, cutoff) if queue is not None
                 else count_by([first[i] for i in indices], cutoff))
            b = batch_count(tasks, replay, size, cutoff, metric)
            historical = a
            if cutoff >= offset[0]:
                require(cutoff >= first_end, "Historical replay starts before first run ends")
                historical = batch_count(tasks, replay, size, cutoff, metric, offset,
                                         cumulative=name == "certificates")
            if name == "finalized":
                metrics["intact_pending"] = {
                    scope: (len(tasks) - hi, len(tasks) - lo)
                    for scope, (lo, hi) in zip(("first", "replay", "historical"), (a, b, historical))
                }
            else:
                metrics[name] = dict(first=a, replay=b, historical=historical)
        metrics["certificates_per_budget_minute"] = {
            scope: [round(count / minutes, 4) for count in band]
            for scope, band in metrics["certificates"].items()
        }
        table[minutes] = metrics
    return table


def work_summary(tasks, key):
    accum = {phase: dict(attempts=0, work_ms=0, timeouts=0, timeout_work_ms=0)
             for phase in ("probe", "replay")}
    for task in tasks:
        for (_, phase), attempt in task[key].items():
            counts = accum[phase]
            counts["attempts"] += 1
            counts["work_ms"] += attempt.ms
            if attempt.status == 124:
                counts["timeouts"] += 1
                counts["timeout_work_ms"] += attempt.ms
    return accum


def residual(total, parts, total_intervals=1):
    parts = list(parts)
    base = total - sum(parts)
    error = total_intervals + len(parts)
    require(base + error >= 0, "Negative elapsed-time residual")
    return dict(nominal_ms=base, bounds_ms=(max(0, base - error), base + error))


def cohort_cost(tasks, groups, options, gains, replay_ms):
    """Bound attributed time if all gained certificates share a known cohort."""
    if not all(len(opt) == 1 for opt in options):
        return None
    group = {next(iter(options[t["rank"] - 1])) for t in gains}
    if len(group) != 1:
        return None
    cohort = group.pop()
    outside_groups = sum(lower(ms) for (g, _, _), (ms, _) in groups.items() if g != cohort)
    other_work = sum(work(t["new"], lower) for t, opt in zip(tasks, options)
                     if cohort in opt and (t["a"][0] or not t["b"][0]))
    return dict(group=cohort, bounds_ms=(sum(work(t["new"], lower) for t in gains),
                                         replay_ms + 1 - outside_groups - other_work))


def task_rows(tasks, first, replay, offset):
    rows = []
    for task, first_window, choices in zip(tasks, first, replay):
        after = span([entry["available"] for entry in choices.values()])
        a, b = task["a"][0], task["b"][0]
        timed_end = span([entry["timed_end"] for entry in choices.values()]) if b else None
        sequence = None
        if a:
            sequence = first_window
        elif b:
            sequence = after[0] + offset[0], after[1] + offset[1]
        rows.append(dict(
            row=task["rank"], probe_source=task["source"], converted_fields=task["conversions"],
            first_reason=task["reason"], transition=f"{int(a)}{int(b)}",
            first_unmet=task["first_unmet"], replay_unmet=task["replay_unmet"],
            first_intact=task["a"][1], replay_intact=task["b"][1],
            first_work=work_summary([task], "old"), replay_work=work_summary([task], "new"),
            first_finalization_ms=first_window, first_certificate_ms=first_window if a else None,
            replay_finalization_ms=after, replay_timed_operation_end_ms=timed_end,
            replay_certificate_ms=after if b else None, sequential_certificate_ms=sequence,
            replay_possible_imports=sorted(choices),
        ))
    return rows


def analyze(runs, tasks):
    a, b = runs
    first_ms, replay_ms = (millis(run["seconds"]) for run in runs)
    delta = datetime.fromisoformat(b["start"]) - datetime.fromisoformat(a["start"])
    offset_us = delta // timedelta(microseconds=1)
    offset = offset_us // 1000, -(-offset_us // 1000)
    require(offset[0] > first_ms + 1, "Historical stages overlap")
    queue = FIFO(tuple(work(t["old"], lower) for t in tasks), a["workers"], first_ms + 1)
    first = queue.windows()
    prefix_first = prefix_windows(tasks, first_ms, a["workers"])
    primary_first = prefix_windows(tasks, first_ms, a["workers"], tighten=False)
    groups = batch_receipts(tasks, b)
    options = group_options(tasks, groups)
    replay = replay_windows(tasks, groups, options, replay_ms)
    size = groups["Mathlib", "point", "probe"][1]
    rows = task_rows(tasks, first, replay, offset)
    gained = [t for t in tasks if not t["a"][0] and t["b"][0]]
    gain_rows = [row for row in rows if row["transition"] == "01"]
    n_a = sum(task["a"][0] for task in tasks)
    n_b = sum(task["b"][0] for task in tasks)
    union_count = sum(t["a"][0] or t["b"][0] for t in tasks)
    group_ms = [ms for ms, _ in groups.values()]
    inside = [attempt.ms for task in tasks for attempt in task["new"].values()]
    other_lower = sum(work(t["new"], lower) for t in tasks if t["a"][0] or not t["b"][0])
    start_ms = offset_us / 1000
    end_ms = (offset_us + replay_ms * 1000) / 1000
    transitions = Counter(row["transition"] for row in rows)
    sources = Counter(row["probe_source"] for row in rows)
    first_intact, replay_intact = (
        Counter(task[arm][1] for task in tasks) for arm in ("a", "b")
    )
    return dict(
        source=SOURCE, panel_pairs=len(tasks), timing_unit="millisecond",
        paired={key: transitions[key] for key in ("00", "01", "10", "11")},
        source_comparison={key: sources[key] for key in ("identical", "changed", "no_first_source")},
        transitions_by_reason={
            reason: dict(Counter(row["transition"] for row in rows if row["first_reason"] == reason))
            for reason in sorted({row["first_reason"] for row in rows})
        },
        paired_intact=dict(Counter(f"{r['first_intact']} -> {r['replay_intact']}" for r in rows)),
        first=dict(ms=first_ms, workers=a["workers"], timeout_limit_ms=1000*a["timeout"],
                   earliest_fifo_end_ms=max(queue.schedule()), run_ceiling_ms=queue.ceiling,
                   work=work_summary(tasks, "old"), certificates=n_a,
                   intact={key: first_intact[key] for key in ("clear", "flag", "abstain")},
                   uncredited_worker_capacity_upper_ms=(
                       a["workers"] * (first_ms + 1) - sum(work(t["old"], lower) for t in tasks)
                   ),
                   certificates_per_measured_minute=round(n_a * 60000 / first_ms, 5)),
        replay=dict(
            ms=replay_ms, workers=b["workers"], work=work_summary(tasks, "new"), certificates=n_b,
            intact={key: replay_intact[key] for key in ("clear", "flag", "abstain")},
            certificates_per_measured_minute=round(n_b * 60000 / replay_ms, 5),
            serial_group_ms=sum(group_ms),
            groups=[dict(group=g, side=s, phase=p, ms=ms, size=k)
                    for (g, s, p), (ms, k) in groups.items()],
            in_group_residual=residual(sum(group_ms), inside, len(groups)),
            out_of_group_residual=residual(replay_ms, group_ms),
            possible_imports=dict(Counter("+".join(sorted(opt)) for opt in options)),
        ),
        gains=dict(
            count=len(gained), first_work=work_summary(gained, "old"),
            replay_work=work_summary(gained, "new"),
            replay_work_by_first_reason={
                reason: work_summary([t for t in gained if t["reason"] == reason], "new")
                for reason in sorted({t["reason"] for t in gained})
            },
            replay_attribution_ms=(sum(work(t["new"], lower) for t in gained),
                                   replay_ms + 1 - other_lower),
            replay_attribution_excluding_other_cohort=cohort_cost(
                tasks, groups, options, gained, replay_ms
            ),
            first_gain_timed_operation_end_ms=tuple(
                min(r["replay_timed_operation_end_ms"][k] for r in gain_rows) for k in (0, 1)
            ),
            all_gains_timed_operation_end_ms=tuple(
                max(r["replay_timed_operation_end_ms"][k] for r in gain_rows) for k in (0, 1)
            ),
            all_gains_available_ms=tuple(max(r["replay_certificate_ms"][k] for r in gain_rows)
                                         for k in (0, 1)),
            seconds_per_gain_if_charged_full_replay=round(replay_ms / 1000 / len(gained), 6),
            gains_per_full_replay_minute=round(len(gained) * 60000 / replay_ms, 5),
        ),
        historical=dict(
            start_offset_ms=start_ms, gap_ms=(offset_us - first_ms * 1000) / 1000,
            end_ms=end_ms, measured_runs_ms=first_ms + replay_ms,
            certificates_per_measured_minute=round(union_count * 60000 / (first_ms + replay_ms), 5),
            certificates_per_elapsed_minute=round(union_count * 60000 / end_ms, 5),
        ),
        budgets=fixed_budgets(tasks, first, replay, size, offset, first_ms + 1, queue),
        budgets_prefix_slack=fixed_budgets(
            tasks, prefix_first, replay, size, offset, first_ms + 1
        ),
        budgets_original_first_upper=fixed_budgets(
            tasks, primary_first, replay, size, offset, first_ms + 1
        ),
        rows=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="compare to the saved JSON reconstruction")
    args = parser.parse_args()
    rendered = json.dumps(analyze(*load()), indent=2, sort_keys=True) + "\n"
    if args.check:
        require(args.check.read_text() == rendered, "Reconstruction differs from saved JSON")
        print("Verified receipt summary and all 50 paired rows.")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
