#!/usr/bin/env python3
"""Compile fixed inputs in a temporary directory. Never execute a model or Python candidate."""
from __future__ import annotations

import argparse
import concurrent.futures
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = Path(__file__).resolve().parents[1]
EXPS = HERE.parent
sys.path[:0] = [str(next(EXPS.glob(f"{i}_*")) / "scripts") for i in (16, 18)]
from verifier16 import identify_source_entry
from verifier18 import sanitize_lean_f_bug

SOURCE = "72999e91dc03d622d5edab7c2370d773b550be4d4125aad56a8f7b5c1549767b"
P11 = "a6426f95bb3228613e06f2d4f0401ea6ee6670756ac7f6de402145b9ba09b60c"
EXPORT = "74082a452035b5accb8db793557951241a762b85ec33d839689f0c16dcaa089e"
MATHLIB = "79e94a093aff4a60fb1b1f92d9681e407124c2ca"
MODELS = {
    "claude_opus_5_5": "8e403c397bf5fff46883faa3670fc13c3af5ef3178d5042bd0717b3ab63ef0af",
    "gemini4_neon_med": "73cc84a386695008ad2471364ca37b505d4de9e1528cfd5153fbb37506eb2a4b",
    "gpt6_astra": "6613d9fa56fedaaf74d9e69b3fb707cbf7b28068b8e208b6342aebfb297340dd",
}


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected input: {path.name}")
    return data.decode()


def check(cmd, cwd):
    return subprocess.check_output(cmd, cwd=cwd, text=True, timeout=120).strip()


def inputs(ttj, packet):
    root = next(ttj.glob("experiments/86_*/results"))
    orig = json.loads(pinned(root / "stage1_wild100_untruncated.json", SOURCE))["items"]
    subset = {r["item_id"] for r in json.loads(pinned(root / "wild_slice40.json", P11))}
    exported = json.loads(pinned(next(EXPS.glob("18_*/results/wild_multithm_26_strict.json")), EXPORT))
    by_id = {r["source_item_id"]: r for r in exported}
    assert len(orig) == len({r["item_id"] for r in orig}) == 100
    assert len(exported) == len(by_id) == 26 and len(subset) == 40 and not subset.intersection(by_id)
    cases = []
    for meta in orig:
        ident = meta["item_id"]
        source = pinned(packet / meta["candidate_file"], meta["lean_sha256"])
        py = pinned(ttj / meta["py_file"], meta["py_sha256"])
        entry, _ = identify_source_entry(py)
        shared = dict(id=ident.split("__")[-1], task=meta["task"], p11=ident in subset,
                      python_entry=entry or "", export_id=by_id[ident]["item_id"] if ident in by_id else None)
        cases.append(dict(**shared, panel="original", names=meta["theorem_names"], source=source))
        if ident in by_id:
            rec = by_id[ident]
            assert meta["task"] == rec["task"]
            cases.append(dict(**shared, panel="export", names=rec["theorem_names"],
                              source="import Mathlib\n" + rec["lean_signatures"]))
    assert len(cases) == 126 and sum(c["p11"] for c in cases) == 40
    return sorted(cases, key=lambda c: (c["panel"] != "original", c["id"]))


def witnesses():
    # Load only *after* the predicates have been constructed, in another compiler process.
    files = next(EXPS.glob("19_*/results"))
    out = {}
    for model, digest in MODELS.items():
        data = pinned(files / f"live19_p13b_contract_witness_{model}.jsonl", digest)
        for row in map(json.loads, data.splitlines()):
            if row["y"] != 1:
                continue
            assert row["flagged"] and row["model"] == model and row["dataset_sha256"] == EXPORT
            body = row["parsed"]["f_bug_lean"].strip()
            assert sanitize_lean_f_bug(body)[0]
            out.setdefault(row["item_id"], {})[model] = body
    assert len(out) == 13 and all(set(v) == set(MODELS) for v in out.values())
    return out


def tagged(log, tag):
    return [json.loads(line[len(tag):]) for line in log.splitlines() if line.startswith(tag)]


class Compiler:
    def __init__(self, packet, tmp):
        self.tmp = tmp
        self.version = check(["lean", "--version"], packet)
        assert "version 4.22.0," in self.version
        assert check(["git", "rev-parse", "HEAD"], packet / ".lake/packages/mathlib") == MATHLIB
        self.env = dict(os.environ, LEAN_PATH=str(tmp) + os.pathsep +
                        check(["lake", "env", "printenv", "LEAN_PATH"], packet),
                        ELAN_TOOLCHAIN="leanprover/lean4:v4.22.0")
        shutil.copy(HERE / "scripts/Extract21.lean", tmp)
        shutil.copy(HERE / "tests/Controls.lean", tmp)
        rc, log, _ = self.run("Extract21", save=True)
        if rc or "warning:" in log:
            raise RuntimeError(log)
        rc, log, _ = self.run("Controls")
        assert rc == 0 and log.count("does not depend on any axioms") == 3, log
        test, = tagged(log, "E21_OK ")
        assert test["target"] == "Foo.base" and test["entry"] == "Foo.prog"
        assert test["direct"] == ["Foo.direct"] and test["linked"] == ["Foo.obligation", "Foo.direct"]
        assert [r["compatible"] for r in tagged(log, "E21_TYPE ")] == [True, True, False]
        self.controls = log
        print("Controls passed", flush=True)

    def run(self, module, save=False):
        args = ["lean", "-j1", "-R", ".", module + ".lean"]
        if save:
            args.extend(["-o", module + ".olean"])
        start = time.monotonic()
        try:
            r = subprocess.run(args, cwd=self.tmp, env=self.env, timeout=120,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        except subprocess.TimeoutExpired:
            return 124, "", round(time.monotonic() - start, 3)
        if r.returncode and os.environ.get("E21_DIAGNOSTICS"):
            (Path(os.environ["E21_DIAGNOSTICS"]) / (module + ".txt")).write_text(r.stdout)
        return r.returncode, r.stdout, round(time.monotonic() - start, 3)

    def extract(self, case):
        module = case["panel"].capitalize() + case["id"]
        names = case["names"]
        src = case["source"]
        assert src.startswith("import Mathlib\n")
        text = src.replace("import Mathlib\n", "import Mathlib\nimport Extract21\n", 1)
        args = json.dumps(case["python_entry"], ensure_ascii=False) + " " + json.dumps(names, ensure_ascii=False)
        text += f"\n\nset_option maxHeartbeats 4000000 in\n#extract21 {args}\n#print axioms roundTrip21\n"
        (self.tmp / f"{module}.lean").write_text(text)
        rc, log, seconds = self.run(module, save=bool(case["export_id"]))
        row = {k: v for k, v in case.items() if k not in ("source", "names")}
        row.update(module=module, n=len(names), sha256=sha256(src.encode()).hexdigest(),
                   seconds=seconds, rc=rc)
        events = tagged(log, "E21_OK ")
        errors = re.findall(r":(\d+):\d+: error: ([^\n]*)", log)
        row["error_count"] = log.count("error:")
        # Keep diagnostic locations, never reproduce source or private text.
        if errors:
            row["first_error_line"] = int(errors[0][0])
        match = re.search(r"E21:(\w+)", log)
        if rc == 124:
            row["status"] = "timeout"
        elif errors and int(errors[0][0]) <= len(text.splitlines()) - 3:
            row["status"] = "source_error"
        elif rc or "error:" in log or len(events) != 1 or "'roundTrip21' " not in log:
            row["status"] = match[1] if match else "compile_error"
        else:
            record, = events
            assert len(record["inventory"]) == len(names)
            assert set(record["direct"]) <= set(record["linked"]) <= set(record["inventory"])
            assert record["linked"] and set(record["axioms"]) <= {"propext", "Quot.sound", "Classical.choice"}
            row.update(record, status="pass")
        return row

    def candidate(self, job):
        row, model, body = job
        if row["status"] != "pass":
            return {"status": "extraction_failed"}
        name = "Try" + row["module"] + model
        code = f'import {row["module"]}\n{body}\n#accept21 f_bug\n'
        (self.tmp / f"{name}.lean").write_text(code)
        rc, log, seconds = self.run(name)
        results = tagged(log, "E21_TYPE ")
        result = dict(rc=rc, seconds=seconds)
        if rc == 124:
            result["status"] = "timeout"
        elif rc or "error:" in log or len(results) != 1:
            result["status"] = "candidate_error"
        else:
            result.update(results[0], status="compatible" if results[0]["compatible"] else "type_mismatch")
        return result


def interval(rows, indicator):
    by_task = {}
    for r in rows:
        by_task.setdefault(r["task"], []).append(int(indicator(r)))
    tasks = [by_task[k] for k in sorted(by_task)]
    totals = np.array([[sum(xs), len(xs)] for xs in tasks])
    idx = np.random.default_rng(20261230).integers(len(tasks), size=(10000, len(tasks)))
    sample = totals[idx].sum(axis=1)
    lo, hi = np.quantile(sample[:, 0] / sample[:, 1], [0.025, 0.975], method="linear")
    return dict(count=int(totals[:, 0].sum()), n=len(rows), tasks=len(tasks), ci95=[float(lo), float(hi)])


def summary(rows):
    assert len({(r["id"], r["panel"]) for r in rows}) == len(rows) == 126
    orig = [r for r in rows if r["panel"] == "original"]
    exp = [r for r in rows if r["panel"] == "export"]
    paired = [r for r in orig if "candidates" in r]
    assert (len(orig), len(exp), len(paired)) == (100, 26, 13)
    assert len({r["task"] for r in paired}) == 13
    assert {r["id"] for r in exp if "candidates" in r} == {r["id"] for r in paired}
    passed = lambda r: r["status"] == "pass"
    gain = lambda r: passed(r) and len(r["linked"]) > len(r["direct"])
    fits = lambda r: all(r["candidates"][m]["status"] == "compatible" for m in MODELS)
    out = {}
    for key, sample, metric, threshold in [
            ("H21a", orig, passed, 80), ("H21b", orig, gain, 25),
            ("H21c", paired, fits, 11), ("H21d", exp, passed, 21)]:
        result = interval(sample, metric)
        verdict = "SUPPORTED" if result["count"] >= threshold else "NOT_SUPPORTED"
        out[key] = dict(**result, minimum=threshold, verdict=verdict)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ttj", type=Path, default=Path.home() / "trustworthy-theorem-judges")
    p.add_argument("--out", type=Path, required=True, help="New output directory")
    p.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    p.add_argument("--controls-only", action="store_true")
    p.add_argument("--resume-cache", type=Path, help="Own interrupted temporary directory, before types")
    args = p.parse_args()
    packet = next(args.ttj.glob("experiments/09_prepare*/rating_task_packet/main_rating_task"))
    args.out.mkdir(parents=True, exist_ok=bool(args.resume_cache))
    with tempfile.TemporaryDirectory(prefix="contracts21-") as temp:
        compiler = Compiler(packet, Path(temp))
        (args.out / "controls.txt").write_text(compiler.controls)
        if args.controls_only:
            return
        inputs_all = inputs(args.ttj, packet)
        start = time.monotonic()
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            rows = []
            ledger = args.out / "extraction.jsonl"
            if args.resume_cache:
                assert not (args.out / "types.jsonl").exists()
                assert (args.resume_cache / "Extract21.lean").read_bytes() == (Path(temp) / "Extract21.lean").read_bytes()
                rows = [json.loads(line) for line in ledger.read_text().splitlines()]
                for case, r in zip(inputs_all[:len(rows)], rows, strict=True):
                    assert (case["id"], case["panel"]) == (r["id"], r["panel"])
                    assert sha256(case["source"].encode()).hexdigest() == r["sha256"]
                    if r["export_id"] and r["status"] == "pass":
                        shutil.copy(args.resume_cache / (r["module"] + ".olean"), temp)
                print("Continuing after", len(rows), "fixed rows", flush=True)
            resumed = len(rows)
            with ledger.open("a") as f:
                for row in pool.map(compiler.extract, inputs_all[resumed:]):
                    print(json.dumps(row, sort_keys=True, ensure_ascii=False), file=f, flush=True)
                    print(len(rows) + 1, row["module"], row["status"], row["seconds"], flush=True)
                    rows.append(row)
            mutants = witnesses()
            jobs = [(r, m, body) for r in rows for m, body in mutants.get(r["export_id"], {}).items()]
            assert len(jobs) == 78
            with (args.out / "types.jsonl").open("w") as f:
                for (row, model, _), result in zip(jobs, pool.map(compiler.candidate, jobs), strict=True):
                    row.setdefault("candidates", {})[model] = result
                    print(json.dumps(dict(module=row["module"], model=model, **result),
                                     sort_keys=True, ensure_ascii=False), file=f, flush=True)
        info = dict(resumed_after=resumed, seconds=round(time.monotonic() - start, 3), workers=args.workers, lean=compiler.version,
                    mathlib=MATHLIB, numpy=np.__version__, python=platform.python_version(),
                    cpu=platform.machine(), gates=summary(rows))
        (args.out / "summary.json").write_text(json.dumps(info, indent=2) + "\n")
        print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
