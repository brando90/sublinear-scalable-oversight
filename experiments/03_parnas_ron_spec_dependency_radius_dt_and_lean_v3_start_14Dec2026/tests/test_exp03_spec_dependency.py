"""Deterministic tests for Experiment 03 (03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026)."""

from __future__ import annotations

import json
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent.parent


def ball_bound(delta: int, r: int) -> int:
    val = 1
    for _ in range(r):
        val = 1 + delta * val
    return val


def test_exact_local_ball_identities() -> None:
    for r in range(8):
        assert ball_bound(1, r) == r + 1
    for delta in (2, 3, 5, 10):
        for r in range(6):
            assert (delta - 1) * ball_bound(delta, r) + 1 == delta ** (r + 1)
    assert ball_bound(3, 2) == 13


def test_lean_v3_receipt_passed_core_axioms_only() -> None:
    rec = json.loads((EXP_DIR / "results" / "lean_v3_check_receipt.json").read_text())
    assert rec["outcome"] == "passed"
    assert rec["problems"] == []
    assert len(rec["declarations"]) == 9
    for decl, axioms in rec["axioms"].items():
        assert set(axioms) <= {"propext", "Classical.choice", "Quot.sound"}, f"{decl}: {axioms}"


def test_exp03_empirical_receipts_and_figure() -> None:
    prov = json.loads((EXP_DIR / "results" / "input_provenance.json").read_text())
    assert prov["gold_n_files"] == 896
    assert prov["agent_n_files"] == 368

    res = json.loads((EXP_DIR / "results" / "exp03_spec_dependency_results.json").read_text())
    assert res["gold"]["n_files"] == 896
    assert res["gold"]["total_theorems"] > 4000
    assert res["gold"]["dt_a1_within_file_verdict"] == "FALSIFIED"
    assert res["gold"]["dt_a1_hierarchical_corpus_verdict"] == "SUPPORTED"
    assert res["agent"]["n_files"] == 368
    assert res["agent"]["dt_a1_within_file_verdict"] == "FALSIFIED"
    assert res["agent"]["dt_a1_hierarchical_corpus_verdict"] == "SUPPORTED"

    fig = EXP_DIR / "figures" / "exp03_spec_dependency_radius.png"
    assert fig.exists() and fig.stat().st_size > 10_000
