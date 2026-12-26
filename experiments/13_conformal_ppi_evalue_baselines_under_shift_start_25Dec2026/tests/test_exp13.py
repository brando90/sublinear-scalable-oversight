"""Unit tests for Experiment 13 modern statistical baselines."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import numpy as np

EXP_DIR = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_exp13", EXP_DIR / "scripts/run_exp13.py")
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_kl_chernoff_bounds_monotone_and_valid() -> None:
    # Zero empirical rate with n=30, alpha=0.05/9: 1 - (1-p)^30 <= alpha => p = 1 - alpha^(1/30)
    u = mod.kl_chernoff_upper(0.0, 30, 0.05 / 9.0)
    exact = 1.0 - (0.05 / 9.0) ** (1.0 / 30.0)
    assert abs(u - exact) < 1e-4
    assert mod.kl_chernoff_lower(0.0, 30, 0.05) == 0.0
    assert mod.kl_chernoff_upper(1.0, 30, 0.05) == 1.0
    assert mod.kl_chernoff_upper(0.1, 20, 0.05) > mod.kl_chernoff_upper(0.1, 100, 0.05)


def test_evalue_supermartingale_under_null() -> None:
    # Under H0 (a <= a_hi), E[1 + lam*(Z - a_hi)] <= 1
    a_hi = 0.08
    lam = 0.90 / a_hi
    for a in [0.0, 0.02, 0.05, 0.08]:
        exp_factor = a * (1.0 + lam * (1.0 - a_hi)) + (1.0 - a) * (1.0 - lam * a_hi)
        assert exp_factor <= 1.0 + 1e-12
        assert 1.0 - lam * a_hi > 0.0


def test_exp13_receipts_present_and_consistent() -> None:
    s = json.loads((EXP_DIR / "results/summary.json").read_text())
    for key, expected_n in [("in_distribution_90", 90), ("cross_class_90", 90), ("p0_human_15", 15)]:
        for m in ["plugin", "item_cp", "task_rcps_bonf", "score_rect_t", "evalue_seq"]:
            entry = s[key][m]
            assert entry["n_total"] == expected_n
            assert entry["n_decided"] + entry["n_abstain"] == expected_n
            assert entry["n_pass"] + entry["n_fail"] == entry["n_decided"]
