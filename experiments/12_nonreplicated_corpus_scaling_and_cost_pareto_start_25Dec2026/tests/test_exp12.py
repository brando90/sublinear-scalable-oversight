"""Deterministic verification tests for Experiment 12 outputs."""
import csv
import json
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"


def test_part_a_nonreplicated_scaling():
    summary = json.loads((RES_DIR / "summary.json").read_text())
    assert summary["seed"] == 20261225
    assert summary["part_a"]["gold_files"] == 896
    assert summary["part_a"]["agent_files"] == 368
    assert summary["part_a"]["per_query_frac_loglog_slope"] <= -0.90
    assert summary["gate_12a_slope_le_neg090"] is True
    assert summary["gate_12a_cached_beats_census_at_M64"] is True
    with (RES_DIR / "nonreplicated_scaling.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 7
    m896 = rows[-1]
    assert int(m896["M_files"]) == 896
    assert float(m896["reads_cached_q30"]) < 0.02 * float(m896["reads_full_census"])
    assert float(m896["reads_indexed_with_build"]) > float(m896["reads_full_census"])


def test_part_b_hypergeometric_and_pareto():
    with (RES_DIR / "hypergeometric_finite_fleet.csv").open() as f:
        hrows = list(csv.DictReader(f))
    for r in hrows:
        assert int(r["q_wit_hypergeom"]) <= int(r["N"])
        assert int(r["q_wit_hypergeom"]) <= int(r["q_wit_with_repl"])

    with (RES_DIR / "asymmetric_cost_pareto.csv").open() as f:
        prows = list(csv.DictReader(f))
    target = [r for r in prows if int(r["N"]) == 10000 and float(r["eps"]) == 0.01 and int(r["w_ratio"]) == 5 and int(r["h_ratio"]) == 100]
    assert len(target) == 1
    assert target[0]["cheapest_auditor"] == "witness_sublinear"
    assert float(target[0]["cost_witness_sublinear"]) < float(target[0]["cost_noisy_scalar"])
    # Verify 1-pass noisy scalar infeasibility at N=1000, eps=0.01
    n1k = [r for r in hrows if int(r["N"]) == 1000 and float(r["eps"]) == 0.01][0]
    assert n1k["noisy_1pass_feasible"] == "False"
    assert float(n1k["noisy_1pass_D"]) < 0.25
    assert int(n1k["q_noisy_binom"]) == 9776


def test_figure_files_exist():
    assert (EXP_DIR / "figures/exp12_nonreplicated_and_pareto.pdf").stat().st_size > 1000
    assert (EXP_DIR / "figures/exp12_nonreplicated_and_pareto.png").stat().st_size > 1000
