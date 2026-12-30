"""Check control receipts, pairing and selection without a Mathlib installation."""
import importlib.util
import json
from pathlib import Path

import pytest

EXP = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("headers22", EXP / "scripts/run_exp22.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)


def test_statement_controls():
    log = (EXP / "results/census/controls.txt").read_text()
    e, = run.base.tagged(log, "E22_OK ")
    assert e["levels"] == 1 and e["target"] == "Native.increment"
    assert e["linked"] == ["Native.hidden"] and e["direct"] == []
    assert log.count("does not depend on any axioms") == 4
    assert "Missing.lean:" in log and "E21:inventory notInFile" in log
    assert run.base.tagged(log, "E22_TYPE ")[0]["compatible"]


def test_recovery_keeps_timeouts_and_excludes_exports():
    rs = [dict(panel=p, status=s) for p in ("original", "export") for s in ("pass", "timeout", "inventory")]
    assert run.failures(rs) == rs[1:3]


def test_recovery_denominator_and_three_way_pairing(tmp_path):
    def dump(path, rows):
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    out = tmp_path / "out"
    out.mkdir()
    org = [dict(id=i, module=str(i), task=i, panel="original", status="pass" if i >= 40 else "timeout")
           for i in range(100)]
    rec = [dict(id=i, module=f"H{i}", task=i, status="pass" if i < 20 else "inventory", n=1)
           for i in range(40)]
    def types(prefix, status):
        return [dict(module=prefix + str(i), model=m, status=status) for i in range(13) for m in run.base.MODELS]
    dump(tmp_path / "extraction.jsonl", org)
    dump(tmp_path / "types.jsonl", types("", "extraction_failed"))
    rows = types("H", "compatible")
    rows[0]["status"] = rows[3]["status"] = "type_mismatch"
    dump(out / "types.jsonl", rows)
    dump(out / "recovery.jsonl", rec)
    run.combine(tmp_path, out)
    g = json.loads((out / "summary.json").read_text())["gates"]
    assert [(v["count"], v["n"]) for v in g.values()] == [(20, 40), (80, 100), (11, 13)]
    assert all(v["verdict"] == "SUPPORTED" for v in g.values())
    dump(out / "types.jsonl", rows[:-1])
    with pytest.raises(AssertionError):
        run.combine(tmp_path, out)
    dump(out / "recovery.jsonl", rec[:-1])
    with pytest.raises(AssertionError):
        run.combine(tmp_path, out)
