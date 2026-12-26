"""Part A of Experiment 15: Extract real measured paired wall-clock latency and
character/token overhead ratios from frozen TTJ80, TTJ81, and TTJ85 receipts.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any
import numpy as np

TTJ_ROOT = Path("/Users/brandomiranda/trustworthy-theorem-judges/experiments")
EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)


def load_jsonl(p: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def extract_measured_costs() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # Lean verification times from TTJ80 and TTJ85 witness receipts
    w80 = load_jsonl(TTJ_ROOT / "80_constructive_dual_witness_lean_judge_soundness_and_completeness_start_25Dec2026/results/witness_receipts80.jsonl")
    w85 = load_jsonl(TTJ_ROOT / "85_non_scalar_hard_algorithmic_reffree_dual_witness_start_25Dec2026/results/witness_receipts85.jsonl")
    lean_s_80 = [float(r["elapsed_s"]) for r in w80 if r.get("elapsed_s") is not None and not r.get("cache_hit")]
    lean_s_85 = [float(r["elapsed_s"]) for r in w85 if r.get("elapsed_s") is not None]
    mean_lean_85 = float(np.mean(lean_s_85)) if lean_s_85 else 0.0
    mean_lean_80 = float(np.mean(lean_s_80)) if lean_s_80 else 0.0

    for panel_tag, rel_dir, lean_mean_s in [
        ("P9_TTJ81", "81_ref_free_executable_oracle_and_dual_witness_40_multidomain_vb256_start_25Dec2026/results", mean_lean_80),
        ("P10_TTJ85", "85_non_scalar_hard_algorithmic_reffree_dual_witness_start_25Dec2026/results", mean_lean_85),
    ]:
        pdir = TTJ_ROOT / rel_dir
        for fpath in sorted(pdir.glob("preds*.jsonl")):
            model = fpath.stem.split("_", 1)[1]
            recs = load_jsonl(fpath)
            by_mode_s: dict[str, list[float]] = defaultdict(list)
            by_mode_ch: dict[str, list[int]] = defaultdict(list)
            for r in recs:
                m = r.get("mode")
                if m not in ("M1_equiv", "M1_RefFree_DualWitness"):
                    continue
                meta = r.get("meta") or {}
                sec = meta.get("seconds") if meta.get("seconds") is not None else meta.get("elapsed_s")
                if sec is not None:
                    by_mode_s[m].append(float(sec))
                raw = r.get("raw")
                if isinstance(raw, str):
                    by_mode_ch[m].append(len(raw))
            if not by_mode_s["M1_equiv"] or not by_mode_s["M1_RefFree_DualWitness"]:
                continue
            sc_mean = float(np.mean(by_mode_s["M1_equiv"]))
            wi_mean = float(np.mean(by_mode_s["M1_RefFree_DualWitness"]))
            sc_med = float(np.median(by_mode_s["M1_equiv"]))
            wi_med = float(np.median(by_mode_s["M1_RefFree_DualWitness"]))
            sc_ch = float(np.mean(by_mode_ch["M1_equiv"])) if by_mode_ch["M1_equiv"] else 0.0
            wi_ch = float(np.mean(by_mode_ch["M1_RefFree_DualWitness"])) if by_mode_ch["M1_RefFree_DualWitness"] else 0.0
            w_llm = wi_mean / sc_mean
            w_total_wall = (wi_mean + lean_mean_s) / sc_mean
            w_char = wi_ch / sc_ch if sc_ch > 0 else 1.0
            rows.append({
                "panel": panel_tag,
                "model": model,
                "n_scalar": len(by_mode_s["M1_equiv"]),
                "n_witness": len(by_mode_s["M1_RefFree_DualWitness"]),
                "scalar_mean_s": round(sc_mean, 2),
                "scalar_med_s": round(sc_med, 2),
                "witness_llm_mean_s": round(wi_mean, 2),
                "witness_llm_med_s": round(wi_med, 2),
                "lean_verify_mean_s": round(lean_mean_s, 3),
                "w_llm_ratio": round(w_llm, 3),
                "w_total_wall_ratio": round(w_total_wall, 3),
                "w_char_ratio": round(w_char, 3),
            })

    write_csv(RES_DIR / "measured_cost_ratios_frozen.csv", rows)
    print("Extracted frozen paired cost ratios:")
    for r in rows:
        print(" ", r)
    return rows


if __name__ == "__main__":
    extract_measured_costs()
