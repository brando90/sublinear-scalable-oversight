"""Rerun the original declarations unchanged in isolated Lean command states."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parents[1]
ORIGINAL, = HERE.parent.glob("24_*")
sys.path.insert(0, str(ORIGINAL/"scripts"))
from inventory import digest, freeze
from certificates import generate, load_task, render
from run import receipts, dump, result

DRIVER = HERE/"scripts/Batch.lean"
GENERATOR = ORIGINAL/"scripts/certificates.py"


def decimal_fields(sig, test):
    changed = []
    def parse(field, x, t):
        if t in ("Nat", "Int") and isinstance(x, str) and re.fullmatch("[+-]?[0-9]+", x):
            assert t == "Int" or int(x) >= 0
            changed.append([field, x, int(x)])
            return int(x)
        return x
    for p in sig["parameters"]:
        k = p["param_name"]
        test["input"][k] = parse(k, test["input"][k], p["param_type"])
    test["expected"] = parse("expected", test["expected"], sig["return_type"])
    test["unexpected"][0] = parse("unexpected[0]", test["unexpected"][0], sig["return_type"])
    return changed


def sources(repo, rec):
    source, sig, test, proof = load_task(repo, rec)
    converted = decimal_fields(sig, test)
    return generate(source, sig, test, proof), converted


def header(src):
    modules = re.findall(r"^import (\S+)$", src, re.M)
    assert modules in (["Lean"], ["Mathlib"])
    return modules[0]


def batch(build, env, group, inputs, limit):
    driver = DRIVER.read_text().replace("import Lean\n", f"import {group}\n", 1)
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        (tmp/"Replay.lean").write_text(driver)
        (tmp/"ids").write_text("".join(k+"\n" for k in inputs))
        for k, s in inputs.items():
            assert header(s) == group and re.fullmatch(r"\w+", k)
            (tmp/(k+".lean")).write_text(re.sub(r"^import \S+$", "", s, flags=re.M))
        start = time.monotonic()
        try:
            p = subprocess.run(["lean", "-j1", str(tmp/"Replay.lean")], cwd=build, text=True,
                               env=dict(env, REPLAY_DIR=work), timeout=limit,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if p.returncode:
                raise RuntimeError(p.stdout[:2000])
            code = 0
        except subprocess.TimeoutExpired:
            code = 124
        stats = dict(group=group, code=code, size=len(inputs), seconds=round(time.monotonic()-start, 3),
                     driver=digest(driver.encode()))
        outputs = {}
        for k, s in inputs.items():
            if code == 124:
                log = dict(id=k, code=124, log="", ms=None)
            else:
                log = json.loads((tmp/(k+".json")).read_text())
            assert log.pop("id") == k
            outputs[k] = dict(**log, sha256=digest(s.encode()))
        return outputs, stats


def evaluate(build, env, group, tasks, stop):
    runs = []
    records = {k: {"attempted": list(p[1])} for k, p in tasks.items()}
    for phase in ("probe", "replay"):
        field = "attempted" if phase == "probe" else "selected"
        text = {k: render(*p, records[k][field]) for k, p in tasks.items() if records[k][field]}
        if not text:
            for row in records.values():
                row.update(replay=None, proved={})
            break
        seconds = min(240, stop-time.monotonic())
        if seconds <= 0:
            raise TimeoutError("Study interrupted")
        logs, run = batch(build, env, group, text, seconds)
        runs.append(dict(phase=phase, **run))
        for k, row in records.items():
            log = row[phase] = logs.get(k)
            proof = receipts(log["log"]) if log else {}
            if phase == "probe":
                row["selected"] = [key for key in row[field] if key in proof]
            elif log and log["code"] == 0 and "sorry" not in log["log"]:
                assert set(row["selected"]) == proof.keys()
                row["proved"] = proof
            else:
                row["proved"] = {}
    return records, runs


def controls(build, env, out, stop):
    src = """def foo_precond (x : Nat) := x < 9
def foo (x : Nat) (_h : foo_precond x) := x
def foo_postcond (x y : Nat) (_h : foo_precond x) := y = x ∧ y < 10
-- !benchmark @start proof_aux
theorem foo_spec_satisfied (x : Nat) (h : foo_precond x) :
    foo_postcond x (foo x h) h := ⟨rfl, Nat.lt_trans h (by decide)⟩
"""
    sig = dict(name="foo", parameters=[dict(param_name="x", param_type="Nat")], return_type="Nat")
    def sample(source=src, x=2):
        test = dict(input=dict(x=x), expected=str(x), unexpected=["4"])
        assert len(decimal_fields(sig, test)) == 2
        return generate(source, sig, test, True)
    tasks = sample()
    base, goals = tasks["universal"]
    tasks["retained_error"] = (base.replace("else foo u0 hh", "else 22"),
                               {k: goals[k] for k in ["preserve", "retain"]})
    tasks["outside"] = sample(x=10)["point"]
    tasks["legal"] = sample(src.replace("y = x ∧", "(y = x ∨ y = 4) ∧")
                           .replace("⟨rfl,", "⟨Or.inl rfl,"))["point"]
    tasks["admitted"] = ("import Lean\n", {"fake": "theorem w24fake : False := by sorry"})
    tasks["first"] = ("import Lean\ndef checkpoint26 := 17\n",
                      {"first": "theorem w24first : checkpoint26 = 17 := rfl"})
    tasks["second"] = ("import Lean\nset_option autoImplicit false\n", {"second": "theorem w24second : checkpoint26 = 17 := rfl"})
    cases, stats = evaluate(build, env, "Lean", tasks, stop)
    dump(out/"controls.json", cases)
    expected = dict(universal={"preserve", "retain", "outer", "drop"},
                    point={"domain", "expected", "different", "violation", "reject"},
                    retained_error=set(), outside=set(), legal={"domain", "expected", "different"},
                    admitted=set(), first={"first"}, second=set())
    for k, keys in expected.items():
        assert set(cases[k]["proved"]) == keys, (k, cases[k])
    assert "unknown identifier 'checkpoint26'" in cases["second"]["probe"]["log"]
    assert "type mismatch" in cases["retained_error"]["probe"]["log"]
    assert "sorryAx" in cases["admitted"]["probe"]["log"]
    print("Six controls passed", stats, flush=True)


def main():
    api = argparse.ArgumentParser()
    api.add_argument("repo", type=Path)
    api.add_argument("build", type=Path)
    api.add_argument("out", type=Path)
    api.add_argument("--controls", action="store_true")
    args = api.parse_args()
    build, out = args.build.resolve(), args.out
    out.mkdir(exist_ok=True, parents=True)
    version = subprocess.check_output(["lean", "--version"], cwd=build, text=True).strip()
    assert "4.18.0," in version and digest(GENERATOR.read_bytes()) == (
        "3621eb7e0f6dd562e29317c29c7b8d4b743cd49b95e0b4c9e05dddbd513f33d3")
    assert (args.repo/"lake-manifest.json").read_bytes() == (build/"lake-manifest.json").read_bytes()
    env = dict(os.environ, LEAN_PATH=subprocess.check_output(
        ["lake", "env", "printenv", "LEAN_PATH"], cwd=build, text=True).strip())
    panel = freeze(args.repo)
    assert panel == json.loads((ORIGINAL/"inventory.json").read_text())
    start = time.monotonic()
    stamp = datetime.now(timezone.utc).isoformat()
    controls(build, env, out, start+1200)
    if args.controls:
        return
    groups = defaultdict(dict)
    records = {}
    for rec in panel["tasks"]:
        key = rec["id"]
        assert not (out/(key+".json")).exists()
        data = records[key] = dict(id=key)
        try:
            cases, data["converted"] = sources(args.repo, rec)
        except (KeyError, ValueError, AssertionError, IndexError) as ex:
            data["extraction"] = str(type(ex))+" "+str(ex)
            continue
        for side, pair in cases.items():
            groups[header(pair[0]), side][key] = pair
    runs = []
    for (group, side), tasks in sorted(groups.items()):
        proofs, stats = evaluate(build, env, group, tasks, start+1200)
        runs.extend(dict(side=side, **r) for r in stats)
        print(group, side, stats, flush=True)
        for k, half in proofs.items():
            records[k][side] = half
            if all(part in records[k] for part in ("point", "universal")):
                records[k]["outcome"] = result(records[k])
                dump(out/(k+".json"), records[k])
    for k, data in records.items():
        if "extraction" in data:
            data["outcome"] = result(data)
            dump(out/(k+".json"), data)
    dump(out/"run.json", dict(start=stamp, seconds=round(time.monotonic()-start, 3),
                              version=version, groups=runs, workers=1, lean_threads=1,
                              manifest=digest((build/"lake-manifest.json").read_bytes())))


if __name__ == "__main__":
    main()
