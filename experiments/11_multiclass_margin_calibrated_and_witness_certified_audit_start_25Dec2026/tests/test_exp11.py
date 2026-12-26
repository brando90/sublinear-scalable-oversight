"""Deterministic verification tests for Experiment 11 outputs."""
import csv
import json
import math
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"


def test_provenance_and_summary_present():
    prov = json.loads((RES_DIR / "input_provenance.json").read_text())
    assert len(prov) >= 25
    summary = json.loads((RES_DIR / "summary.json").read_text())
    assert summary["seed"] == 20261225
    assert summary["n_scalar_panels"] == 7
    assert summary["n_unique_scalar_items_opus"] == 826
    assert summary["a4_min_class_sens"] < 0.20
    assert summary["a5_max_panel_fpr"] > 0.50
    assert summary["a6_max_rho"] > 0.50
    assert summary["id_cv_cp_passed_folds"] > summary["id_cv_plugin_passed_folds"]
    assert summary["witness_structured_zero_fp"] is True


def test_witness_zero_fp_and_scaling_math():
    with (RES_DIR / "witness_recovery.csv").open() as f:
        rows = list(csv.DictReader(f))
    struct = [
        r for r in rows
        if r["panel"] in ("TTJ80_dual_witness_lean", "TTJ81_vb256_40multidomain", "TTJ85_hard_algorithmic")
        and r["auditor"] == "witness_certified"
    ]
    assert len(struct) == 9
    assert sum(int(r["n_val"]) for r in struct) == 282
    assert sum(int(r["fp"]) for r in struct) == 0

    with (RES_DIR / "witness_scaling.csv").open() as f:
        srows = list(csv.DictReader(f))
    by_eps = {float(r["eps"]): r for r in srows}
    assert int(by_eps[0.01]["q_witness_cp95_lo"]) == 310
    assert int(by_eps[0.01]["q_noisy_a005_s080"]) == 9776
    assert float(by_eps[0.01]["ratio_noisy_over_wit_lo"]) > 31.0
    assert int(by_eps[0.10]["q_plain_ttj81_cp95"]) == 1429
    assert int(by_eps[0.10]["q_witness_cp95_lo"]) == 30
    assert int(by_eps[0.10]["q_ttj85_cp95_lo"]) == 30
    assert int(by_eps[0.10]["q_wild86_pt"]) == 199
    assert int(by_eps[0.10]["q_noisy_a005_s080"]) == 152
    assert math.isclose(1429 / 30, float(by_eps[0.10]["ratio_plain_cp_over_wit_lo"]), abs_tol=0.05)


def test_figure_files_exist():
    assert (EXP_DIR / "figures/exp11_multiclass_and_witness.pdf").stat().st_size > 1000
    assert (EXP_DIR / "figures/exp11_multiclass_and_witness.png").stat().st_size > 1000
