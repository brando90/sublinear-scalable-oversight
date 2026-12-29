#!/usr/bin/env python3
"""Deterministic Analysis & Vector Figure Generator for Experiment 19.

Computes exact paired McNemar tests (one-sided) with Holm-Bonferroni correction across
Part A families (`m=2`), exact one-sided 95% Clopper-Pearson bounds, seeded task-block
bootstrap CIs (SEED=20261229, B=2,000), exact hypergeometric & with-replacement 95%/5%
budgets, modeled balanced & eps=1%-reweighted wall-cost ratios, and verifies 100% receipt
integrity + 0 offline replay discrepancies.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42

SCRIPTS_DIR = Path(__file__).resolve().parent
EXP19_DIR = SCRIPTS_DIR.parent
RES_DIR = EXP19_DIR / "results"
ROOT = EXP19_DIR.parents[1]
EXP18_DIR = ROOT / "experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026"

sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(EXP18_DIR / "scripts"))
import verifier19 as v19  # noqa: E402
import analyze_exp18 as a18  # noqa: E402

SEED = 20261229
B_BOOT = 2000


def exact_one_sided_mcnemar_p(n10: int, n01: int) -> float:
    """Exact one-sided McNemar binomial p-value for H1: p_10 > p_01."""
    n = n10 + n01
    if n == 0:
        return 1.0
    return sum(math.comb(n, k) for k in range(n10, n + 1)) / (2 ** n)


def holm_bonferroni(pvals: dict[str, float]) -> dict[str, float]:
    """Step-down Holm-Bonferroni adjusted p-values."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    adj: dict[str, float] = {}
    running_max = 0.0
    for idx, (k, p) in enumerate(items):
        val = min(1.0, p * (m - idx))
        running_max = max(running_max, val)
        adj[k] = round(running_max, 6)
    return adj


def task_boot_ci_13(rows: list[dict[str, Any]], seed: int = SEED) -> list[float]:
    rng = random.Random(seed)
    defs = [r for r in rows if r["y"] == 1]
    tasks = sorted({r["task"] for r in defs})
    by_t = {t: [r for r in defs if r["task"] == t] for t in tasks}
    vals = []
    for _ in range(B_BOOT):
        samp = [r for t in rng.choices(tasks, k=len(tasks)) for r in by_t[t]]
        vals.append(sum(1 for r in samp if r["flagged"]) / len(samp))
    vals.sort()
    return [round(vals[int(0.025 * B_BOOT)], 4), round(vals[int(0.975 * B_BOOT)], 4)]


def load_jsonl_by_id(path: Path) -> dict[str, dict[str, Any]]:
    out = {}
    for ln in path.read_text().splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        if r.get("completed"):
            out[r["item_id"]] = r
    return out


def analyze_witness_family(
    model_key: str,
    p13b_by_id: dict[str, dict[str, Any]],
    exp19_rows: dict[str, dict[str, Any]],
    scalar_rows: dict[str, dict[str, Any]],
    exp18_rows: dict[str, dict[str, Any]] | None = None,
    replay_verify: bool = True,
) -> dict[str, Any]:
    rows = [exp19_rows[i] for i in sorted(p13b_by_id)]
    s_rows = [scalar_rows[i] for i in sorted(p13b_by_id)]

    # Receipt integrity & deterministic offline replay check
    replay_mismatches = 0
    untruncated_ok = 0
    total_attempts = 0
    for r in rows:
        ah = r.get("attempt_history") or []
        total_attempts += len(ah)
        if ah and all("raw_stdout" in a for a in ah) and r.get("attempts_used") == len(ah):
            untruncated_ok += 1
        if replay_verify:
            it = p13b_by_id[r["item_id"]]
            parsed = r.get("parsed")
            if parsed is None:
                rep_flag = False
            else:
                rep_flag = bool(v19.verify_contract_witness(it, parsed)["flagged"])
            if rep_flag != bool(r["flagged"]):
                replay_mismatches += 1

    clean = [r for r in rows if r["y"] == 0]
    defs = [r for r in rows if r["y"] == 1]
    clean_fp = sum(1 for r in clean if r["flagged"])
    raw_clean_fp = sum(1 for r in clean if r.get("raw_predicted_defective"))
    def_tp = sum(1 for r in defs if r["flagged"])
    raw_def_tp = sum(1 for r in defs if r.get("raw_predicted_defective"))
    recall = def_tp / len(defs)
    cp95_fp_hi = a18.cp95_upper(clean_fp, len(clean))
    cp95_s_lo = a18.cp95_lower(def_tp, len(defs))

    s_clean = [r for r in s_rows if r["y"] == 0]
    s_defs = [r for r in s_rows if r["y"] == 1]
    s_clean_fp = sum(1 for r in s_clean if r["flagged"])
    s_def_tp = sum(1 for r in s_defs if r["flagged"])
    s_cp95_fp_lo = a18.cp95_lower(s_clean_fp, len(s_clean))
    s_cp95_fp_hi = a18.cp95_upper(s_clean_fp, len(s_clean))
    s_cp95_s_lo = a18.cp95_lower(s_def_tp, len(s_defs))

    # Wall & char ratios (balanced AND eps=1% class-reweighted)
    w_mean_wall = sum(r["elapsed_s"] + r.get("lean_s", 0.0) for r in rows) / len(rows)
    s_mean_wall = sum(r["elapsed_s"] for r in s_rows) / len(s_rows)
    wall_ratio_bal = w_mean_wall / s_mean_wall if s_mean_wall > 0 else float("inf")

    w_clean_wall = sum(r["elapsed_s"] + r.get("lean_s", 0.0) for r in clean) / len(clean)
    w_def_wall = sum(r["elapsed_s"] + r.get("lean_s", 0.0) for r in defs) / len(defs)
    s_clean_wall = sum(r["elapsed_s"] for r in s_clean) / len(s_clean)
    s_def_wall = sum(r["elapsed_s"] for r in s_defs) / len(s_defs)
    w_eps1_wall = 0.99 * w_clean_wall + 0.01 * w_def_wall
    s_eps1_wall = 0.99 * s_clean_wall + 0.01 * s_def_wall
    wall_ratio_rewt = w_eps1_wall / s_eps1_wall if s_eps1_wall > 0 else float("inf")

    w_mean_char = sum(r["output_chars"] for r in rows) / len(rows)
    s_mean_char = sum(r["output_chars"] for r in s_rows) / len(s_rows)
    char_ratio = w_mean_char / s_mean_char if s_mean_char > 0 else float("inf")

    # Exact 95%/5% budgets
    q_wr_10_pt = a18.exact_wr_witness_q(0.10, recall)
    q_wr_10_cp95 = a18.exact_wr_witness_q(0.10, cp95_s_lo)
    q_wr_1_pt = a18.exact_wr_witness_q(0.01, recall)
    q_wr_1_cp95 = a18.exact_wr_witness_q(0.01, cp95_s_lo)
    q_hyp_1_pt = a18.exact_hyp_witness_q(10000, 100, recall)
    q_hyp_1_cp95 = a18.exact_hyp_witness_q(10000, 100, cp95_s_lo)

    noisy_ref = 9776
    sav_bal_cp95 = (noisy_ref / (q_hyp_1_cp95 * wall_ratio_bal)) if q_hyp_1_cp95 else None
    sav_rewt_cp95 = (noisy_ref / (q_hyp_1_cp95 * wall_ratio_rewt)) if q_hyp_1_cp95 else None

    # Scalar uniform CP95 box feasibility check at eps=1%
    s_box_wr_1 = a18.exact_binomial_uniform_cp_box_m(s_cp95_fp_lo, s_cp95_fp_hi, s_cp95_s_lo, 0.01)

    paired = None
    if exp18_rows is not None:
        n10, n01, n11, n00 = 0, 0, 0, 0
        gained_tasks, lost_tasks = [], []
        for it_id in sorted(p13b_by_id):
            if p13b_by_id[it_id]["y"] != 1:
                continue
            f19 = bool(exp19_rows[it_id]["flagged"])
            f18 = bool(exp18_rows[it_id]["flagged"])
            if f19 and not f18:
                n10 += 1
                gained_tasks.append(p13b_by_id[it_id]["task"])
            elif f18 and not f19:
                n01 += 1
                lost_tasks.append(p13b_by_id[it_id]["task"])
            elif f19 and f18:
                n11 += 1
            else:
                n00 += 1
        paired = {
            "exp18_def_tp": n11 + n01,
            "exp19_def_tp": n11 + n10,
            "delta_tp": n10 - n01,
            "n10_gained": n10,
            "n01_lost": n01,
            "n11_both": n11,
            "n00_neither": n00,
            "gained_tasks": gained_tasks,
            "lost_tasks": lost_tasks,
            "mcnemar_one_sided_p": exact_one_sided_mcnemar_p(n10, n01),
        }

    missed = {r["task"]: r.get("reason", "") for r in defs if not r["flagged"]}

    return {
        "model": model_key,
        "n_items": len(rows),
        "total_attempts": total_attempts,
        "untruncated_receipts": untruncated_ok,
        "replay_mismatches": replay_mismatches,
        "scalar": {
            "clean_fp": s_clean_fp,
            "clean_n": len(s_clean),
            "def_tp": s_def_tp,
            "def_n": len(s_defs),
            "cp95_fp_hi": round(s_cp95_fp_hi, 4),
            "cp95_s_lo": round(s_cp95_s_lo, 4),
            "q_wr_eps1_cp95_uniform_box": s_box_wr_1,
            "mean_wall_s": round(s_mean_wall, 3),
            "mean_chars": round(s_mean_char, 1),
        },
        "contract_witness": {
            "clean_fp": clean_fp,
            "raw_clean_fp": raw_clean_fp,
            "clean_n": len(clean),
            "cp95_fp_hi": round(cp95_fp_hi, 4),
            "def_tp": def_tp,
            "raw_def_tp": raw_def_tp,
            "def_n": len(defs),
            "recall": round(recall, 4),
            "boot95_recall": task_boot_ci_13(rows),
            "cp95_s_lo": round(cp95_s_lo, 4),
            "mean_wall_s": round(w_mean_wall, 3),
            "mean_lean_s": round(sum(r.get("lean_s", 0.0) for r in rows) / len(rows), 3),
            "wall_ratio_bal": round(wall_ratio_bal, 3),
            "wall_ratio_eps1_rewt": round(wall_ratio_rewt, 3),
            "char_ratio": round(char_ratio, 3),
            "q_wr_eps10_cp95_lo": q_wr_10_cp95,
            "q_wr_eps10_pt": q_wr_10_pt,
            "q_wr_eps1_cp95_lo": q_wr_1_cp95,
            "q_wr_eps1_pt": q_wr_1_pt,
            "q_hyp_10k_eps1_cp95_lo": q_hyp_1_cp95,
            "q_hyp_10k_eps1_pt": q_hyp_1_pt,
            "wall_savings_bal_cp95": round(sav_bal_cp95, 2) if sav_bal_cp95 else None,
            "wall_savings_rewt_cp95": round(sav_rewt_cp95, 2) if sav_rewt_cp95 else None,
            "missed_tasks": missed,
        },
        "paired_vs_exp18": paired,
    }


def make_figure(summary: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.3))

    # Panel A: Paired Recall Lift (Exp 18 File-Only vs Exp 19 Contract-Aligned)
    ax = axes[0]
    models_a = ["gemini4_neon_med", "gpt6_astra"]
    labels = ["Gemini 4\nNeon Med", "GPT-6\nAstra"]
    r18 = [summary["models"][m]["paired_vs_exp18"]["exp18_def_tp"] / 13.0 * 100.0 for m in models_a]
    r19 = [summary["models"][m]["contract_witness"]["recall"] * 100.0 for m in models_a]
    if "claude_opus_5_5" in summary["models"]:
        labels.append("Claude Opus 5.5\n(3rd family)")
        r18.append(0.0)
        r19.append(summary["models"]["claude_opus_5_5"]["contract_witness"]["recall"] * 100.0)

    x = list(range(len(labels)))
    w = 0.34
    bars1 = ax.bar([i - w / 2 for i in x[:2]], r18[:2], w, label="Exp 18 File-Only", color="#9ecae1", edgecolor="#08519c")
    bars2 = ax.bar([i + w / 2 for i in x[:2]] + ([x[2]] if len(x) == 3 else []), r19, w, label="Exp 19 Contract-Aligned", color="#31a354", edgecolor="#006d2c")
    for b in bars1:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.8, f"{b.get_height():.1f}%", ha="center", va="bottom", fontsize=8)
    for b in bars2:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.8, f"{b.get_height():.1f}%", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylim(0, 114)
    ax.set_ylabel("Lean-Verified Recall on P13b (%)", fontsize=8.5)
    ax.set_title("(A) Interface-Mismatch Removal & 0/13 Clean FP", fontsize=9)
    ax.legend(fontsize=7.5, loc="lower right")
    ax.grid(True, axis="y", alpha=0.35)

    # Panel B: Modeled CP95 Wall-Clock Savings at N=10,000, eps=1% vs Noisy Scalar (9,776)
    ax2 = axes[1]
    m_all = [m for m in ["gemini4_neon_med", "gpt6_astra", "claude_opus_5_5"] if m in summary["models"]]
    lbls2 = [
        "Gemini 4" if m == "gemini4_neon_med" else ("GPT-6 Astra" if m == "gpt6_astra" else "Claude Opus 5.5")
        for m in m_all
    ]
    bal_s = [summary["models"][m]["contract_witness"]["wall_savings_bal_cp95"] or 0.0 for m in m_all]
    rew_s = [summary["models"][m]["contract_witness"]["wall_savings_rewt_cp95"] or 0.0 for m in m_all]
    x2 = list(range(len(m_all)))
    b1 = ax2.bar([i - w / 2 for i in x2], bal_s, w, label="Balanced Wall Ratio (CP95)", color="#756bb1", edgecolor="#3f007d")
    b2 = ax2.bar([i + w / 2 for i in x2], rew_s, w, label=r"$\varepsilon=1\%$ Reweighted (CP95)", color="#fd8d3c", edgecolor="#a63603")
    for b in list(b1) + list(b2):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.4, f"{b.get_height():.1f}x", ha="center", va="bottom", fontsize=7.5)
    ax2.axhline(1.0, color="gray", linestyle="--", linewidth=0.9)
    ax2.set_ylim(0, max(max(bal_s), max(rew_s)) * 1.18)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(lbls2, fontsize=8.5)
    ax2.set_ylabel("Modeled Wall Savings vs. Noisy (9,776)", fontsize=8.5)
    ax2.set_title(r"(B) P13b Modeled Savings ($N=10^4, \varepsilon=1\%$)", fontsize=9)
    ax2.legend(fontsize=7.5, loc="upper right")
    ax2.grid(True, axis="y", alpha=0.35)

    plt.tight_layout()
    out_pdf = RES_DIR / "exp19_contract_aligned_synthesis.pdf"
    fig.savefig(out_pdf, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    p13b = json.loads(v19.P13B_PATH.read_text())
    p13b_by_id = {x["item_id"]: x for x in p13b}
    sha = hashlib.sha256(v19.P13B_PATH.read_bytes()).hexdigest()
    assert sha == v19.EXPECTED_P13B_SHA256

    exp18_dir_res = EXP18_DIR / "results"
    exploit_audit = v19.run_25_exploit_audit()
    assert exploit_audit["bypasses"] == 0

    models_out: dict[str, Any] = {}
    for mk in ["gemini4_neon_med", "gpt6_astra"]:
        p19 = RES_DIR / f"live19_p13b_contract_witness_{mk}.jsonl"
        if not p19.exists():
            raise FileNotFoundError(f"Missing required Part A receipt: {p19}")
        r19 = load_jsonl_by_id(p19)
        r18 = load_jsonl_by_id(exp18_dir_res / f"reverified18_p13b_witness_{mk}.jsonl")
        rs = load_jsonl_by_id(exp18_dir_res / f"live18_p13b_scalar_{mk}.jsonl")
        models_out[mk] = analyze_witness_family(mk, p13b_by_id, r19, rs, exp18_rows=r18)

    # Part B (optional 3rd family: Claude Opus 5.5)
    c_wit = RES_DIR / "live19_p13b_contract_witness_claude_opus_5_5.jsonl"
    c_scl = RES_DIR / "live19_p13b_scalar_claude_opus_5_5.jsonl"
    part_b_ran = False
    if c_wit.exists() and c_scl.exists():
        rw = load_jsonl_by_id(c_wit)
        rs = load_jsonl_by_id(c_scl)
        if len(rw) == 26 and len(rs) == 26:
            models_out["claude_opus_5_5"] = analyze_witness_family("claude_opus_5_5", p13b_by_id, rw, rs, exp18_rows=None)
            part_b_ran = True

    # Holm-Bonferroni across Part A families (m=2) using exact unrounded p-values (no premature rounding!)
    raw_ps = {
        mk: models_out[mk]["paired_vs_exp18"]["mcnemar_one_sided_p"]
        for mk in ["gemini4_neon_med", "gpt6_astra"]
    }
    holm_ps = holm_bonferroni(raw_ps)
    for mk in ["gemini4_neon_med", "gpt6_astra"]:
        models_out[mk]["paired_vs_exp18"]["mcnemar_one_sided_p"] = round(raw_ps[mk], 7)
        models_out[mk]["paired_vs_exp18"]["mcnemar_p_holm_m2"] = holm_ps[mk]

    pooled_n10 = sum(models_out[mk]["paired_vs_exp18"]["n10_gained"] for mk in ["gemini4_neon_med", "gpt6_astra"])
    pooled_n01 = sum(models_out[mk]["paired_vs_exp18"]["n01_lost"] for mk in ["gemini4_neon_med", "gpt6_astra"])
    pooled_distinct_tasks = sorted({
        t for mk in ["gemini4_neon_med", "gpt6_astra"]
        for t in models_out[mk]["paired_vs_exp18"]["gained_tasks"]
    })
    pooled_p = round(exact_one_sided_mcnemar_p(pooled_n10, pooled_n01), 7)

    # Pre-registered gate verdicts
    h19a = "SUPPORTED" if (
        exploit_audit["bypasses"] == 0
        and all(m["contract_witness"]["clean_fp"] == 0 for m in models_out.values())
    ) else "NOT_SUPPORTED"

    part_a_nondec = all(
        models_out[mk]["paired_vs_exp18"]["n10_gained"] >= models_out[mk]["paired_vs_exp18"]["n01_lost"]
        for mk in ["gemini4_neon_med", "gpt6_astra"]
    )
    any_holm_sig = any(holm_ps[mk] < 0.05 for mk in ["gemini4_neon_med", "gpt6_astra"])
    any_pos = any(
        models_out[mk]["paired_vs_exp18"]["n10_gained"] > models_out[mk]["paired_vs_exp18"]["n01_lost"]
        for mk in ["gemini4_neon_med", "gpt6_astra"]
    )
    if part_a_nondec and any_holm_sig:
        h19b = "SUPPORTED"
    elif any_pos and part_a_nondec:
        h19b = "PARTIAL"
    else:
        h19b = "NOT_SUPPORTED"

    if not part_b_ran:
        h19c = "NOT_ESTABLISHED_QUOTA_GATED"
    else:
        cm = models_out["claude_opus_5_5"]["contract_witness"]
        if cm["clean_fp"] == 0 and cm["def_tp"] >= 10 and (cm["wall_savings_bal_cp95"] or 0.0) >= 5.0:
            h19c = "SUPPORTED"
        else:
            h19c = "NOT_SUPPORTED"

    h19d = "SUPPORTED" if all(
        m["untruncated_receipts"] == 26 and m["replay_mismatches"] == 0
        for m in models_out.values()
    ) else "NOT_SUPPORTED"

    summary = {
        "dataset": "P13b (wild_multithm_26_strict.json)",
        "dataset_sha256": sha,
        "seed": SEED,
        "bootstrap_draws": B_BOOT,
        "exploit_audit": exploit_audit,
        "part_b_ran": part_b_ran,
        "pooled_part_a_mcnemar": {
            "n10_gained": pooled_n10,
            "n01_lost": pooled_n01,
            "n_distinct_gained_tasks": len(pooled_distinct_tasks),
            "distinct_gained_tasks": pooled_distinct_tasks,
            "nominal_one_sided_p_descriptive": pooled_p,
        },
        "verdicts": {
            "H19a_soundness_exposed_contract": h19a,
            "H19b_interface_mismatch_lift": h19b,
            "H19c_third_family_claude": h19c,
            "H19d_receipts_and_replay": h19d,
        },
        "models": models_out,
    }
    (RES_DIR / "summary19.json").write_text(json.dumps(summary, indent=2) + "\n")
    make_figure(summary)
    print(json.dumps(summary["verdicts"], indent=2))
    for mk, mv in models_out.items():
        cw = mv["contract_witness"]
        pr = mv["paired_vs_exp18"]
        print(
            f"  {mk}: clean_fp={cw['clean_fp']}/13 (raw {cw['raw_clean_fp']}/13), "
            f"def_tp={cw['def_tp']}/13 ({cw['recall']*100:.1f}%), "
            f"bal_sav={cw['wall_savings_bal_cp95']}x, rewt_sav={cw['wall_savings_rewt_cp95']}x, "
            f"paired={pr}"
        )


if __name__ == "__main__":
    main()
