#!/usr/bin/env python3
"""Second-stage, statement-only recovery. No source repairs and no new inference."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parents[1]
E21 = HERE.parent / "21_mathlib_contract_extraction_start_30Dec2026"
sys.path.insert(0, str(E21 / "scripts"))
import run_exp21 as base


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def failures(rows):
    return [r for r in rows if r["panel"] == "original" and r["status"] != "pass"]


class HeaderCompiler(base.Compiler):
    def __init__(self, packet, tmp):
        super().__init__(packet, tmp)
        for p in [HERE / "scripts/Headers22.lean", *sorted((HERE / "tests").glob("*.lean"))]:
            shutil.copy(p, tmp)
        rc, log, _ = self.run("Headers22", save=True)
        assert rc == 0 and "warning:" not in log, log
        rc, log, _ = self.run("Control")
        assert rc == 0 and log.count("does not depend on any axioms") == 4, log
        row, = base.tagged(log, "E22_OK ")
        assert row["levels"] == 1 and row["target"] == "Native.increment"
        assert row["linked"] == ["Native.hidden"] and not row["direct"]
        self.controls = log
        rc, log, _ = self.run("Missing")
        assert rc == 1 and "E21:inventory notInFile" in log and "E22_OK " not in log, log
        self.controls += log

    def recover(self, case, first):
        src = case["source"]
        digest = hashlib.sha256(src.encode()).hexdigest()
        assert first["sha256"] == digest and case["panel"] == first["panel"] == "original"
        assert first["status"] != "pass"
        module = "Header" + case["id"]
        imports = "\n".join(l for l in src.splitlines() if l.startswith("import "))
        assert imports.startswith("import Mathlib")
        (self.tmp / (module + ".txt")).write_text(src)
        args = json.dumps(case["python_entry"], ensure_ascii=False) + " " + json.dumps(case["names"], ensure_ascii=False)
        text = f'''{imports}
import Headers22
set_option maxHeartbeats 8000000
#headers22 "{module}.txt"
#extract22 {args}
#print axioms roundTrip22
'''
        (self.tmp / f"{module}.lean").write_text(text)
        rc, log, seconds = self.run(module, save=bool(case["export_id"]))
        row = dict(module=module, id=case["id"], task=case["task"], export_id=case["export_id"],
                   rc=rc, n=len(case["names"]), seconds=seconds, sha256=digest,
                   initial=first["status"], error_count=log.count("error:"))
        signals = base.tagged(log, "E22_OK ")
        reason = re.search(r"E2[12]:(\w+)", log)
        if rc == 124:
            row["status"] = "timeout"
        elif rc or "error:" in log or len(signals) != 1 or "'roundTrip22' " not in log:
            row["status"] = reason[1] if reason else "header_error"
        else:
            event, = signals
            assert len(event["inventory"]) == row["n"]
            assert set(event["direct"]) <= set(event["linked"]) <= set(event["inventory"])
            assert event["linked"] and set(event["axioms"]) <= {"propext", "Quot.sound", "Classical.choice"}
            row.update(**event, status="pass")
        return row

    def check_type(self, r, model, body):
        name = "Apply" + r["module"] + model
        code = f'import {r["module"]}\n{body}\n#accept22 f_bug\n'
        (self.tmp / f"{name}.lean").write_text(code)
        rc, log, seconds = self.run(name)
        events = base.tagged(log, "E22_TYPE ")
        result = dict(rc=rc, seconds=seconds, module=r["module"], model=model)
        if rc == 124:
            result["status"] = "timeout"
        elif rc or "error:" in log or len(events) != 1:
            result["status"] = "candidate_error"
        else:
            result.update(events[0], status="compatible" if events[0]["compatible"] else "type_mismatch")
        return result


def combine(ledger, out):
    orig = [r for r in read(ledger / "extraction.jsonl") if r["panel"] == "original"]
    second = read(out / "recovery.jsonl")
    assert len({r["id"] for r in orig}) == len(orig) == 100
    assert [r["id"] for r in failures(orig)] == [r["id"] for r in second]
    rec = {r["id"]: r for r in second}
    results = [rec.get(r["id"], r) for r in orig]
    forms = {}
    for path in (ledger / "types.jsonl", out / "types.jsonl"):
        for t in read(path):
            assert t["model"] not in forms.setdefault(t["module"], {})
            forms[t["module"]][t["model"]] = t["status"]
    candidates = {r["id"] for r in orig if r["module"] in forms}
    assert len(candidates) == 13
    joint = [r for r in results if r["id"] in candidates]
    for r in joint:
        if r["status"] == "pass":
            assert set(forms[r["module"]]) == set(base.MODELS)
    passed = lambda r: r["status"] == "pass"
    fit = lambda r: passed(r) and all(forms[r["module"]][m] == "compatible" for m in base.MODELS)
    gates = {}
    for name, rows, indicator, minimum in [
            ("H22a", second, passed, (len(second) + 1) // 2),
            ("H22b", results, passed, 80), ("H22c", joint, fit, 11)]:
        stats = base.interval(rows, indicator)
        gates[name] = dict(**stats, minimum=minimum,
                           verdict="SUPPORTED" if stats["count"] >= minimum else "NOT_SUPPORTED")
    info = dict(gates=gates, additional_links=sum(len(r.get("linked", [])) for r in second),
                additional_statements=sum(r["n"] for r in second if passed(r)))
    (out / "summary.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ttj", type=Path, default=Path.home() / "trustworthy-theorem-judges")
    p.add_argument("--ledger", type=Path, default=E21 / "results/census")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--combine-only", action="store_true")
    p.add_argument("--controls-only", action="store_true")
    p.add_argument("--stream", action="store_true", help="Consume the first-stage local ledger as written")
    args = p.parse_args()
    if args.combine_only:
        combine(args.ledger, args.out)
        return
    args.out.mkdir(parents=True, exist_ok=False)
    packet = next(args.ttj.glob("experiments/09_prepare*/rating_task_packet/main_rating_task"))
    with tempfile.TemporaryDirectory(prefix="headers22-") as temp:
        compiler = HeaderCompiler(packet, Path(temp))
        (args.out / "controls.txt").write_text(compiler.controls)
        print("Statement controls passed", flush=True)
        if args.controls_only:
            return
        lookup = {r["id"]: r for r in base.inputs(args.ttj, packet) if r["panel"] == "original"}
        seen = []
        recovered = []
        deadline = time.monotonic() + 45 * 60
        with (args.out / "recovery.jsonl").open("w") as out:
            while len(seen) < 100:
                data = (args.ledger / "extraction.jsonl").read_text()
                records = [json.loads(l) for l in data.splitlines(keepends=True) if l.endswith("\n")]
                orig = [r for r in records if r["panel"] == "original"]
                assert seen == orig[:len(seen)]
                for r in failures(orig[len(seen):]):
                    result = compiler.recover(lookup[r["id"]], r)
                    print(json.dumps(result, sort_keys=True, ensure_ascii=False), file=out, flush=True)
                    print(result["module"], result["initial"], result["status"], result["seconds"], flush=True)
                    recovered.append(result)
                seen = orig
                if len(seen) < 100:
                    if not args.stream or time.monotonic() >= deadline:
                        raise RuntimeError("Original cohort incomplete")
                    time.sleep(5)
        implementations = base.witnesses()
        with (args.out / "types.jsonl").open("w") as out:
            for row in recovered:
                if row["status"] != "pass":
                    continue
                for m, code in implementations.get(row["export_id"], {}).items():
                    t = compiler.check_type(row, m, code)
                    print(json.dumps(t, sort_keys=True, ensure_ascii=False), file=out, flush=True)
    if (args.ledger / "summary.json").exists():
        combine(args.ledger, args.out)
    else:
        print("Recovery complete. Run --combine-only when the original type ledger closes.")


if __name__ == "__main__":
    main()
