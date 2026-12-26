"""Unit tests for Experiment 14 Lean.Environment scaling and fixed VeriBench parser."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_exp14", EXP_DIR / "scripts/run_exp14.py")
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_fixed_parser_preserves_depth0_let_and_have() -> None:
    sample = """theorem foo (x : Nat) :
  let y := x + 1
  have h : y > 0 := by omega
  y = x + 1 := by
  rfl
"""
    stmt, had_lh, was_eq = mod.extract_theorem_statement_fixed(sample)
    assert had_lh is True
    assert was_eq is False
    assert "y = x + 1" in stmt
    assert "rfl" not in stmt


def test_fixed_parser_strips_equation_style_proof() -> None:
    sample = """theorem bar : ∀ n : Nat, n = n
  | 0 => rfl
  | n + 1 => rfl
"""
    stmt, had_lh, was_eq = mod.extract_theorem_statement_fixed(sample)
    assert was_eq is True
    assert "∀ n : Nat, n = n" in stmt
    assert "rfl" not in stmt


def test_fixed_parser_preserves_match_in_type() -> None:
    sample = """theorem match_in_type (n : Nat) :
  match n with
  | 0 => True
  | _ + 1 => True := by
  cases n <;> trivial
"""
    stmt, had_lh, was_eq = mod.extract_theorem_statement_fixed(sample)
    assert was_eq is False
    assert "| 0 => True" in stmt
    assert "| _ + 1 => True" in stmt
    assert "trivial" not in stmt


def test_exp14_receipts_consistent() -> None:
    s = json.loads((EXP_DIR / "results/summary.json").read_text())
    pa = s["part_a_init_std_lean_env"]
    pb = s["part_b_veribench_fixed"]
    assert pa["total_raw_constants"] > 100000
    assert pa["retained_theorems"] > 5000
    assert pa["active_modules"] > 100
    assert pb["n_gold_files"] == 896
    assert pb["n_agent_files"] == 368
    assert pb["gold_let_have_preserved"] >= 25
    assert pb["agent_let_have_preserved"] >= 15
    assert pb["log_log_slope"] < -0.95
