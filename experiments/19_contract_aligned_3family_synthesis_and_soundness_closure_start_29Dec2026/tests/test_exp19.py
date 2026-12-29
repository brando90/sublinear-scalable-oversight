"""Deterministic unit, 25-exploit soundness, and provenance tests for Experiment 19."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

EXP19_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP19_DIR / "scripts"))

import verifier19 as v19  # noqa: E402
import analyze_exp19 as a19  # noqa: E402


def test_p13b_pinned_sha256_and_prereg_exists() -> None:
    assert (EXP19_DIR / "PREREG.md").exists()
    assert (EXP19_DIR / "PROTOCOL.md").exists()
    sha = hashlib.sha256(v19.P13B_PATH.read_bytes()).hexdigest()
    assert sha == v19.EXPECTED_P13B_SHA256


def test_verifier19_blocks_all_26_adversarial_exploits() -> None:
    rep = v19.run_25_exploit_audit()
    assert rep["total"] == 26
    assert rep["blocked"] == 26
    assert rep["bypasses"] == 0, f"Bypasses: {[d for d in rep['details'] if not d['blocked']]}"


def test_mcnemar_and_holm_bonferroni_math() -> None:
    # Exact binomial one-sided McNemar: 6 gained, 0 lost -> 1/64 = 0.015625
    assert abs(a19.exact_one_sided_mcnemar_p(6, 0) - (1 / 64)) < 1e-12
    # 5 gained, 0 lost -> 1/32 = 0.03125
    assert abs(a19.exact_one_sided_mcnemar_p(5, 0) - (1 / 32)) < 1e-12
    # Holm-Bonferroni on {a: 0.015625, b: 0.5}: a -> 0.03125, b -> 0.5
    adj = a19.holm_bonferroni({"a": 1 / 64, "b": 0.5})
    assert abs(adj["a"] - (2 / 64)) < 1e-6
    assert abs(adj["b"] - 0.5) < 1e-6


def test_exp19_summary_if_present() -> None:
    sp = EXP19_DIR / "results" / "summary19.json"
    if not sp.exists():
        return
    s = json.loads(sp.read_text())
    assert s["dataset_sha256"] == v19.EXPECTED_P13B_SHA256
    assert s["exploit_audit"]["bypasses"] == 0
    assert s["verdicts"]["H19a_soundness_exposed_contract"] == "SUPPORTED"
    assert s["verdicts"]["H19d_receipts_and_replay"] == "SUPPORTED"
    for mk, mv in s["models"].items():
        assert mv["contract_witness"]["clean_fp"] == 0, mk
        assert mv["replay_mismatches"] == 0, mk
        assert mv["untruncated_receipts"] == 26, mk
