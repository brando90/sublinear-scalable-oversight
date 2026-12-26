"""Unit tests for Experiment 15 measured cost ratios and live Prospective-30 benchmark."""
from __future__ import annotations

import json
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]


def test_prospective30_gt_certified() -> None:
    bank = json.loads((EXP_DIR / "results/prospective30_bank.json").read_text())
    gt = json.loads((EXP_DIR / "results/prospective30_gt_receipts.json").read_text())
    assert len(bank) == 30
    assert len(gt) == 30
    assert all(r["verified"] for r in gt)
    assert sum(1 for r in bank if r["y"] == 1) == 10
    assert sum(1 for r in bank if r["y"] == 0) == 20


def test_measured_costs_and_live_receipts() -> None:
    s = json.loads((EXP_DIR / "results/summary.json").read_text())
    assert len(s["frozen_measured_costs"]) >= 6
    assert 1.0 <= s["w_frozen_median"] < 5.0
    for judge in ["agy_gemini4", "codex_gpt6_astra"]:
        j = s["live_prospective_30"][judge]
        assert j["n_items"] == 30
        assert j["n_clean"] == 10
        assert j["n_defective"] == 20
        # Mechanical Lean 4.36.0 verification MUST enforce 0/10 clean false positives!
        assert j["witness_fp"] == 0
        assert j["witness_fpr"] == 0.0
