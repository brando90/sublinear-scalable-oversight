"""Automated tests for Experiment 16 (Spec-Consistent Multi-Probe Wild Multi-Theorem Audit)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

EXP16_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP16_DIR / "scripts"))
import verifier16 as v16


def test_verifier16_security_and_clean_controls() -> None:
    v16.run_self_tests()


def test_exp16_receipts_and_summary() -> None:
    summary = json.loads((EXP16_DIR / "results/summary.json").read_text())
    assert summary["n_slice40"] == 40
    assert summary["slice40_total_theorems"] == 1126
    assert summary["n_full100"] == 100
    assert summary["full100_total_theorems"] == 2731

    for m in ("gemini4_neon_med", "gpt6_astra"):
        ms = summary["live"][m]
        assert ms["n_items"] == 40
        assert ms["by_k"]["k3"]["clean_fp"] == 0
        assert ms["by_severity"]["S1_severe"]["hits"] == 3
        assert ms["by_k"]["k3"]["low_hits"] == 4
        assert ms["fleet_10k_eps1"]["q_hyp_pt"] == 1475
        assert ms["fleet_10k_eps1"]["q_hyp_cp95_lo"] == 4136
        # Verify raw JSONL receipt completeness and SHA-256 prompt hashes
        p = EXP16_DIR / "results" / f"live16_{m}.jsonl"
        recs = [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()]
        done = {r["item_id"]: r for r in recs if r.get("completed")}
        assert len(done) == 40
        for r in done.values():
            for pr in r["probes"]:
                assert len(pr["prompt_sha256"]) == 64

    assert (EXP16_DIR / "results/exp16_wild_multiprobe.pdf").exists()
