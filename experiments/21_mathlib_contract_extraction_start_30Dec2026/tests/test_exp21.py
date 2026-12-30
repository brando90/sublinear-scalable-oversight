"""Regression checks for the four frozen decisions. No external corpus needed."""
import importlib.util
import json
from pathlib import Path

import pytest

EXP = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("contracts21", EXP / "scripts/run_exp21.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)


def test_lean_controls():
    log = (EXP / "results/census/controls.txt").read_text()
    contract, = run.tagged(log, "E21_OK ")
    assert contract == dict(entry="Foo.prog", target="Foo.base", target_type="Nat → Nat",
                            inventory=["Foo.obligation", "Foo.unrelated", "Foo.direct"],
                            direct=["Foo.direct"], linked=["Foo.obligation", "Foo.direct"], axioms=[])
    assert [r["compatible"] for r in run.tagged(log, "E21_TYPE ")] == [True, True, False]
    for name in ("roundTrip21", "accepts", "rejects"):
        assert f"'{name}' does not depend on any axioms" in log


def test_cluster_weighting():
    clustered = [dict(task="a", value=int(i < 2)) for i in range(4)]
    assert run.interval(clustered, lambda r: r["value"]) == dict(count=2, n=4, tasks=1, ci95=[0.5, 0.5])


def test_sha_guard(tmp_path):
    f = tmp_path / "file"
    f.write_text("tamper")
    with pytest.raises(ValueError):
        run.pinned(f, run.SOURCE)


def test_gates_at_cutoff_and_one_below():
    for missing in (0, 1):
        rows = []
        for panel, size, gate in (("original", 100, 80), ("export", 26, 21)):
            for i in range(size):
                row = dict(panel=panel, id=str(i), task=str(i % 13), direct=[],
                           linked=["x"] if i < 25 - missing else [],
                           status="pass" if i < gate - missing else "timeout")
                if i < 13:
                    row["candidates"] = {m: {"status": "compatible"} for m in run.MODELS}
                    if i >= 11 - missing:
                        row["candidates"]["gpt6_astra"]["status"] = "type_mismatch"
                rows.append(row)
        gates = run.summary(rows)
        assert [g["count"] for g in gates.values()] == [x - missing for x in (80, 25, 11, 21)]
        assert {g["verdict"] for g in gates.values()} == {"NOT_SUPPORTED" if missing else "SUPPORTED"}
        with pytest.raises(AssertionError):
            run.summary(rows[:-1] + rows[:1])
