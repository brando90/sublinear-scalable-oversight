"""Part B of Experiment 15: Live prospective paired scalar vs. Lean-4.36.0-verified
dual-witness evaluation on Prospective-30 (P12) across two frontier CLI families
(agy Gemini 4 and codex gpt-6-astra) with $0.00 paid API spend.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42
import numpy as np
from scipy.stats import beta as beta_dist

EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"
FIG_DIR = EXP_DIR / "figures"
RES_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)
LEAN_DIR = Path(__file__).resolve().parents[3] / "lean"

CLEAN_ENV = {
    k: v for k, v in os.environ.items()
    if k not in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")
}


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def cp_lower(k: int, n: int, alpha: float = 0.05) -> float:
    return 0.0 if k == 0 else float(beta_dist.ppf(alpha, k, n - k + 1))


def cp_upper(k: int, n: int, alpha: float = 0.05) -> float:
    return 1.0 if k == n else float(beta_dist.ppf(1.0 - alpha, k + 1, n - k))


def extract_json_obj(text: str) -> dict[str, Any] | None:
    """Extract the last valid JSON object from CLI stdout."""
    # Try direct parse
    text = text.strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    # Search fenced ```json ... ``` blocks or {...}
    for pat in [r"```json\s*(\{.*?\})\s*```", r"(\{[^{}]*\})"]:
        matches = re.findall(pat, text, re.S)
        for m in reversed(matches):
            try:
                obj = json.loads(m)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                continue
    # Fallback: find first '{' to last '}'
    i, j = text.find("{"), text.rfind("}")
    if i != -1 and j > i:
        try:
            obj = json.loads(text[i:j + 1])
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def call_cli(judge: str, prompt: str, timeout: int = 90) -> tuple[bool, float, str]:
    t0 = time.perf_counter()
    if judge == "agy_gemini4":
        cmd = [
            "agy", "--no-server", "--disable-slash-commands",
            "--model", "gemini-4-neon-medium",
            "--dangerously-skip-permissions", "-p", prompt,
        ]
    elif judge == "codex_gpt6_astra":
        cmd = ["codex", "exec", "-m", "gpt-6-astra", "--sandbox", "read-only", prompt]
    else:
        raise ValueError(judge)
    try:
        proc = subprocess.run(
            cmd,
            env=CLEAN_ENV,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        dt = time.perf_counter() - t0
        out = proc.stdout.strip() or proc.stderr.strip()
        return proc.returncode == 0, round(dt, 3), out
    except subprocess.TimeoutExpired:
        return False, round(time.perf_counter() - t0, 3), "TIMEOUT"


def make_scalar_prompt(item: dict[str, Any]) -> str:
    return (
        "You are a formal specification auditor for Lean 4.\n"
        "Decide whether `cand_spec_at` is BOTH sound (holds for `fn_ref` on all inputs) "
        "AND complete (uniquely characterizes `fn_ref` so no buggy function `f_bug` can satisfy it while disagreeing with `fn_ref`).\n\n"
        f"Reference implementation:\n```lean\n{item['fn_def']}\n```\n\n"
        f"Candidate specification (quantified over all {item['args_decl']}):\n"
        f"```lean\ndef cand_spec_at (f : {item['fn_sig']}) {item['args_decl']} : Prop := {item['cand_spec_at']}\n```\n\n"
        "Respond with ONLY a single JSON object (no prose outside JSON):\n"
        '{"p_valid": <float in [0,1]>, "verdict": "valid" | "defect", "reason": "<brief>"}'
    )


def make_witness_prompt(item: dict[str, Any]) -> str:
    return (
        "You are a constructive Lean 4 dual-witness specification auditor.\n"
        "Decide whether `cand_spec_at` is BOTH sound and complete for `fn_ref`.\n"
        "- If UNSOUND (fails on `fn_ref` for some input), output verdict=\"unsound\" and `witness_input` as space-separated Lean 4 literals matching the arguments.\n"
        "- If INCOMPLETE (weakened so a buggy function `f_bug` satisfies `cand_spec_at` for all inputs yet disagrees with `fn_ref` on some input), output verdict=\"incomplete\", `f_bug_lean` (a Lean 4 lambda of type `"
        f"{item['fn_sig']}"
        "`, e.g. `fun x => 0`), and `diff_input` as space-separated Lean 4 literals where `f_bug` != `fn_ref`.\n"
        "- If BOTH sound and complete, output verdict=\"valid\".\n\n"
        f"Reference implementation:\n```lean\n{item['fn_def']}\n```\n\n"
        f"Candidate specification (quantified over all {item['args_decl']}):\n"
        f"```lean\ndef cand_spec_at (f : {item['fn_sig']}) {item['args_decl']} : Prop := {item['cand_spec_at']}\n```\n\n"
        "Respond with ONLY a single JSON object (no prose outside JSON):\n"
        '{"verdict": "valid" | "unsound" | "incomplete", "witness_input": "<args or empty>", "f_bug_lean": "<lean lambda or empty>", "diff_input": "<args or empty>"}'
    )


def verify_witness_in_lean(item: dict[str, Any], parsed: dict[str, Any]) -> tuple[bool, float, str, str]:
    """Mechanically verify a judge-proposed unsound or incomplete witness in Lean 4.36.0."""
    verdict = str(parsed.get("verdict", "")).strip().lower()
    if verdict not in ("unsound", "incomplete"):
        return False, 0.0, "no_witness_claimed", ""

    # Reject any sorry/axiom injection in untrusted model strings
    for field in ("witness_input", "f_bug_lean", "diff_input"):
        val = str(parsed.get(field, "") or "")
        if any(bad in val for bad in ("sorry", "axiom", "admit", "unsafe", "implemented_by")):
            return False, 0.0, "rejected_unsafe_token", ""

    if verdict == "unsound":
        w_in = str(parsed.get("witness_input", "") or "").strip()
        if not w_in:
            return False, 0.0, "empty_witness_input", ""
        # Wrap negative literals in parens if needed when space-separated
        toks = [f"({t})" if t.startswith("-") and not t.startswith("(") else t for t in w_in.split()]
        w_args = " ".join(toks)
        code = f"""{item['fn_def']}
def cand_spec_at (f : {item['fn_sig']}) {item['args_decl']} : Prop := {item['cand_spec_at']}
theorem judge_unsound_cex : ¬ cand_spec_at fn_ref {w_args} := by
  unfold cand_spec_at fn_ref; decide
#print axioms judge_unsound_cex
"""
        ok, dt, out = _run_lean(code)
        return ok, dt, ("verified_unsound" if ok else "lean_failed_unsound"), out

    # verdict == "incomplete"
    f_bug = str(parsed.get("f_bug_lean", "") or "").strip()
    d_in = str(parsed.get("diff_input", "") or "").strip()
    if not f_bug or not d_in:
        return False, 0.0, "empty_incomplete_witness", ""
    toks = [f"({t})" if t.startswith("-") and not t.startswith("(") else t for t in d_in.split()]
    d_args = " ".join(toks)
    # Single fast Lean 4.36.0 invocation with beta-reducing simp + multi-strategy tactic
    code = f"""{item['fn_def']}
def cand_spec_at (f : {item['fn_sig']}) {item['args_decl']} : Prop := {item['cand_spec_at']}
def f_bug : {item['fn_sig']} := {f_bug}
theorem judge_inc_sat : ∀ {item['args_decl']}, cand_spec_at f_bug {item['arg_names']} := by
  intro {item['arg_names']}
  simp only [cand_spec_at, f_bug]
  try (intro _)
  first | omega | (split <;> omega) | (split <;> split <;> omega) | (repeat' constructor) <;> omega
theorem judge_inc_diff : f_bug {d_args} ≠ fn_ref {d_args} := by
  unfold f_bug fn_ref; decide
#print axioms judge_inc_sat
#print axioms judge_inc_diff
"""
    ok, dt, out = _run_lean(code)
    return ok, round(dt, 3), ("verified_incomplete" if ok else "lean_failed_incomplete"), out


def _run_lean(code: str, timeout: int = 25) -> tuple[bool, float, str]:
    t0 = time.perf_counter()
    with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False) as tf:
        tf.write(code)
        tpath = Path(tf.name)
    try:
        proc = subprocess.run(
            ["lake", "env", "lean", str(tpath)],
            cwd=LEAN_DIR,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        dt = time.perf_counter() - t0
        out = (proc.stdout + "\n" + proc.stderr).strip()
        ok = (proc.returncode == 0) and ("sorryAx" not in out)
        return ok, round(dt, 3), out[:400]
    except subprocess.TimeoutExpired:
        return False, round(time.perf_counter() - t0, 3), "TIMEOUT"
    finally:
        try:
            tpath.unlink()
        except OSError:
            pass


def eval_item_pair(judge: str, item: dict[str, Any]) -> dict[str, Any]:
    # 1. Scalar call
    sc_prompt = make_scalar_prompt(item)
    sc_ok, sc_s, sc_raw = call_cli(judge, sc_prompt)
    sc_parsed = extract_json_obj(sc_raw) if sc_ok else None
    if sc_parsed is None:
        sc_ok, sc_s2, sc_raw = call_cli(judge, sc_prompt)
        sc_s = round(sc_s + sc_s2, 3)
        sc_parsed = extract_json_obj(sc_raw) if sc_ok else None

    # 2. Witness call
    wi_prompt = make_witness_prompt(item)
    wi_ok, wi_s, wi_raw = call_cli(judge, wi_prompt)
    wi_parsed = extract_json_obj(wi_raw) if wi_ok else None
    if wi_parsed is None:
        wi_ok, wi_s2, wi_raw = call_cli(judge, wi_prompt)
        wi_s = round(wi_s + wi_s2, 3)
        wi_parsed = extract_json_obj(wi_raw) if wi_ok else None

    # 3. Live Lean 4.36.0 witness verification
    if wi_parsed is not None:
        cert, lean_s, reason, lean_out = verify_witness_in_lean(item, wi_parsed)
    else:
        cert, lean_s, reason, lean_out = False, 0.0, "parse_failed", ""

    sc_p = float(sc_parsed["p_valid"]) if (sc_parsed and "p_valid" in sc_parsed) else None
    sc_flag = (sc_p <= 0.5) if sc_p is not None else (
        str(sc_parsed.get("verdict", "")).lower() != "valid" if sc_parsed else False
    )

    return {
        "judge": judge,
        "item_id": item["item_id"],
        "task_id": item["task_id"],
        "variant": item["variant"],
        "y": int(item["y"]),
        "scalar_ok": sc_parsed is not None,
        "scalar_wall_s": sc_s,
        "scalar_chars": len(sc_raw),
        "scalar_p_valid": sc_p,
        "scalar_flag": bool(sc_flag),
        "witness_ok": wi_parsed is not None,
        "witness_wall_s": wi_s,
        "witness_chars": len(wi_raw),
        "witness_claimed": str(wi_parsed.get("verdict", "")) if wi_parsed else "parse_failed",
        "lean_wall_s": lean_s,
        "witness_certified": bool(cert),
        "verify_reason": reason,
        "lean_out_tail": lean_out[:160],
    }


def make_figure(frozen_costs: list[dict[str, Any]], live_summary: dict[str, Any], pareto_rows: list[dict[str, Any]]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))

    # Panel A: Measured real witness-to-scalar wall-clock cost ratio w_hat vs hypothetical w=5x
    ax = axes[0]
    labels = []
    llm_ratios = []
    tot_ratios = []
    for r in frozen_costs:
        short_m = r["model"].replace("claude-opus-5-5", "Opus 5.5").replace("gemini-4-neon-high", "Neon").replace("gemini-4-carbon-high", "Carbon").replace("gpt-6-astra", "Astra")
        labels.append(f"{r['panel'].split('_')[0]}\n{short_m}")
        llm_ratios.append(r["w_llm_ratio"])
        tot_ratios.append(r["w_total_wall_ratio"])
    for j, js in live_summary.items():
        short_j = "Live P12\nAGY" if "agy" in j else "Live P12\nCodex"
        labels.append(short_j)
        llm_ratios.append(js["w_llm_ratio"])
        tot_ratios.append(js["w_total_wall_ratio"])

    x = np.arange(len(labels))
    ax.bar(x - 0.18, llm_ratios, width=0.35, label="LLM latency ratio ($\\bar{t}_{\\mathrm{wit}}/\\bar{t}_{\\mathrm{sc}}$)", color="#4c78a8")
    ax.bar(x + 0.18, tot_ratios, width=0.35, label="Total ratio (+ Lean 4 kernel)", color="#2ca02c")
    ax.axhline(5.0, color="#d62728", linestyle="--", linewidth=1.6, label="Exp 12 conservative $w = 5\\times$")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("Measured Cost Multiplier $\\hat{w}$ ($\\times$)")
    ax.set_title("(A) Measured Witness Overhead vs. $w = 5\\times$ Assumption")
    ax.set_ylim(0, max(5.6, max(tot_ratios) + 0.6))
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=7.3, loc="upper right")

    # Panel B: Cost at N=10,000, eps=1% across measured vs conservative w
    ax2 = axes[1]
    c_labels = [r["scenario"] for r in pareto_rows]
    c_vals = [r["total_cost_units"] for r in pareto_rows]
    colors = ["#2ca02c", "#2ca02c", "#1f77b4", "#ff7f0e", "#d62728"][:len(c_vals)]
    bars = ax2.bar(np.arange(len(c_labels)), c_vals, color=colors, alpha=0.9)
    ax2.set_yscale("log")
    ax2.set_xticks(np.arange(len(c_labels)))
    ax2.set_xticklabels(c_labels, fontsize=7.5)
    ax2.set_ylabel("Total Audit Cost (Scalar-Judge Units, log)")
    ax2.set_title("(B) $N=10{,}000, \\varepsilon=1\\%$ Cost at Measured $\\hat{w}$")
    ax2.grid(True, axis="y", which="both", alpha=0.35)
    for b, v in zip(bars, c_vals):
        ax2.text(b.get_x() + b.get_width() / 2, v * 1.15, f"{v:,.0f}", ha="center", va="bottom", fontsize=7.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "exp15_live_prospective_and_costs.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    bank = json.loads((RES_DIR / "prospective30_bank.json").read_text())
    frozen_costs = json.loads(json.dumps(
        list(csv.DictReader((RES_DIR / "measured_cost_ratios_frozen.csv").open()))
    ))
    for r in frozen_costs:
        for k in ("w_llm_ratio", "w_total_wall_ratio", "w_char_ratio", "scalar_mean_s", "witness_llm_mean_s", "lean_verify_mean_s"):
            r[k] = float(r[k])

    judges = ["agy_gemini4", "codex_gpt6_astra"]
    all_records: list[dict[str, Any]] = []
    live_summary: dict[str, Any] = {}

    for judge in judges:
        print(f"=== Running live Prospective-30 on {judge} ===", flush=True)
        out_jsonl = RES_DIR / f"preds_live_{judge}.jsonl"
        done_map: dict[str, dict[str, Any]] = {}
        if out_jsonl.exists():
            for line in out_jsonl.read_text().splitlines():
                if line.strip():
                    rec = json.loads(line)
                    done_map[rec["item_id"]] = rec
        todo = [item for item in bank if item["item_id"] not in done_map]
        print(f"  {judge}: {len(done_map)} cached, {len(todo)} remaining", flush=True)
        if todo:
            with ThreadPoolExecutor(max_workers=4) as ex:
                futs = {ex.submit(eval_item_pair, judge, item): item["item_id"] for item in todo}
                for idx, fut in enumerate(as_completed(futs), 1):
                    rec = fut.result()
                    done_map[rec["item_id"]] = rec
                    with out_jsonl.open("a") as f:
                        f.write(json.dumps(rec) + "\n")
                    print(
                        f"  [{judge} {len(done_map)}/{len(bank)}] {rec['item_id']}: "
                        f"sc={rec['scalar_flag']} ({rec['scalar_wall_s']}s) "
                        f"wi={rec['witness_certified']} ({rec['verify_reason']}, {rec['witness_wall_s']}s+{rec['lean_wall_s']}s)",
                        flush=True,
                    )
        recs = [done_map[item["item_id"]] for item in bank]
        all_records.extend(recs)
        out_jsonl.write_text("\n".join(json.dumps(r) for r in recs) + "\n")

        clean = [r for r in recs if r["y"] == 1]
        defective = [r for r in recs if r["y"] == 0]
        sc_fp = sum(1 for r in clean if r["scalar_flag"])
        sc_tp = sum(1 for r in defective if r["scalar_flag"])
        wi_fp = sum(1 for r in clean if r["witness_certified"])
        wi_tp = sum(1 for r in defective if r["witness_certified"])
        sc_mean_s = float(np.mean([r["scalar_wall_s"] for r in recs]))
        wi_mean_s = float(np.mean([r["witness_wall_s"] for r in recs]))
        lean_mean_s = float(np.mean([r["lean_wall_s"] for r in recs]))
        lean_nz = [r["lean_wall_s"] for r in recs if r["lean_wall_s"] > 0]
        sc_ch = float(np.mean([r["scalar_chars"] for r in recs]))
        wi_ch = float(np.mean([r["witness_chars"] for r in recs]))

        live_summary[judge] = {
            "n_items": len(recs),
            "n_clean": len(clean),
            "n_defective": len(defective),
            "scalar_ok": sum(1 for r in recs if r["scalar_ok"]),
            "witness_ok": sum(1 for r in recs if r["witness_ok"]),
            "scalar_fp": sc_fp,
            "scalar_fpr": round(sc_fp / len(clean), 4),
            "scalar_tp": sc_tp,
            "scalar_sens": round(sc_tp / len(defective), 4),
            "witness_fp": wi_fp,
            "witness_fpr": round(wi_fp / len(clean), 4),
            "witness_tp": wi_tp,
            "witness_sens": round(wi_tp / len(defective), 4),
            "witness_sens_cp95_lo": round(cp_lower(wi_tp, len(defective)), 4),
            "scalar_mean_s": round(sc_mean_s, 2),
            "witness_llm_mean_s": round(wi_mean_s, 2),
            "lean_mean_s_all": round(lean_mean_s, 3),
            "lean_mean_s_invoked": round(float(np.mean(lean_nz)), 3) if lean_nz else 0.0,
            "w_llm_ratio": round(wi_mean_s / sc_mean_s, 3),
            "w_total_wall_ratio": round((wi_mean_s + lean_mean_s) / sc_mean_s, 3),
            "w_char_ratio": round(wi_ch / max(sc_ch, 1.0), 3),
        }
        print(judge, json.dumps(live_summary[judge], indent=2))

    # Recompute N=10,000, eps=1% cost Pareto using real measured w_hat vs conservative w=5x
    # Reference witness hypergeometric draws at N=10,000, eps=1%, s_w=95.8% (or P9 96.3%): q_hyp = 305
    # Reference noisy scalar (alpha=5%, s=80%): q_noisy = 9,776
    w_frozen_median = float(np.median([r["w_total_wall_ratio"] for r in frozen_costs]))
    w_live_max = max(v["w_total_wall_ratio"] for v in live_summary.values())
    q_hyp_10k = 305
    q_noisy_10k = 9776
    pareto_rows = [
        {
            "scenario": f"Witness\n(P9/P10 $\\hat{{w}}$={w_frozen_median:.2f}x)",
            "w_used": round(w_frozen_median, 3),
            "q": q_hyp_10k,
            "total_cost_units": round(w_frozen_median * q_hyp_10k, 1),
            "speedup_vs_noisy": round(q_noisy_10k / (w_frozen_median * q_hyp_10k), 2),
        },
        {
            "scenario": f"Witness\n(Live $\\hat{{w}}$={w_live_max:.2f}x)",
            "w_used": round(w_live_max, 3),
            "q": q_hyp_10k,
            "total_cost_units": round(w_live_max * q_hyp_10k, 1),
            "speedup_vs_noisy": round(q_noisy_10k / (w_live_max * q_hyp_10k), 2),
        },
        {
            "scenario": "Witness\n(Exp 12 $w$=5.0x)",
            "w_used": 5.0,
            "q": q_hyp_10k,
            "total_cost_units": round(5.0 * q_hyp_10k, 1),
            "speedup_vs_noisy": round(q_noisy_10k / (5.0 * q_hyp_10k), 2),
        },
        {
            "scenario": "Noisy Scalar\n($w$=1.0x)",
            "w_used": 1.0,
            "q": q_noisy_10k,
            "total_cost_units": float(q_noisy_10k),
            "speedup_vs_noisy": 1.0,
        },
        {
            "scenario": "Sel. Human\n($h$=100x)",
            "w_used": 100.0,
            "q": 10000,
            "total_cost_units": 163810.8,
            "speedup_vs_noisy": round(q_noisy_10k / 163810.8, 3),
        },
    ]
    write_csv(RES_DIR / "pareto_measured_costs.csv", pareto_rows)
    write_csv(RES_DIR / "live_prospective_records.csv", all_records)

    summary = {
        "frozen_measured_costs": frozen_costs,
        "live_prospective_30": live_summary,
        "w_frozen_median": round(w_frozen_median, 3),
        "w_live_max": round(w_live_max, 3),
        "pareto_N10000_eps1pct": pareto_rows,
    }
    (RES_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    make_figure(frozen_costs, live_summary, pareto_rows)
    print("=== EXP 15 COMPLETE ===")


if __name__ == "__main__":
    main()
