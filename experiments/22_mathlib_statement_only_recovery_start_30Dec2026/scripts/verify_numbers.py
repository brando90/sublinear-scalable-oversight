#!/usr/bin/env python3
"""Verify experiments 21-22 from raw receipts without invoking any models or compilers."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np

from run_exp22 import base, E21, HERE, read

FIRST = E21 / "results/census"
SECOND = HERE / "results/census"


def accepted(row):
    return row["status"] == "pass"


def check_contract(row):
    assert row["seconds"] >= 0
    assert (row["status"] == "timeout") == (row["rc"] == 124)
    if accepted(row):
        assert row["rc"] == row["error_count"] == 0
        for field in ("inventory", "direct", "linked"):
            assert len(set(row[field])) == len(row[field])
        assert len(row["inventory"]) == row["n"]
        assert set(row["direct"]) <= set(row["linked"]) <= set(row["inventory"])
        assert row["linked"] and row["target_type"] and row["target"]
        assert set(row["axioms"]) <= {"propext", "Quot.sound", "Classical.choice"}
    else:
        assert "linked" not in row


def check_types(contracts, rows):
    modules = {r["module"]: r for r in contracts}
    assert len(rows) == len(contracts) * 3
    assert {(r["module"], r["model"]) for r in rows} == {
        (name, m) for name in modules for m in base.MODELS}
    lookup = defaultdict(dict)
    for r in rows:
        assert (r["status"] == "extraction_failed") == (not accepted(modules[r["module"]]))
        if r["status"] in ("type_mismatch", "compatible"):
            assert r["rc"] == 0 and r["candidate_type"]
            assert r["compatible"] == (r["status"] == "compatible")
        else:
            assert r["status"] in ("candidate_error", "timeout", "extraction_failed")
            assert "compatible" not in r
        lookup[r["module"]][r["model"]] = r["status"]
    return lookup


def decide(rows, indicator, cutoff):
    # Accumulate independently of the production interval() function.
    tasks = sorted(set(r["task"] for r in rows))
    totals = Counter(r["task"] for r in rows)
    hits = Counter(r["task"] for r in rows if indicator(r))
    sizes = np.array([totals[t] for t in tasks])
    counts = np.array([hits[t] for t in tasks])
    resample = np.random.default_rng(20261230).choice(len(tasks), (10000, len(tasks)))
    ratios = counts[resample].sum(1) / sizes[resample].sum(1)
    ci = np.percentile(ratios, (2.5, 97.5), method="linear").tolist()
    k = sum(hits.values())
    return dict(count=k, n=len(rows), tasks=len(tasks), minimum=cutoff, ci95=ci,
                verdict="SUPPORTED" if k >= cutoff else "NOT_SUPPORTED")


def counts(rows):
    return dict(sorted(Counter(r["status"] for r in rows).items()))


def measures(rows):
    return {k: sum(len(r.get(k, [])) for r in rows) for k in ("direct", "linked", "inventory")}


def audit(ttj=None):
    raw = read(FIRST / "extraction.jsonl")
    second = read(SECOND / "recovery.jsonl")
    types1 = read(FIRST / "types.jsonl")
    types2 = read(SECOND / "types.jsonl")
    orig = [r for r in raw if r["panel"] == "original"]
    exports = [r for r in raw if r["panel"] == "export"]
    assert len({r["module"] for r in raw + second}) == len(raw) + len(second)
    assert len(raw) == 126 and len(orig) == len({r["id"] for r in orig}) == 100
    assert len(exports) == len({r["id"] for r in exports}) == 26
    assert sum(r["p11"] for r in orig) == 40 and not any(r["p11"] for r in exports)
    assert {r["id"]: r["export_id"] for r in orig if r["export_id"]} == {
        r["id"]: r["export_id"] for r in exports}
    if ttj:
        packet = next(ttj.glob("experiments/09_prepare*/rating_task_packet/main_rating_task"))
        for r, case in zip(raw, base.inputs(ttj, packet), strict=True):
            assert all(r[k] == case[k] for k in ("id", "panel", "task", "export_id", "python_entry", "p11"))
            assert r["sha256"] == hashlib.sha256(case["source"].encode()).hexdigest()
            assert r["n"] == len(case["names"])
    for r in raw + second:
        check_contract(r)
    failed = [r for r in orig if not accepted(r)]
    assert failed
    for r, t in zip(failed, second, strict=True):
        assert all(r[k] == t[k] for k in ("id", "task", "export_id", "sha256", "n"))
        assert r["status"] == t["initial"]
    by_id = {r["id"]: r for r in second}
    final = [by_id.get(r["id"], r) for r in orig]
    ids = set(base.witnesses())
    pairs = lambda rs: [r for r in rs if r["export_id"] in ids]
    for rs in (orig, exports, final):
        assert len(pairs(rs)) == len({r["task"] for r in pairs(rs)}) == 13
        assert {r["export_id"] for r in pairs(rs)} == ids
    lookup = check_types(pairs(raw), types1)
    lookup.update(check_types([r for r in pairs(second) if accepted(r)], types2))
    fit = lambda r: accepted(r) and all(lookup[r["module"]][m] == "compatible" for m in base.MODELS)
    gain = lambda r: accepted(r) and len(r["linked"]) > len(r["direct"])
    gates = {
        "H21a": decide(orig, accepted, 80),
        "H21b": decide(orig, gain, 25),
        "H21c": decide(pairs(orig), fit, 11),
        "H21d": decide(exports, accepted, 21),
        "H22a": decide(second, accepted, (len(second) + 1) // 2),
        "H22b": decide(final, accepted, 80),
        "H22c": decide(pairs(final), fit, 11),
    }
    for path, prefix in [(FIRST, "H21"), (SECOND, "H22")]:
        summary = json.loads((path / "summary.json").read_text())
        assert summary["gates"] == {k: v for k, v in gates.items() if k.startswith(prefix)}
        if path == SECOND:
            assert summary["additional_links"] == measures(second)["linked"]
            assert summary["additional_statements"] == measures(second)["inventory"]
    info = {}
    for name, rs in [("original", orig), ("export", exports), ("recovery", second), ("combined", final)]:
        info[name] = dict(status=counts(rs), **measures(rs), listed=sum(r["n"] for r in rs))
        if name != "recovery":
            stats = {m: Counter(lookup[r["module"]][m] if accepted(r) else "extraction_failed"
                                for r in pairs(rs)) for m in base.MODELS}
            info[name].update(types=stats, fit=sum(map(fit, pairs(rs))))
    info["p11"] = {name: sum(accepted(r) and src["p11"] for src, r in zip(orig, rs, strict=True))
                   for name, rs in [("original", orig), ("combined", final)]}
    info["by_reason"] = {k: counts([r for r in second if r["initial"] == k])
                         for k in sorted({r["initial"] for r in second})}
    info["compiler_seconds"] = {
        k: round(sum(r.get("seconds", 0) for r in rs), 3)
        for k, rs in [("original", orig), ("export", exports), ("types1", types1),
                      ("recovery", second), ("types2", types2)]}
    return dict(gates=gates, **info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ttj", type=Path, help="Also verify the original external files and input manifests")
    print(json.dumps(audit(parser.parse_args().ttj), indent=2, ensure_ascii=False))
