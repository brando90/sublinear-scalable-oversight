"""Unit tests for Experiment 15 measured cost ratios, hardened Lean verifier, and blinded Prospective-30."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_exp15_live", EXP_DIR / "scripts/run_exp15_live.py")
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_prospective30_gt_certified() -> None:
    bank = json.loads((EXP_DIR / "results/prospective30_bank.json").read_text())
    gt = json.loads((EXP_DIR / "results/prospective30_gt_receipts.json").read_text())
    assert len(bank) == 30
    assert len(gt) == 30
    assert all(r["verified"] for r in gt)
    assert sum(1 for r in bank if r["y"] == 1) == 10
    assert sum(1 for r in bank if r["y"] == 0) == 20


def test_verifier_blocks_exit_directive_bypass() -> None:
    """Regression test for Stage 3B Codex C1: `#exit` injection MUST be rejected."""
    bank = json.loads((EXP_DIR / "results/prospective30_bank.json").read_text())
    relu_clean = next(it for it in bank if it["item_id"] == "p12_relu_int__clean")
    exploit = {"verdict": "incomplete", "f_bug_lean": "fn_ref\n#exit\n", "diff_input": "0"}
    ok, _, reason, _ = mod.verify_witness_in_lean(relu_clean, exploit)
    assert ok is False
    assert reason == "rejected_unsafe_token"
    # Even if #check_axioms_output sees an empty Lean output with rc=0, it MUST fail
    assert mod._check_axioms_output("", ["judge_inc_sat", "judge_inc_diff"]) is False
    assert mod._check_axioms_output("'judge_inc_sat' depends on axioms: [sorryAx]", ["judge_inc_sat"]) is False
    assert mod._check_axioms_output(
        "'judge_inc_sat' depends on axioms: [propext, Quot.sound]\n'judge_inc_diff' does not depend on any axioms",
        ["judge_inc_sat", "judge_inc_diff"],
    ) is True


def test_measured_costs_and_live_receipts() -> None:
    s = json.loads((EXP_DIR / "results/summary.json").read_text())
    assert len(s["frozen_measured_costs"]) >= 7
    assert 1.0 <= s["w_p10_wall_median"] < 2.0
    assert s["w_frozen_char_max"] > 5.0
    for judge in ["gemini4_neon_med", "gpt6_astra"]:
        j = s["live_prospective_30"][judge]
        assert j["n_items"] == 30
        assert j["n_clean"] == 10
        assert j["n_defective"] == 20
        assert j["witness_fp"] == 0
        assert j["witness_fpr"] == 0.0
        # Verify replayable raw receipts are saved
        lines = (EXP_DIR / f"results/preds_live_{judge}.jsonl").read_text().splitlines()
        assert len(lines) == 30
        sample = json.loads(lines[0])
        assert "witness_raw" in sample and "scalar_raw" in sample and "lean_out_full" in sample
