"""Automated verification tests for Experiment 17."""
from __future__ import annotations

import json
from pathlib import Path

EXP17_DIR = Path(__file__).resolve().parents[1]


def test_exp17_receipts_and_summary() -> None:
    s = json.loads((EXP17_DIR / "results/summary.json").read_text())
    assert s["repeats"] == 5 and s["n_tasks"] == 24
    for m in ("gemini4_neon_med", "gpt6_astra"):
        ms = s["models"][m]
        assert ms["n_calls"] == 240
        assert sum(ms["clean_flag_count_hist"].values()) == 24
        p = EXP17_DIR / "results" / f"repeats17_{m}.jsonl"
        recs = [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()]
        ok = [r for r in recs if r.get("status") == "ok"]
        assert len({(r["item_id"], r["rep"]) for r in ok}) == 240
        for r in ok:
            assert len(r["prompt_sha256"]) == 64
    assert (EXP17_DIR / "results/exp17_identity_aware_repeats.pdf").exists()
