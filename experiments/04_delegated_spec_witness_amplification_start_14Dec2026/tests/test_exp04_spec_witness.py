"""Deterministic tests for Experiment 04 (04_delegated_spec_witness_amplification_start_14Dec2026)."""

from __future__ import annotations

import json
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent.parent


def test_exp04_receipts_and_amplification_gates() -> None:
    res = json.loads((EXP_DIR / "results" / "exp04_spec_witness_results.json").read_text())
    pa = res["prototype_a"]
    pb = res["prototype_b"]

    assert pa["n_files"] == 50
    by_q = {r["q"]: r for r in pa["by_q"]}
    # Raw sampling of X never catches a silently dropped spec
    assert by_q[10]["raw_sampling_dropped_spec"]["rate"] == 0.0
    # TAU bidirectional pointer strictly beats raw duplicate collision and amplified k=4 beats plain pointer
    assert by_q[5]["tau_bidirectional_pointer_audit"]["rate"] > by_q[5]["raw_sampling_duplicate_collision"]["rate"]
    assert by_q[5]["tau_amplified_k4_crosscheck"]["rate"] > by_q[5]["tau_bidirectional_pointer_audit"]["rate"]

    assert pb["n_tasks"] == 16
    assert pb["total_mutants"] == 160
    assert pb["kill_rate_full_spec"]["rate"] >= 0.95
    assert pb["mean_amplification_1_over_E"]["rate"] >= 0.10
    assert pb["gate_ge_10pct_verdict"] == "SUPPORTED"
    assert pb["lean_v1_q_for_99pct_detection_independent_of_N"] <= 70

    fig = EXP_DIR / "figures" / "exp04_spec_witness_amplification.png"
    assert fig.exists() and fig.stat().st_size > 10_000
