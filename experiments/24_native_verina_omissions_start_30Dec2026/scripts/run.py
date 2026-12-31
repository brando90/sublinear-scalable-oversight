"""Execute two independent Lean checks per candidate and save clean replays."""
import argparse
import concurrent.futures
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile
import time

from certificates import generate, load_task, render
from inventory import digest, freeze, HERE

ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def receipts(log):
    found = {}
    for key, axioms in re.findall(
        r"^'w24(\w+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])$", log, re.M
    ):
        names = [x.strip() for x in axioms.split(",") if x.strip()]
        if set(names) <= ALLOWED:
            assert key not in found
            found[key] = names
    return found


def compile_lean(build, env, src):
    with tempfile.TemporaryDirectory() as work:
        name = Path(work)/"Check.lean"
        name.write_text(src)
        start = time.monotonic()
        try:
            p = sp.run(["lean", "-j1", str(name)], cwd=build, env=env, text=True,
                       stdout=sp.PIPE, stderr=sp.STDOUT, timeout=90)
            log, code = p.stdout, p.returncode
        except sp.TimeoutExpired as exc:
            log, code = (exc.stdout or b"").decode(errors="replace"), 124
        log = log.replace(str(name), "Check.lean").replace(str(build), "<build>").strip()
        return dict(code=code, seconds=round(time.monotonic()-start, 3), log=log,
                    sha256=digest(src.encode()))


def run_half(build, env, pair):
    prefix, claims = pair
    probe = compile_lean(build, env, render(prefix, claims, claims))
    keys = [k for k in claims if k in receipts(probe["log"])] if probe["code"] in (0, 1) else []
    # Only count declarations recompiled in a file with no failed goals.
    replay = compile_lean(build, env, render(prefix, claims, keys)) if keys else None
    good = {}
    if replay and replay["code"] == 0 and "sorry" not in replay["log"]:
        good = receipts(replay["log"])
        assert set(good) == set(keys)
    return dict(attempted=list(claims), selected=keys, proved=good, probe=probe, replay=replay)


def result(row):
    u = row.get("universal", {}).get("proved", {})
    p = row.get("point", {}).get("proved", {})
    independent = {"domain", "expected", "different", "violation"} <= p.keys()
    return dict(independent=independent, certified=independent and "retain" in u,
                flag=independent and "intact" in u, reject="reject" in p,
                conditional=independent and "preserve" in u,
                conjunct=independent and "drop" in u and "outer" in u)


def toy(build, env):
    # Q(x,y) := y = x ∧ y < 20 on x < 10. At x = 1 change 1 to 3.
    src = """def demo_precond (x : Nat) : Prop := x < 10
def demo (x : Nat) (_h : demo_precond x) : Nat := x
def demo_postcond (x y : Nat) (_h : demo_precond x) : Prop := y = x ∧ y < 20
-- !benchmark @start proof_aux
theorem demo_spec_satisfied (x : Nat) (h : demo_precond x) :
    demo_postcond x (demo x h) h := ⟨rfl, Nat.lt_trans h (by decide)⟩
"""
    sig = dict(name="demo", parameters=[dict(param_name="x", param_type="Nat")], return_type="Nat")

    def parts(source=src, x=1):
        return generate(source, sig, dict(input=dict(x=x), expected=x, unexpected=[3]), True)

    def one(pair):
        return run_half(build, env, pair)

    cases = parts()
    bad, goals = cases["universal"]
    checks = {k: one(v) for k, v in cases.items()}
    checks["retained_error"] = one((bad.replace("else demo u0 hh", "else 12"),
                                    {"preserve": goals["preserve"], "retain": goals["retain"]}))
    checks["outside"] = one(parts(x=10)["point"])
    checks["legal"] = one(parts(src.replace("y = x ∧ y < 20", "(y = x ∨ y = 3) ∧ y < 20")
                               .replace("⟨rfl,", "⟨Or.inl rfl,"))["point"])
    checks["admitted"] = one(("import Lean\n", {"fake": "theorem w24fake : False := by sorry"}))
    def valid(k):
        return checks[k]["proved"].keys()
    assert valid("universal") == {"preserve", "retain", "outer", "drop"}, checks["universal"]
    assert valid("point") == {"domain", "expected", "different", "violation", "reject"}, checks["point"]
    assert not valid("retained_error") and "error:" in checks["retained_error"]["probe"]["log"]
    assert not valid("outside") and "error:" in checks["outside"]["probe"]["log"]
    assert valid("legal") == {"domain", "expected", "different"}, checks["legal"]
    assert not valid("admitted") and "sorryAx" in checks["admitted"]["probe"]["log"]
    return checks


def dump(p, data):
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("build", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--controls", action="store_true")
    args = ap.parse_args()
    build, out = args.build.resolve(), args.out
    out.mkdir(exist_ok=True, parents=True)
    version = sp.check_output(["lean", "--version"], cwd=build, text=True).strip()
    assert "version 4.18.0," in version
    assert (args.repo/"lake-manifest.json").read_bytes() == (build/"lake-manifest.json").read_bytes()
    env = dict(os.environ, LEAN_PATH=sp.check_output(
        ["lake", "env", "printenv", "LEAN_PATH"], cwd=build, text=True).strip())
    panel = freeze(args.repo)
    assert panel == json.loads((HERE/"inventory.json").read_text())
    if args.controls:
        dump(out/"controls.json", toy(build, env))
        print("All five controls passed")
        return
    assert (out/"controls.json").exists()
    start = time.monotonic()
    stamp = datetime.now(timezone.utc).isoformat()

    def process(row):
        if time.monotonic()-start > 1430:
            return
        dest = out/(row["id"]+".json")
        if dest.exists():
            raise FileExistsError(dest)
        data = {"id": row["id"]}
        try:
            cases = generate(*load_task(args.repo, row))
        except (KeyError, AssertionError, ValueError, IndexError) as error:
            data["extraction"] = type(error).__name__ + ": " + str(error)
        else:
            for name, pair in cases.items():
                data[name] = run_half(build, env, pair)
        data["outcome"] = result(data)
        dump(dest, data)
        print(row["id"], [k for k, v in data["outcome"].items() if v], flush=True)

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(process, panel["tasks"]))
    dump(out/"run.json", dict(start=stamp, seconds=round(time.monotonic()-start, 3),
                              version=version, workers=3, lean_threads=1, timeout=90,
                              manifest=digest((build/"lake-manifest.json").read_bytes())))


if __name__ == "__main__":
    main()
