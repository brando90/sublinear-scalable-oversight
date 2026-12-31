"""Finite, nonadaptive search over unlabeled input rows and typed constants."""
import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parents[1]
PREV, = HERE.parent.glob("26_*")
sys.path.insert(0, str(PREV/"scripts"))
from replay import (ORIGINAL, GENERATOR, batch, controls, decimal_fields, digest,
                    dump, freeze, generate, header, receipts, render)

CONSTANTS = {
    "Bool": [False, True], "Nat": [0, 1, 2, 3], "Int": [-1, 0, 1, 2],
    "String": ["", "a", "0", " "], "Array Int": ["#[]", "#[0]", "#[1]", "#[0,1]"],
    "List Nat": ["[]", "[0]", "[1]", "[0,1]"],
    "Int × Int": ["(0,0)", "(0,1)", "(1,0)", "(1,1)"],
    "Option Nat": ["none", "some 0", "some 1", "some 2"],
}


def strip_labels(tests):
    return [t.get("input", {}) for t in tests[:3]]


def proposals(sig, inputs):
    typ = sig["return_type"].strip("()")
    return [(i, j, point, alt) for i, point in enumerate(inputs, 1)
            for j, alt in enumerate(CONSTANTS[typ], 1)]


def contract(source, sig, point, alt, supplied):
    # The shared generator needs a syntactic placeholder even for unused
    # claims. No expected value is loaded. Never render the redundant goal.
    trial = dict(input=point.copy(), expected=alt, unexpected=[alt])
    decimal_fields(sig, trial)
    cases = generate(source, sig, trial, supplied)
    del cases["point"][1]["expected"]
    return cases


def records(repo):
    panel = json.loads((ORIGINAL/"inventory.json").read_text())
    if repo:
        assert panel == freeze(repo)
    table = list(csv.DictReader((PREV/"results/pairs.csv").read_text().splitlines()))
    assert len(table) == len(panel["tasks"]) == 50
    for r, t in zip(table, panel["tasks"]):
        assert r["id"] == t["id"]
        if r["outer"] == "True":
            yield t, r["conjunct"] == "True"


def inputs_for(repo, t):
    root = repo/"datasets/verina"/t["id"]
    for name in ("test.json", "task.lean", "task.json"):
        assert digest((root/name).read_bytes()) == t["sha256"][name]
    return (root/"task.lean").read_text(), strip_labels(json.loads((root/"test.json").read_text()))


def builder(repo):
    # Commit to every proposal before any candidate feedback is available.
    rows, groups = {}, defaultdict(dict)
    for t, _ in records(repo):
        source, inputs = inputs_for(repo, t)
        sig = t["signature"]
        for i, j, x, alt in proposals(sig, inputs):
            key = t["id"] + f"_i{i}_c{j}"
            row = rows[key] = dict(task=t["id"], index=i, slot=j, alt=alt)
            try:
                cases = contract(source, sig, x, alt, t["supplied"])
            except (ValueError, TypeError, KeyError, IndexError, AssertionError) as exc:
                row["extraction"] = type(exc).__name__
                continue
            for side, pair in cases.items():
                groups[header(pair[0]), side][key] = pair
    return rows, groups


def write_logs(path, data):
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    path.write_bytes(gzip.compress(raw, mtime=0))


def evaluate(build, env, group, trials, deadline):
    runs = []
    result = {k: dict(attempted=list(v[1]), proved={}) for k, v in trials.items()}
    for phase, keys in (("probe", "attempted"), ("replay", "selected")):
        text = {k: render(*pair, result[k][keys]) for k, pair in trials.items() if result[k][keys]}
        limit = min(300, deadline-time.monotonic())
        if limit <= 0:
            raise TimeoutError("search deadline")
        logs, run = batch(build, env, group, text, limit)
        runs.append(dict(phase=phase, **run))
        for k, row in result.items():
            log = row[phase] = logs.get(k)
            claims = receipts(log["log"]) if log and log["code"] in (0, 1) else {}
            if phase == "probe":
                row["selected"] = [n for n in row[keys] if n in claims]
            elif log and log["code"] == 0 and "sorry" not in log["log"]:
                assert set(row["selected"]) == claims.keys()
                row["proved"] = claims
    return result, runs


def toy(build, env, out, stop):
    controls(build, env, out, stop)
    sig = dict(name="foo", parameters=[dict(param_name="x", param_type="Nat")], return_type="Nat")
    t = dict(input={"x": 1})
    assert proposals(sig, strip_labels([t])) == proposals(
        sig, strip_labels([dict(t, expected=198, unexpected=[199])]))
    src = """def foo_precond (x : Nat) := x < 9
def foo (x : Nat) (_h : foo_precond x) := x
def foo_postcond (x y : Nat) (_h : foo_precond x) := y = x ∧ y < 3 + x
-- !benchmark @start proof_aux
theorem foo_spec_satisfied (x : Nat) (h : foo_precond x) :
    foo_postcond x (foo x h) h := ⟨rfl, by unfold foo; omega⟩
"""
    choices = {"valid": src, "bad": src.replace("3 + x", "1 + x"),
               "legal": src.replace("y = x ∧", "(y = x ∨ y = 2) ∧").replace("⟨rfl,", "⟨Or.inl rfl,")}
    trials = {label+side: pair for label, s in choices.items()
              for side, pair in contract(s, sig, t["input"], 2, True).items()}
    proof, _ = evaluate(build, env, "Lean", trials, stop)
    dump(out/"toys.json", proof)
    for label in choices:
        u, p = (proof[label+k]["proved"] for k in ["universal", "point"])
        assert ("drop" in u) == (label != "bad"), (label, u)
        assert ("intact" in u) == (label == "legal"), (label, u)
        assert {"domain", "different"} <= p.keys() and "expected" not in p
        assert ("violation" in p) == (label != "legal")
    print("Label stripping and three global deletion controls passed", flush=True)


def main():
    ap = argparse.ArgumentParser()
    for key in ("repo", "build", "out"):
        ap.add_argument(key, type=Path)
    ap.add_argument("--controls", action="store_true")
    args = ap.parse_args()
    build, out, repo = args.build.resolve(), args.out, args.repo
    out.mkdir(exist_ok=True, parents=True)
    assert not (out/"logs.json.gz").exists()
    ver = subprocess.check_output(["lean", "--version"], cwd=build, text=True).strip()
    assert "4.18.0," in ver
    assert (repo/"lake-manifest.json").read_bytes() == (build/"lake-manifest.json").read_bytes()
    assert digest(GENERATOR.read_bytes()) == "3621eb7e0f6dd562e29317c29c7b8d4b743cd49b95e0b4c9e05dddbd513f33d3"
    env = dict(os.environ, LEAN_PATH=subprocess.check_output(
        ["lake", "env", "printenv", "LEAN_PATH"], cwd=build, text=True).strip())
    start = time.monotonic()
    stamp = datetime.now(timezone.utc).isoformat()
    stop = start + 1080
    toy(build, env, out, stop)
    if args.controls:
        return
    rows, groups = builder(repo)
    runs = []
    dump(out/"proposals.json", rows)
    print(len(rows), "proposals frozen before evaluation", flush=True)
    # Preserve completed sides if the overall cap is reached inside a group.
    # The original run's metadata was recovered from its console transcript.
    interrupted = False
    for (group, side), trials in sorted(groups.items()):
        try:
            proof, info = evaluate(build, env, group, trials, stop)
        except TimeoutError:
            interrupted = True
            break
        runs.extend(dict(side=side, **r) for r in info)
        for k, details in proof.items():
            rows[k][side] = details
        write_logs(out/"logs.json.gz", rows)
        print(group, side, len(trials), [r["seconds"] for r in info], flush=True)
    interrupted = interrupted or time.monotonic() > stop
    if interrupted:
        (out/"timeout.txt").write_text("TimeoutError: search deadline\n")
        write_logs(out/"logs.json.gz", rows)
    dump(out/"run.json", dict(start=stamp, seconds=round(time.monotonic()-start, 3), version=ver,
                              groups=runs, workers=1, lean_threads=1, interrupted=interrupted, limit=1080,
                              manifest=digest((build/"lake-manifest.json").read_bytes())))


if __name__ == "__main__":
    main()
