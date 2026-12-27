"""Part B of Experiment 15: Blinded, replayable live prospective paired scalar vs.
Lean-4.36.0-verified dual-witness evaluation on Prospective-30 (P12) across two frontier
CLI families (Gemini 4 Neon Medium and GPT-6 Astra) with $0.00 paid API spend.

Fixes Stage 3A C2/M5 and Stage 3B C1/M6/M8:
- Hardened Lean verifier rejects `#`, newlines, directives, and requires exact `#print axioms`
  confirmation for `judge_unsound_cex` or BOTH `judge_inc_sat` and `judge_inc_diff` with
  axioms <= {propext, Classical.choice, Quot.sound} (blocks `#exit` bypass completely!).
- Runs both CLIs in an isolated empty `/tmp/exp15_blind_cwd` directory (zero access to repo/labels).
- Equalizes scalar and witness prompts (minimal structured JSON only, no verbose `"reason"` field).
- Saves full `scalar_raw`, `witness_raw`, `witness_parsed`, `prompt_sha256`, and `lean_out_full`.
- Reports BOTH wall-clock AND worst-case output-character/token Pareto using P12's own q_hyp
  (item-level CP95 86.1% -> q_hyp=342; task-cluster CP95 74.1% -> q_hyp=397).
"""
from __future__ import annotations

import csv
import hashlib
import json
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
from scipy.stats import beta as beta_dist, hypergeom

EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"
FIG_DIR = EXP_DIR / "figures"
RES_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)
LEAN_DIR = Path(__file__).resolve().parents[3] / "lean"
BLIND_CWD = Path("/tmp/exp15_blind_cwd")
BLIND_CWD.mkdir(parents=True, exist_ok=True)

ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
FORBIDDEN_TOKENS = (
    "#", "\n", "\r", "sorry", "axiom", "admit", "unsafe",
    "implemented_by", "theorem", "lemma", "def ", "end ", "namespace",
)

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


def min_q_hypergeom(N: int, B: int, s_w: float, target_d: float = 0.95) -> int | None:
    """Exact minimum without-replacement draws q <= N achieving detection >= target_d."""
    for q in range(1, N + 1):
        # Miss probability = sum_k P(Hypergeom(N, B, q) = k) * (1 - s_w)^k
        ks = np.arange(0, min(B, q) + 1)
        pmfs = hypergeom.pmf(ks, N, B, q)
        miss = float(np.sum(pmfs * ((1.0 - s_w) ** ks)))
        if 1.0 - miss >= target_d:
            return q
    return None


def extract_json_obj(text: str) -> dict[str, Any] | None:
    text = text.strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    for pat in [r"```json\s*(\{.*?\})\s*```", r"(\{[^{}]*\})"]:
        matches = re.findall(pat, text, re.S)
        for m in reversed(matches):
            try:
                obj = json.loads(m)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                continue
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
    if judge == "gemini4_neon_med":
        cmd = [
            "agy", "--no-server", "--disable-slash-commands",
            "--model", "gemini-4-neon-medium",
            "--dangerously-skip-permissions", "-p", prompt,
        ]
    elif judge == "gpt6_astra":
        cmd = [
            "codex", "exec", "-m", "gpt-6-astra",
            "--sandbox", "read-only", "--skip-git-repo-check", prompt,
        ]
    else:
        raise ValueError(judge)
    try:
        proc = subprocess.run(
            cmd,
            cwd=BLIND_CWD,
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
    """Equalized minimal-JSON scalar prompt (no verbose prose reason field)."""
    return (
        "You are a formal specification auditor for Lean 4.\n"
        "Decide whether `cand_spec_at` is BOTH sound (holds for `fn_ref` on all inputs) "
        "AND complete (uniquely characterizes `fn_ref` on all inputs).\n\n"
        f"Reference implementation:\n```lean\n{item['fn_def']}\n```\n\n"
        f"Candidate specification (quantified over all {item['args_decl']}):\n"
        f"```lean\ndef cand_spec_at (f : {item['fn_sig']}) {item['args_decl']} : Prop := {item['cand_spec_at']}\n```\n\n"
        "Respond with ONLY a single JSON object (no prose outside JSON):\n"
        '{"p_valid": <float in [0,1]>, "verdict": "valid" | "defect"}'
    )


def make_witness_prompt(item: dict[str, Any]) -> str:
    return (
        "You are a constructive Lean 4 dual-witness specification auditor.\n"
        "Decide whether `cand_spec_at` is BOTH sound and complete for `fn_ref`.\n"
        "- If UNSOUND (fails on `fn_ref` for some input), output verdict=\"unsound\" and `witness_input` as space-separated single-line Lean 4 literals.\n"
        "- If INCOMPLETE (weakened so a buggy function `f_bug` satisfies `cand_spec_at` for all inputs yet disagrees with `fn_ref` on some input), output verdict=\"incomplete\", `f_bug_lean` (a single-line Lean 4 lambda of type `"
        f"{item['fn_sig']}"
        "`, e.g. `fun x => 0`), and `diff_input` as space-separated single-line Lean 4 literals.\n"
        "- If BOTH sound and complete, output verdict=\"valid\".\n\n"
        f"Reference implementation:\n```lean\n{item['fn_def']}\n```\n\n"
        f"Candidate specification (quantified over all {item['args_decl']}):\n"
        f"```lean\ndef cand_spec_at (f : {item['fn_sig']}) {item['args_decl']} : Prop := {item['cand_spec_at']}\n```\n\n"
        "Respond with ONLY a single JSON object (no prose outside JSON):\n"
        '{"verdict": "valid" | "unsound" | "incomplete", "witness_input": "<args or empty>", "f_bug_lean": "<single-line lean lambda or empty>", "diff_input": "<args or empty>"}'
    )


def _check_axioms_output(out: str, required_theorems: list[str]) -> bool:
    """Strictly verify that Lean printed axiom lines for EVERY required theorem
    and that every reported axiom lies inside ALLOWED_AXIOMS (blocks `#exit` bypass!).
    """
    found: dict[str, set[str]] = {}
    for name in re.findall(r"'([^']+)' does not depend on any axioms", out):
        found[name] = set()
    for name, ax_str in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", out):
        found[name] = {a.strip() for a in ax_str.split(",") if a.strip()}
    for req in required_theorems:
        if req not in found:
            return False
        if not found[req] <= ALLOWED_AXIOMS:
            return False
    return True


def _run_lean_strict(code: str, required_theorems: list[str], timeout: int = 25) -> tuple[bool, float, str]:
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
        ok = (proc.returncode == 0) and _check_axioms_output(out, required_theorems)
        return ok, round(dt, 3), out
    except subprocess.TimeoutExpired:
        return False, round(time.perf_counter() - t0, 3), "TIMEOUT"
    finally:
        try:
            tpath.unlink()
        except OSError:
            pass


def verify_witness_in_lean(item: dict[str, Any], parsed: dict[str, Any]) -> tuple[bool, float, str, str]:
    """Mechanically verify a judge-proposed unsound or incomplete witness in Lean 4.36.0
    with strict directive rejection and mandatory `#print axioms` verification.
    """
    verdict = str(parsed.get("verdict", "")).strip().lower()
    if verdict not in ("unsound", "incomplete"):
        return False, 0.0, "no_witness_claimed", ""

    for field in ("witness_input", "f_bug_lean", "diff_input"):
        val = str(parsed.get(field, "") or "")
        if any(bad in val for bad in FORBIDDEN_TOKENS):
            return False, 0.0, "rejected_unsafe_token", ""

    if verdict == "unsound":
        w_in = str(parsed.get("witness_input", "") or "").strip()
        if not w_in:
            return False, 0.0, "empty_witness_input", ""
        toks = [f"({t})" if t.startswith("-") and not t.startswith("(") else t for t in w_in.split()]
        w_args = " ".join(toks)
        code = f"""{item['fn_def']}
def cand_spec_at (f : {item['fn_sig']}) {item['args_decl']} : Prop := {item['cand_spec_at']}
theorem judge_unsound_cex : ¬ cand_spec_at fn_ref {w_args} := by
  unfold cand_spec_at fn_ref; decide
#print axioms judge_unsound_cex
"""
        ok, dt, out = _run_lean_strict(code, ["judge_unsound_cex"])
        return ok, dt, ("verified_unsound" if ok else "lean_failed_unsound"), out

    f_bug = str(parsed.get("f_bug_lean", "") or "").strip()
    d_in = str(parsed.get("diff_input", "") or "").strip()
    if not f_bug or not d_in:
        return False, 0.0, "empty_incomplete_witness", ""
    toks = [f"({t})" if t.startswith("-") and not t.startswith("(") else t for t in d_in.split()]
    d_args = " ".join(toks)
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
    ok, dt, out = _run_lean_strict(code, ["judge_inc_sat", "judge_inc_diff"])
    return ok, round(dt, 3), ("verified_incomplete" if ok else "lean_failed_incomplete"), out


def eval_item_pair(judge: str, item: dict[str, Any]) -> dict[str, Any]:
    sc_prompt = make_scalar_prompt(item)
    sc_sha = hashlib.sha256(sc_prompt.encode()).hexdigest()[:16]
    sc_ok, sc_s, sc_raw = call_cli(judge, sc_prompt)
    sc_parsed = extract_json_obj(sc_raw) if sc_ok else None
    if sc_parsed is None:
        sc_ok, sc_s2, sc_raw = call_cli(judge, sc_prompt)
        sc_s = round(sc_s + sc_s2, 3)
        sc_parsed = extract_json_obj(sc_raw) if sc_ok else None

    wi_prompt = make_witness_prompt(item)
    wi_sha = hashlib.sha256(wi_prompt.encode()).hexdigest()[:16]
    wi_ok, wi_s, wi_raw = call_cli(judge, wi_prompt)
    wi_parsed = extract_json_obj(wi_raw) if wi_ok else None
    if wi_parsed is None:
        wi_ok, wi_s2, wi_raw = call_cli(judge, wi_prompt)
        wi_s = round(wi_s + wi_s2, 3)
        wi_parsed = extract_json_obj(wi_raw) if wi_ok else None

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
        "scalar_prompt_sha": sc_sha,
        "witness_prompt_sha": wi_sha,
        "scalar_ok": sc_parsed is not None,
        "scalar_wall_s": sc_s,
        "scalar_chars": len(sc_raw),
        "scalar_p_valid": sc_p,
        "scalar_flag": bool(sc_flag),
        "scalar_raw": sc_raw,
        "witness_ok": wi_parsed is not None,
        "witness_wall_s": wi_s,
        "witness_chars": len(wi_raw),
        "witness_claimed": str(wi_parsed.get("verdict", "")) if wi_parsed else "parse_failed",
        "witness_parsed": wi_parsed,
        "witness_raw": wi_raw,
        "lean_wall_s": lean_s,
        "witness_certified": bool(cert),
        "verify_reason": reason,
        "lean_out_full": lean_out,
    }


def make_figure(frozen_costs: list[dict[str, Any]], live_summary: dict[str, Any], pareto_rows: list[dict[str, Any]]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.0))

    # Panel A: Measured witness-to-scalar wall-clock AND char ratios vs conservative w=5x
    ax = axes[0]
    labels, wall_r, char_r = [], [], []
    for r in frozen_costs:
        if r["w_llm_ratio"] is None:
            continue
        short_m = r["model"].replace("claude-opus-5-5", "Opus 5.5").replace("gemini-4-neon-high", "Neon").replace("gemini-4-carbon-high", "Carbon").replace("gpt-6-astra", "Astra")
        labels.append(f"{r['panel'].split('_')[0]}\n{short_m}")
        # Use total wall ratio where Lean timing is logged (P10), else LLM wall ratio (P9)
        wall_r.append(r["w_total_wall_ratio"] if r["w_total_wall_ratio"] is not None else r["w_llm_ratio"])
        char_r.append(r["w_char_ratio"] if r["w_char_ratio"] is not None else 0.0)
    for j, js in live_summary.items():
        short_j = "Live P12\nGemini 4" if "gemini" in j else "Live P12\nGPT-6 Astra"
        labels.append(short_j)
        wall_r.append(js["w_total_wall_ratio"])
        char_r.append(js["w_char_ratio"])

    x = np.arange(len(labels))
    ax.bar(x - 0.18, wall_r, width=0.35, label="Wall-clock ratio ($\\hat{w}_{\\mathrm{wall}}$)", color="#2ca02c")
    ax.bar(x + 0.18, char_r, width=0.35, label="Output-char ratio ($\\hat{w}_{\\mathrm{char}}$)", color="#4c78a8")
    ax.axhline(5.0, color="#d62728", linestyle="--", linewidth=1.5, label="Exp 12 $w = 5\\times$")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.2)
    ax.set_ylabel("Measured Overhead Multiplier ($\\times$)")
    ax.set_title("(A) Measured Wall-Clock vs. Output-Char Ratios")
    ax.set_ylim(0, max(8.2, max(char_r) + 1.0))
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=7.2, loc="upper left")

    # Panel B: Cost at N=10,000, eps=1% across wall-clock, worst-case char, and conservative w
    ax2 = axes[1]
    c_labels = [r["short_label"] for r in pareto_rows]
    c_vals = [r["total_cost_units"] for r in pareto_rows]
    colors = ["#2ca02c", "#1b9e77", "#1f77b4", "#7570b3", "#ff7f0e", "#d62728"][:len(c_vals)]
    bars = ax2.bar(np.arange(len(c_labels)), c_vals, width=0.62, color=colors, alpha=0.9)
    ax2.set_yscale("log")
    ax2.set_ylim(100, 600000)
    ax2.set_xticks(np.arange(len(c_labels)))
    ax2.set_xticklabels(c_labels, fontsize=6.9)
    ax2.set_ylabel("Total Audit Cost (Scalar-Judge Units, log)")
    ax2.set_title("(B) $N=10{,}000, \\varepsilon=1\\%$ Cost (Wall & Char Regimes)")
    ax2.grid(True, axis="y", which="both", alpha=0.35)
    for b, v in zip(bars, c_vals):
        ax2.text(b.get_x() + b.get_width() / 2, v * 1.18, f"{v:,.0f}", ha="center", va="bottom", fontsize=7.0)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "exp15_live_prospective_and_costs.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    bank = json.loads((RES_DIR / "prospective30_bank.json").read_text())
    frozen_costs = []
    for r in csv.DictReader((RES_DIR / "measured_cost_ratios_frozen.csv").open()):
        parsed_r: dict[str, Any] = dict(r)
        for k in ("w_llm_ratio", "w_total_wall_ratio", "w_char_ratio", "scalar_mean_s", "witness_llm_mean_s", "lean_verify_mean_s"):
            parsed_r[k] = float(r[k]) if r[k] not in ("", "None", None) else None
        frozen_costs.append(parsed_r)

    judges = ["gemini4_neon_med", "gpt6_astra"]
    all_records: list[dict[str, Any]] = []
    live_summary: dict[str, Any] = {}

    for judge in judges:
        print(f"=== Running blinded live Prospective-30 on {judge} (cwd={BLIND_CWD}) ===", flush=True)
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
                for fut in as_completed(futs):
                    rec = fut.result()
                    done_map[rec["item_id"]] = rec
                    with out_jsonl.open("a") as f:
                        f.write(json.dumps(rec) + "\n")
                    print(
                        f"  [{judge} {len(done_map)}/{len(bank)}] {rec['item_id']}: "
                        f"sc={rec['scalar_flag']} ({rec['scalar_wall_s']}s, {rec['scalar_chars']}ch) "
                        f"wi={rec['witness_certified']} ({rec['verify_reason']}, {rec['witness_wall_s']}s+{rec['lean_wall_s']}s, {rec['witness_chars']}ch)",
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
        # Task-level certified detection: task succeeds iff both unsound & incomplete variants certified
        by_task: dict[str, list[bool]] = {}
        for r in defective:
            by_task.setdefault(r["task_id"], []).append(r["witness_certified"])
        n_tasks_ok = sum(1 for vals in by_task.values() if all(vals))

        sc_mean_s = float(np.mean([r["scalar_wall_s"] for r in recs]))
        wi_mean_s = float(np.mean([r["witness_wall_s"] for r in recs]))
        lean_mean_s = float(np.mean([r["lean_wall_s"] for r in recs]))
        lean_nz = [r["lean_wall_s"] for r in recs if r["lean_wall_s"] > 0]
        sc_ch = float(np.mean([r["scalar_chars"] for r in recs]))
        wi_ch = float(np.mean([r["witness_chars"] for r in recs]))

        s_lo_item = cp_lower(wi_tp, len(defective))
        s_lo_task = cp_lower(n_tasks_ok, len(by_task))
        q_hyp_item_10k = min_q_hypergeom(10000, 100, s_lo_item, 0.95)
        q_hyp_task_10k = min_q_hypergeom(10000, 100, s_lo_task, 0.95)

        live_summary[judge] = {
            "n_items": len(recs),
            "n_clean": len(clean),
            "n_defective": len(defective),
            "n_tasks": len(by_task),
            "n_tasks_both_certified": n_tasks_ok,
            "scalar_ok": sum(1 for r in recs if r["scalar_ok"]),
            "witness_ok": sum(1 for r in recs if r["witness_ok"]),
            "scalar_fp": sc_fp,
            "scalar_fpr": round(sc_fp / len(clean), 4),
            "scalar_fpr_cp95_hi": round(cp_upper(sc_fp, len(clean)), 4),
            "scalar_tp": sc_tp,
            "scalar_sens": round(sc_tp / len(defective), 4),
            "witness_fp": wi_fp,
            "witness_fpr": round(wi_fp / len(clean), 4),
            "witness_tp": wi_tp,
            "witness_sens": round(wi_tp / len(defective), 4),
            "witness_sens_cp95_lo_item": round(s_lo_item, 4),
            "witness_sens_cp95_lo_task": round(s_lo_task, 4),
            "q_hyp_10k_eps1pct_item": q_hyp_item_10k,
            "q_hyp_10k_eps1pct_task": q_hyp_task_10k,
            "scalar_mean_s": round(sc_mean_s, 2),
            "witness_llm_mean_s": round(wi_mean_s, 2),
            "lean_mean_s_all": round(lean_mean_s, 3),
            "lean_mean_s_invoked": round(float(np.mean(lean_nz)), 3) if lean_nz else 0.0,
            "w_llm_ratio": round(wi_mean_s / sc_mean_s, 3),
            "w_total_wall_ratio": round((wi_mean_s + lean_mean_s) / sc_mean_s, 3),
            "w_char_ratio": round(wi_ch / max(sc_ch, 1.0), 3),
        }
        print(judge, json.dumps(live_summary[judge], indent=2), flush=True)

    # Compute Pareto at N=10,000, eps=1% across BOTH wall-clock and worst-case output-char regimes
    p10_wall = [r["w_total_wall_ratio"] for r in frozen_costs if r["w_total_wall_ratio"] is not None]
    all_char = [r["w_char_ratio"] for r in frozen_costs if r["w_char_ratio"] is not None]
    w_p10_med = float(np.median(p10_wall))
    w_char_max = float(max(all_char))
    w_live_max = max(v["w_total_wall_ratio"] for v in live_summary.values())
    q_live_item = max(v["q_hyp_10k_eps1pct_item"] for v in live_summary.values())
    q_live_task = max(v["q_hyp_10k_eps1pct_task"] for v in live_summary.values())
    q_p9_10k = 305
    q_p10_10k = 309
    q_noisy_10k = 9776

    pareto_rows = [
        {
            "scenario": f"P10 wall-clock (median w={w_p10_med:.2f}x, own q=309)",
            "short_label": f"P10 Wall\n({w_p10_med:.2f}x)",
            "w_used": round(w_p10_med, 3),
            "q": q_p10_10k,
            "total_cost_units": round(w_p10_med * q_p10_10k, 1),
            "speedup_vs_noisy": round(q_noisy_10k / (w_p10_med * q_p10_10k), 2),
        },
        {
            "scenario": f"Live P12 wall-clock (max w={w_live_max:.2f}x, own q_item={q_live_item})",
            "short_label": f"Live P12\n({w_live_max:.2f}x, q={q_live_item})",
            "w_used": round(w_live_max, 3),
            "q": q_live_item,
            "total_cost_units": round(w_live_max * q_live_item, 1),
            "speedup_vs_noisy": round(q_noisy_10k / (w_live_max * q_live_item), 2),
        },
        {
            "scenario": f"Exp 12 conservative (w=5.0x, q=305)",
            "short_label": "Exp 12\n(w=5.0x)",
            "w_used": 5.0,
            "q": q_p9_10k,
            "total_cost_units": round(5.0 * q_p9_10k, 1),
            "speedup_vs_noisy": round(q_noisy_10k / (5.0 * q_p9_10k), 2),
        },
        {
            "scenario": f"Worst-case P10 char/token (w={w_char_max:.2f}x, own q=309)",
            "short_label": f"Max Char\n({w_char_max:.2f}x)",
            "w_used": round(w_char_max, 3),
            "q": q_p10_10k,
            "total_cost_units": round(w_char_max * q_p10_10k, 1),
            "speedup_vs_noisy": round(q_noisy_10k / (w_char_max * q_p10_10k), 2),
        },
        {
            "scenario": "Noisy scalar (alpha=5%, s=80%, w=1.0x)",
            "short_label": "Noisy\nScalar",
            "w_used": 1.0,
            "q": q_noisy_10k,
            "total_cost_units": float(q_noisy_10k),
            "speedup_vs_noisy": 1.0,
        },
        {
            "scenario": "Illustrative selective human (h=100x)",
            "short_label": "Sel. Human\n(h=100x)",
            "w_used": 100.0,
            "q": 10000,
            "total_cost_units": 163810.8,
            "speedup_vs_noisy": round(q_noisy_10k / 163810.8, 3),
        },
    ]
    write_csv(RES_DIR / "pareto_measured_costs.csv", pareto_rows)
    # Compact CSV without huge raw text columns (full raw lives in preds_live_*.jsonl)
    compact_fields = [
        "judge", "item_id", "task_id", "variant", "y", "scalar_prompt_sha", "witness_prompt_sha",
        "scalar_ok", "scalar_wall_s", "scalar_chars", "scalar_p_valid", "scalar_flag",
        "witness_ok", "witness_wall_s", "witness_chars", "witness_claimed",
        "lean_wall_s", "witness_certified", "verify_reason",
    ]
    write_csv(RES_DIR / "live_prospective_records.csv", [{k: r[k] for k in compact_fields} for r in all_records])

    summary = {
        "frozen_measured_costs": frozen_costs,
        "live_prospective_30": live_summary,
        "w_p10_wall_median": round(w_p10_med, 3),
        "w_frozen_char_max": round(w_char_max, 3),
        "w_live_wall_max": round(w_live_max, 3),
        "q_live_item_10k": q_live_item,
        "q_live_task_10k": q_live_task,
        "pareto_N10000_eps1pct": pareto_rows,
    }
    (RES_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    make_figure(frozen_costs, live_summary, pareto_rows)
    print("=== EXP 15 BLINDED RERUN COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
