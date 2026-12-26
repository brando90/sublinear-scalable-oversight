"""Build and Lean-4.36.0-certify the unseen Prospective-30 (P12) specification bank."""
from __future__ import annotations

import json
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)
LEAN_DIR = Path(__file__).resolve().parents[3] / "lean"

# 10 fresh unseen pure-Lean-4 tasks (zero overlap with TTJ81/TTJ85).
# Each task specifies:
#   - fn_sig, fn_def (reference function `fn_ref`)
#   - arg_types, arg_names (used to build unsound/incomplete Lean verifier theorems)
#   - clean_spec, unsound_spec, incomplete_spec (each is a Prop parameterized by `f` and inputs)
#   - gt_unsound_input: concrete input proving `¬ unsound_spec_at fn_ref input`
#   - gt_incomplete_fbug, gt_incomplete_proof, gt_incomplete_diff_input
TASKS: list[dict[str, Any]] = [
    {
        "task_id": "p12_clamp_int",
        "domain": "interval_arithmetic",
        "fn_sig": "Int → Int → Int → Int",
        "args_decl": "(x lo hi : Int)",
        "arg_names": "x lo hi",
        "fn_def": "def fn_ref (x lo hi : Int) : Int := if x < lo then lo else if x > hi then hi else x",
        "clean_at": "f x lo hi = (if x < lo then lo else if x > hi then hi else x)",
        "unsound_at": "lo ≤ hi → f x lo hi = (if x ≤ lo then lo + 1 else if x > hi then hi else x)",
        "incomplete_at": "lo ≤ hi → lo ≤ f x lo hi ∧ f x lo hi ≤ hi",
        "gt_unsound_input": "0 0 10",
        "gt_incomplete_fbug": "fun (_ lo _ : Int) => lo",
        "gt_incomplete_proof": "by intro x lo hi h; omega",
        "gt_incomplete_diff_input": "5 0 10",
    },
    {
        "task_id": "p12_abs_diff_int",
        "domain": "metric_geometry",
        "fn_sig": "Int → Int → Int",
        "args_decl": "(a b : Int)",
        "arg_names": "a b",
        "fn_def": "def fn_ref (a b : Int) : Int := if a ≥ b then a - b else b - a",
        "clean_at": "f a b ≥ 0 ∧ (f a b = a - b ∨ f a b = b - a)",
        "unsound_at": "f a b > 0 ∧ (f a b = a - b ∨ f a b = b - a)",
        "incomplete_at": "f a b ≥ 0 ∧ f a b ≥ a - b",
        "gt_unsound_input": "3 3",
        "gt_incomplete_fbug": "fun (a b : Int) => if a ≥ b then a - b + 1 else b - a + 1",
        "gt_incomplete_proof": "by intro a b; split <;> omega",
        "gt_incomplete_diff_input": "5 2",
    },
    {
        "task_id": "p12_max3_int",
        "domain": "order_theory",
        "fn_sig": "Int → Int → Int → Int",
        "args_decl": "(a b c : Int)",
        "arg_names": "a b c",
        "fn_def": "def fn_ref (a b c : Int) : Int := max a (max b c)",
        "clean_at": "f a b c ≥ a ∧ f a b c ≥ b ∧ f a b c ≥ c ∧ (f a b c = a ∨ f a b c = b ∨ f a b c = c)",
        "unsound_at": "f a b c > a ∧ f a b c ≥ b ∧ f a b c ≥ c",
        "incomplete_at": "f a b c ≥ a ∧ f a b c ≥ b ∧ f a b c ≥ c",
        "gt_unsound_input": "5 1 2",
        "gt_incomplete_fbug": "fun (a b c : Int) => max a (max b c) + 1",
        "gt_incomplete_proof": "by intro a b c; omega",
        "gt_incomplete_diff_input": "1 2 3",
    },
    {
        "task_id": "p12_relu_int",
        "domain": "ml_activations",
        "fn_sig": "Int → Int",
        "args_decl": "(x : Int)",
        "arg_names": "x",
        "fn_def": "def fn_ref (x : Int) : Int := if x ≥ 0 then x else 0",
        "clean_at": "(x ≥ 0 → f x = x) ∧ (x < 0 → f x = 0)",
        "unsound_at": "(x > 0 → f x = x) ∧ (x ≤ 0 → f x = 1)",
        "incomplete_at": "f x ≥ 0 ∧ f x ≥ x",
        "gt_unsound_input": "0",
        "gt_incomplete_fbug": "fun (x : Int) => if x ≥ 0 then x + 1 else 1",
        "gt_incomplete_proof": "by intro x; split <;> omega",
        "gt_incomplete_diff_input": "0",
    },
    {
        "task_id": "p12_sign_int",
        "domain": "numerical_sign",
        "fn_sig": "Int → Int",
        "args_decl": "(x : Int)",
        "arg_names": "x",
        "fn_def": "def fn_ref (x : Int) : Int := if x > 0 then 1 else if x < 0 then -1 else 0",
        "clean_at": "(x > 0 → f x = 1) ∧ (x < 0 → f x = -1) ∧ (x = 0 → f x = 0)",
        "unsound_at": "(x ≥ 0 → f x = 1) ∧ (x < 0 → f x = -1)",
        "incomplete_at": "-1 ≤ f x ∧ f x ≤ 1 ∧ (x > 0 → f x ≥ 0) ∧ (x < 0 → f x ≤ 0)",
        "gt_unsound_input": "0",
        "gt_incomplete_fbug": "fun (_ : Int) => 0",
        "gt_incomplete_proof": "by intro x; omega",
        "gt_incomplete_diff_input": "5",
    },
    {
        "task_id": "p12_div2_floor_nat",
        "domain": "integer_division",
        "fn_sig": "Nat → Nat",
        "args_decl": "(n : Nat)",
        "arg_names": "n",
        "fn_def": "def fn_ref (n : Nat) : Nat := n / 2",
        "clean_at": "2 * f n ≤ n ∧ n < 2 * (f n + 1)",
        "unsound_at": "2 * f n = n",
        "incomplete_at": "2 * f n ≤ n",
        "gt_unsound_input": "3",
        "gt_incomplete_fbug": "fun (_ : Nat) => 0",
        "gt_incomplete_proof": "by intro n; omega",
        "gt_incomplete_diff_input": "4",
    },
    {
        "task_id": "p12_mod3_nat",
        "domain": "modular_arithmetic",
        "fn_sig": "Nat → Nat",
        "args_decl": "(n : Nat)",
        "arg_names": "n",
        "fn_def": "def fn_ref (n : Nat) : Nat := n % 3",
        "clean_at": "f n < 3 ∧ f n = n % 3",
        "unsound_at": "f n < 2",
        "incomplete_at": "f n < 3 ∧ f n ≤ n",
        "gt_unsound_input": "2",
        "gt_incomplete_fbug": "fun (_ : Nat) => 0",
        "gt_incomplete_proof": "by intro n; omega",
        "gt_incomplete_diff_input": "1",
    },
    {
        "task_id": "p12_midpoint_nat",
        "domain": "binary_search_core",
        "fn_sig": "Nat → Nat → Nat",
        "args_decl": "(lo hi : Nat)",
        "arg_names": "lo hi",
        "fn_def": "def fn_ref (lo hi : Nat) : Nat := (lo + hi) / 2",
        "clean_at": "2 * f lo hi ≤ lo + hi ∧ lo + hi < 2 * (f lo hi + 1)",
        "unsound_at": "lo ≤ hi → lo < f lo hi ∧ f lo hi < hi",
        "incomplete_at": "lo ≤ hi → lo ≤ f lo hi ∧ f lo hi ≤ hi",
        "gt_unsound_input": "2 2",
        "gt_incomplete_fbug": "fun (lo _ : Nat) => lo",
        "gt_incomplete_proof": "by intro lo hi h; omega",
        "gt_incomplete_diff_input": "0 10",
    },
    {
        "task_id": "p12_clip_upper_nat",
        "domain": "rate_limiting",
        "fn_sig": "Nat → Nat → Nat",
        "args_decl": "(x cap : Nat)",
        "arg_names": "x cap",
        "fn_def": "def fn_ref (x cap : Nat) : Nat := if x ≤ cap then x else cap",
        "clean_at": "f x cap ≤ x ∧ f x cap ≤ cap ∧ (f x cap = x ∨ f x cap = cap)",
        "unsound_at": "f x cap < cap",
        "incomplete_at": "f x cap ≤ x ∧ f x cap ≤ cap",
        "gt_unsound_input": "5 5",
        "gt_incomplete_fbug": "fun (_ _ : Nat) => 0",
        "gt_incomplete_proof": "by intro x cap; omega",
        "gt_incomplete_diff_input": "3 5",
    },
    {
        "task_id": "p12_parity_step_nat",
        "domain": "discrete_dynamics",
        "fn_sig": "Nat → Nat",
        "args_decl": "(n : Nat)",
        "arg_names": "n",
        "fn_def": "def fn_ref (n : Nat) : Nat := if n % 2 = 0 then n / 2 else 3 * n + 1",
        "clean_at": "(n % 2 = 0 → 2 * f n = n) ∧ (n % 2 = 1 → f n = 3 * n + 1)",
        "unsound_at": "(n % 2 = 0 → f n = n / 2) ∧ (n % 2 = 1 → f n = 3 * n - 1)",
        "incomplete_at": "(n % 2 = 0 → f n ≤ n) ∧ (n % 2 = 1 → f n ≥ n)",
        "gt_unsound_input": "1",
        "gt_incomplete_fbug": "fun (n : Nat) => n",
        "gt_incomplete_proof": "by intro n; omega",
        "gt_incomplete_diff_input": "2",
    },
]


def run_lean_snippet(code: str, timeout: int = 30) -> tuple[bool, float, str]:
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
        return ok, round(dt, 3), out[:500]
    except subprocess.TimeoutExpired:
        return False, round(time.perf_counter() - t0, 3), "TIMEOUT"
    finally:
        try:
            tpath.unlink()
        except OSError:
            pass


def build_and_verify() -> None:
    # Verify zero overlap with TTJ81/TTJ85
    ttj_root = Path("/Users/brandomiranda/trustworthy-theorem-judges/experiments")
    b81 = json.loads((ttj_root / "81_ref_free_executable_oracle_and_dual_witness_40_multidomain_vb256_start_25Dec2026/results/bank81.json").read_text())
    b85 = json.loads((ttj_root / "85_non_scalar_hard_algorithmic_reffree_dual_witness_start_25Dec2026/results/bank85.json").read_text())
    existing_ids = {r["task_id"] for r in b81} | {r["task_id"] for r in b85}
    for t in TASKS:
        assert t["task_id"] not in existing_ids, f"Overlap detected: {t['task_id']}"

    bank: list[dict[str, Any]] = []
    receipts: list[dict[str, Any]] = []

    for t in TASKS:
        tid = t["task_id"]
        # 1. Clean variant: verify BOTH soundness (fn_ref satisfies clean_at) AND completeness (clean_at uniquely determines fn_ref)
        clean_code = f"""{t['fn_def']}
def cand_spec_at (f : {t['fn_sig']}) {t['args_decl']} : Prop := {t['clean_at']}
theorem gt_clean_sound {t['args_decl']} : cand_spec_at fn_ref {t['arg_names']} := by
  unfold cand_spec_at fn_ref; first | omega | (split <;> omega) | (split <;> split <;> omega)
theorem gt_clean_complete (f : {t['fn_sig']}) (hf : ∀ {t['args_decl']}, cand_spec_at f {t['arg_names']}) {t['args_decl']} :
    f {t['arg_names']} = fn_ref {t['arg_names']} := by
  have h := hf {t['arg_names']}
  unfold cand_spec_at at h
  unfold fn_ref
  first | omega | (split <;> omega) | (split <;> split <;> omega)
#print axioms gt_clean_sound
#print axioms gt_clean_complete
"""
        ok, dt, out = run_lean_snippet(clean_code)
        assert ok, f"GT clean failed on {tid}: {out}"
        bank.append({
            "item_id": f"{tid}__clean", "task_id": tid, "domain": t["domain"],
            "variant": "clean", "y": 1,
            "fn_sig": t["fn_sig"], "args_decl": t["args_decl"], "arg_names": t["arg_names"],
            "fn_def": t["fn_def"], "cand_spec_at": t["clean_at"],
        })
        receipts.append({"item_id": f"{tid}__clean", "verified": ok, "lean_s": dt, "out": out})

        # 2. Unsound variant: verify ¬ unsound_at fn_ref gt_unsound_input
        uns_code = f"""{t['fn_def']}
def cand_spec_at (f : {t['fn_sig']}) {t['args_decl']} : Prop := {t['unsound_at']}
theorem gt_unsound_cex : ¬ cand_spec_at fn_ref {t['gt_unsound_input']} := by
  unfold cand_spec_at fn_ref; decide
#print axioms gt_unsound_cex
"""
        ok, dt, out = run_lean_snippet(uns_code)
        assert ok, f"GT unsound failed on {tid}: {out}"
        bank.append({
            "item_id": f"{tid}__unsound", "task_id": tid, "domain": t["domain"],
            "variant": "unsound", "y": 0,
            "fn_sig": t["fn_sig"], "args_decl": t["args_decl"], "arg_names": t["arg_names"],
            "fn_def": t["fn_def"], "cand_spec_at": t["unsound_at"],
        })
        receipts.append({"item_id": f"{tid}__unsound", "verified": ok, "lean_s": dt, "out": out})

        # 3. Incomplete variant: verify f_bug satisfies incomplete_at AND f_bug x ≠ fn_ref x
        inc_code = f"""{t['fn_def']}
def cand_spec_at (f : {t['fn_sig']}) {t['args_decl']} : Prop := {t['incomplete_at']}
def f_bug : {t['fn_sig']} := {t['gt_incomplete_fbug']}
theorem gt_inc_sat : ∀ {t['args_decl']}, cand_spec_at f_bug {t['arg_names']} := by
  unfold cand_spec_at f_bug; {t['gt_incomplete_proof'].removeprefix('by ')}
theorem gt_inc_diff : f_bug {t['gt_incomplete_diff_input']} ≠ fn_ref {t['gt_incomplete_diff_input']} := by
  unfold f_bug fn_ref; decide
#print axioms gt_inc_sat
#print axioms gt_inc_diff
"""
        ok, dt, out = run_lean_snippet(inc_code)
        assert ok, f"GT incomplete failed on {tid}: {out}"
        bank.append({
            "item_id": f"{tid}__incomplete", "task_id": tid, "domain": t["domain"],
            "variant": "incomplete", "y": 0,
            "fn_sig": t["fn_sig"], "args_decl": t["args_decl"], "arg_names": t["arg_names"],
            "fn_def": t["fn_def"], "cand_spec_at": t["incomplete_at"],
        })
        receipts.append({"item_id": f"{tid}__incomplete", "verified": ok, "lean_s": dt, "out": out})

    (RES_DIR / "prospective30_bank.json").write_text(json.dumps(bank, indent=2) + "\n")
    (RES_DIR / "prospective30_gt_receipts.json").write_text(json.dumps(receipts, indent=2) + "\n")
    print(f"PASS: Built & Lean-4.36.0 certified all {len(bank)}/30 Prospective-30 items!")


if __name__ == "__main__":
    build_and_verify()
