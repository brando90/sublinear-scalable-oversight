"""Part A of Experiment 15: Extract real measured paired wall-clock latency and
character/token overhead ratios from frozen TTJ80 (P8), TTJ81 (P9), and TTJ85 (P10) receipts.

Fixes Stage 3A C1 and Stage 3B M7:
- Never borrows P8 (TTJ80) Lean verification time for P9 (TTJ81); P9 reports LLM-only latency
  with lean_verify_mean_s = None (unlogged in P9 receipts), while P8 Lean time is reported separately.
- Aggregates per unique logical `item_id` (summing retry attempts per item so P10 Opus's 90 unique
  items reflect true per-item end-to-end cost including retries).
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

    # Lean verification times logged directly in TTJ80 (P8) and TTJ85 (P10) witness receipts
    w80 = load_jsonl(TTJ_ROOT / "80_constructive_dual_witness_lean_judge_soundness_and_completeness_start_25Dec2026/results/witness_receipts80.jsonl")
    w85 = load_jsonl(TTJ_ROOT / "85_non_scalar_hard_algorithmic_reffree_dual_witness_start_25Dec2026/results/witness_receipts85.jsonl")
    lean_s_80 = [float(r["elapsed_s"]) for r in w80 if r.get("elapsed_s") is not None and not r.get("cache_hit")]
    lean_s_85_by_m: dict[str, list[float]] = defaultdict(list)
    for r in w85:
        if r.get("elapsed_s") is not None and r.get("model"):
            lean_s_85_by_m[str(r["model"])].append(float(r["elapsed_s"]))
    mean_lean_80 = float(np.mean(lean_s_80)) if lean_s_80 else 0.0

    # Report P8 (TTJ80) non-cached Lean verification timing explicitly as its own receipt
    rows.append({
        "panel": "P8_TTJ80_lean_only",
        "model": "all_3_families",
        "n_unique_scalar": 0,
        "n_unique_witness": len(lean_s_80),
        "scalar_mean_s": None,
        "witness_llm_mean_s": None,
        "lean_verify_mean_s": round(mean_lean_80, 3),
        "w_llm_ratio": None,
        "w_total_wall_ratio": None,
        "w_char_ratio": None,
    })

    for panel_tag, rel_dir, has_lean_timing in [
        ("P9_TTJ81", "81_ref_free_executable_oracle_and_dual_witness_40_multidomain_vb256_start_25Dec2026/results", False),
        ("P10_TTJ85", "85_non_scalar_hard_algorithmic_reffree_dual_witness_start_25Dec2026/results", True),
    ]:
        pdir = TTJ_ROOT / rel_dir
        for fpath in sorted(pdir.glob("preds*.jsonl")):
            model = fpath.stem.split("_", 1)[1]
            recs = load_jsonl(fpath)
            # Aggregate per unique logical item_id (summing retries per item!)
            item_s: dict[str, dict[str, float]] = {"M1_equiv": defaultdict(float), "M1_RefFree_DualWitness": defaultdict(float)}
            item_ch: dict[str, dict[str, int]] = {"M1_equiv": defaultdict(int), "M1_RefFree_DualWitness": defaultdict(int)}
            for r in recs:
                m = r.get("mode")
                if m not in item_s:
                    continue
                iid = str(r.get("item_id") or r.get("id"))
                meta = r.get("meta") or {}
                sec = meta.get("seconds") if meta.get("seconds") is not None else meta.get("elapsed_s")
                if sec is not None:
                    item_s[m][iid] += float(sec)
                raw = r.get("raw")
                if isinstance(raw, str):
                    item_ch[m][iid] += len(raw)

            shared_ids = sorted(set(item_s["M1_equiv"].keys()) & set(item_s["M1_RefFree_DualWitness"].keys()))
            if not shared_ids:
                continue
            sc_vals = [item_s["M1_equiv"][i] for i in shared_ids]
            wi_vals = [item_s["M1_RefFree_DualWitness"][i] for i in shared_ids]
            sc_chs = [item_ch["M1_equiv"][i] for i in shared_ids if item_ch["M1_equiv"][i] > 0]
            wi_chs = [item_ch["M1_RefFree_DualWitness"][i] for i in shared_ids if item_ch["M1_RefFree_DualWitness"][i] > 0]

            sc_mean = float(np.mean(sc_vals))
            wi_mean = float(np.mean(wi_vals))
            w_llm = wi_mean / sc_mean
            w_char = (float(np.mean(wi_chs)) / float(np.mean(sc_chs))) if (sc_chs and wi_chs) else None

            if has_lean_timing and lean_s_85_by_m.get(model):
                lean_mean_s: float | None = round(float(np.mean(lean_s_85_by_m[model])), 3)
                w_tot: float | None = round((wi_mean + float(lean_mean_s)) / sc_mean, 3)
            else:
                lean_mean_s = None
                w_tot = None

            rows.append({
                "panel": panel_tag,
                "model": model,
                "n_unique_scalar": len(shared_ids),
                "n_unique_witness": len(shared_ids),
                "scalar_mean_s": round(sc_mean, 2),
                "witness_llm_mean_s": round(wi_mean, 2),
                "lean_verify_mean_s": lean_mean_s,
                "w_llm_ratio": round(w_llm, 3),
                "w_total_wall_ratio": w_tot,
                "w_char_ratio": round(w_char, 3) if w_char is not None else None,
            })

    write_csv(RES_DIR / "measured_cost_ratios_frozen.csv", rows)
    print("Extracted per-unique-item frozen paired cost ratios (no borrowed P8->P9 Lean times):")
    for r in rows:
        print(" ", r)
    return rows


if __name__ == "__main__":
    extract_measured_costs()
