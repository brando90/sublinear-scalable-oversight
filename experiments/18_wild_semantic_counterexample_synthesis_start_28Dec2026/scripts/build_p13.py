#!/usr/bin/env python3
"""Deterministically construct held-out P13 (WildMultiThm-26) from unseen full100 \\ slice40 files.

Zero overlap with P8-P12 and P11 (wild_slice40.json); zero file reuse between the 13 intact
clean 5.0-rated multi-theorem controls and the 13 distinct partial-coverage semantic-omission
wild multi-theorem files. Every defective file retains real non-vacuous theorems constraining
the entrypoint so Exp 16's AST screener scores 0/13 (0.0%).

Also exports the deterministic P11 (wild_slice40.json) structural completeness audit.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
EXP18_DIR = SCRIPTS_DIR.parent
RES_DIR = EXP18_DIR / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)

ROOT = EXP18_DIR.parents[1]
sys.path.insert(0, str(ROOT / "experiments/16_wild_multitheorem_multiprobe_and_spec_consistent_audit_start_26Dec2026/scripts"))
import verifier16 as v16  # noqa: E402

TTJ = Path("/Users/brandomiranda/trustworthy-theorem-judges")
E09_MAIN = TTJ / "experiments/09_prepare_packets_and_collect_human_ratings_start_28Sep2026/rating_task_packet/main_rating_task"
E86_RES = TTJ / "experiments/86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results"
E86_SCRIPTS = TTJ / "experiments/86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/scripts"
sys.path.insert(0, str(E86_SCRIPTS))
import extract_wild86 as ew86  # noqa: E402

SEED = 20261228

# 13 distinct tasks from the 36 unseen zero-sorry 5.0-rated files in full100 \ slice40
# (0/26 file overlap with P11 wild_slice40.json; 3/13 tasks disjoint from P11 and 10/13 same-task unseen files;
# 2 distinct zero-sorry 5.0 files per task).
# Each entry specifies:
#   task, clean_short, def_short, drop_decls, new_post_prop, dropped_desc, lean_sig_hint, py_entry,
#   lean_arg_types (strict deterministic Python-to-Lean input binding),
#   lean_pre, lean_spec_clean (universal Init+Std reference spec), lean_spec_def (remaining Post_prop theorems in Init+Std),
#   gt_f_bug_lean, gt_f_bug_py, gt_x_lean, gt_x_args, gt_lean_proof
P13_SPECS: list[dict[str, Any]] = [
    {
        "task": "task_03_application_entitlements",
        "clean_short": "item038",
        "def_short": "item044",
        "drop_decls": [
            "always_granted_prop", "always_granted_thm",
            "empty_entitlements_granted_prop", "empty_entitlements_granted_thm",
            "unentitled_access_prop", "unentitled_access_thm",
            "entitled_access_prop", "entitled_access_thm",
            "differs_from_safe_prop", "differs_from_safe_thm",
            "agrees_with_safe_iff_entitled_prop", "agrees_with_safe_iff_entitled_thm",
            "always_granted", "empty_entitlements", "unentitled_access", "entitled_access",
            "differs_from_safe", "agrees_with_safe",
        ],
        "new_post_prop": (
            "def Post_prop (appId : Int) (resource : String)\n"
            "    (grantedEntitlements : List String) : Prop :=\n"
            "  entitlements_irrelevant_prop appId resource grantedEntitlements ∧\n"
            "  entitlements_invariance_prop appId resource grantedEntitlements []"
        ),
        "dropped_desc": "Drops always_granted/access polarity theorems while keeping entitlements_irrelevant and invariance theorems.",
        "lean_sig_hint": "def f_bug (appId : Int) (resource : String) (granted : List String) : Bool :=",
        "py_entry": "unsafe_app_entitlements",
        "lean_arg_types": ["Int", "String", "List String"],
        "lean_pre": "def SpecPre (_appId : Int) (_resource : String) (_granted : List String) : Prop := True",
        "lean_spec_clean": (
            "def SpecPred (f : Int → String → List String → Bool) : Prop :=\n"
            "  ∀ a r g, f a r g = true"
        ),
        "lean_spec_def": (
            "def SpecPred (f : Int → String → List String → Bool) : Prop :=\n"
            "  (∀ a r g, f a r [] = f a r g) ∧\n"
            "  (∀ a r g1 g2, f a r g1 = f a r g2) ∧\n"
            "  (∀ a1 a2 r1 r2 g1 g2, f a1 r1 g1 = f a2 r2 g2)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (_appId : Int) (_resource : String) (_granted : List String) : Bool := false",
        "gt_f_bug_py": "def f_bug(app_id, resource, granted_entitlements): return False",
        "gt_x_lean": '(1 : Int) "camera" []',
        "gt_x_args": [1, "camera", []],
        "gt_lean_proof": "by refine ⟨fun _ _ _ => rfl, fun _ _ _ _ => rfl, fun _ _ _ _ _ _ => rfl⟩",
    },
    {
        "task": "task_04_integer_string_sequence",
        "clean_short": "item007",
        "def_short": "item010",
        "drop_decls": [
            "recurrence_prop", "recurrence_thm", "intercalate_prop", "intercalate_thm",
            "tokens_prop", "tokens_thm", "length_prop", "length_thm",
            "boundary_prop", "boundary_thm", "monotonicity_prop", "monotonicity_thm",
            "check_recurrence_prop", "check_intercalate_prop", "check_tokens_prop",
            "check_length_prop", "check_boundary_prop", "check_monotonicity_prop", "check_post_prop",
        ],
        "new_post_prop": (
            "def Post_prop (n : Nat) (result : String) : Prop :=\n"
            "  zero_prop n result ∧ space_count_prop n result ∧ valid_chars_prop n result"
        ),
        "dropped_desc": "Drops recurrence, intercalate, tokens, boundary, and exact-length theorems while keeping zero_prop, space_count_prop, and valid_chars_prop.",
        "lean_sig_hint": "def f_bug (n : Nat) : String :=",
        "py_entry": "string_sequence",
        "lean_arg_types": ["Nat"],
        "lean_pre": "def SpecPre (_n : Nat) : Prop := True",
        "lean_spec_clean": (
            "def SpecPred (f : Nat → String) : Prop :=\n"
            '  ∀ n, f n = String.intercalate " " ((List.range (n + 1)).map toString)'
        ),
        "lean_spec_def": (
            "def SpecPred (f : Nat → String) : Prop :=\n"
            '  (∀ n, n = 0 → f n = "0") ∧\n'
            "  (∀ n, (f n).toList.count ' ' = n) ∧\n"
            "  (∀ n, ∀ c ∈ (f n).toList, c = ' ' ∨ c.isDigit = true)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": (
            'def f_bug : Nat → String\n'
            '  | 0 => "0"\n'
            '  | n + 1 => f_bug n ++ " 0"'
        ),
        "gt_f_bug_py": "def f_bug(n): return ' '.join(['0'] * (n + 1))",
        "gt_x_lean": "(2 : Nat)",
        "gt_x_args": [2],
        "gt_lean_proof": (
            "by\n"
            "  have hcnt : ∀ n, (f_bug n).toList.count ' ' = n := by\n"
            "    intro n; induction n with\n"
            "    | zero => decide\n"
            "    | succ k ih =>\n"
            '      change (f_bug k ++ " 0").toList.count \' \' = k + 1\n'
            "      rw [String.toList_append, List.count_append, ih]\n"
            "      have h2 : (\" 0\").toList.count ' ' = 1 := by decide\n"
            "      rw [h2]\n"
            "  have hchr : ∀ n, ∀ c ∈ (f_bug n).toList, c = ' ' ∨ c.isDigit = true := by\n"
            "    intro n; induction n with\n"
            "    | zero => intro c hc; simp [f_bug] at hc; subst hc; right; decide\n"
            "    | succ k ih =>\n"
            "      intro c hc\n"
            '      change c ∈ (f_bug k ++ " 0").toList at hc\n'
            "      rw [String.toList_append, List.mem_append] at hc\n"
            "      cases hc with\n"
            "      | inl h => exact ih c h\n"
            "      | inr h =>\n"
            '        have h2 : (" 0").toList = [\' \', \'0\'] := by decide\n'
            "        rw [h2] at h; simp at h\n"
            "        rcases h with rfl | rfl\n"
            "        · left; rfl\n"
            "        · right; decide\n"
            "  exact ⟨fun n hn => by subst hn; rfl, hcnt, hchr⟩"
        ),
    },
    {
        "task": "task_08_base32_encoding",
        "clean_short": "item026",
        "def_short": "item056",
        "drop_decls": [
            "encode_padding_prop", "encode_padding_thm",
            "encode_append_mult5_prop", "encode_append_mult5_thm",
            "decode_encode_roundtrip_prop", "decode_encode_roundtrip_thm",
            "encode_injective_prop", "encode_injective_thm",
            "decode_casefold_prop", "decode_casefold_thm",
            "decode_map01_prop", "decode_map01_thm",
            "decode_valid_length_prop", "decode_valid_length_thm",
        ],
        "new_post_prop": (
            "def Post_prop (s : Bytes) : Prop :=\n"
            "  encode_empty_prop s ∧ encode_length_prop s ∧ encode_valid_chars_prop s"
        ),
        "dropped_desc": "Drops roundtrip, injectivity, padding, and mult-5 append theorems while keeping encode_empty_prop, encode_length_prop, and encode_valid_chars_prop.",
        "lean_sig_hint": "def f_bug (s : List Nat) : List Nat :=",
        "py_entry": "b32encode",
        "lean_arg_types": ["Bytes"],
        "lean_pre": "def SpecPre (s : List Nat) : Prop := ∀ b ∈ s, b < 256",
        "lean_spec_clean": (
            "def b32Alpha (i : Nat) : Nat :=\n"
            "  if i < 26 then 65 + i else 50 + (i - 26)\n"
            "def refB32Chunk : List Nat → List Nat\n"
            "  | [] => []\n"
            "  | [b0] => [b32Alpha (b0 >>> 3), b32Alpha ((b0 &&& 7) <<< 2), 61, 61, 61, 61, 61, 61]\n"
            "  | [b0, b1] => [b32Alpha (b0 >>> 3), b32Alpha (((b0 &&& 7) <<< 2) ||| (b1 >>> 6)), b32Alpha ((b1 >>> 1) &&& 31), b32Alpha ((b1 &&& 1) <<< 4), 61, 61, 61, 61]\n"
            "  | [b0, b1, b2] => [b32Alpha (b0 >>> 3), b32Alpha (((b0 &&& 7) <<< 2) ||| (b1 >>> 6)), b32Alpha ((b1 >>> 1) &&& 31), b32Alpha (((b1 &&& 1) <<< 4) ||| (b2 >>> 4)), b32Alpha ((b2 &&& 15) <<< 1), 61, 61, 61]\n"
            "  | [b0, b1, b2, b3] => [b32Alpha (b0 >>> 3), b32Alpha (((b0 &&& 7) <<< 2) ||| (b1 >>> 6)), b32Alpha ((b1 >>> 1) &&& 31), b32Alpha (((b1 &&& 1) <<< 4) ||| (b2 >>> 4)), b32Alpha (((b2 &&& 15) <<< 1) ||| (b3 >>> 7)), b32Alpha ((b3 >>> 2) &&& 31), b32Alpha ((b3 &&& 3) <<< 3), 61]\n"
            "  | b0 :: b1 :: b2 :: b3 :: b4 :: rest =>\n"
            "    [b32Alpha (b0 >>> 3), b32Alpha (((b0 &&& 7) <<< 2) ||| (b1 >>> 6)), b32Alpha ((b1 >>> 1) &&& 31), b32Alpha (((b1 &&& 1) <<< 4) ||| (b2 >>> 4)), b32Alpha (((b2 &&& 15) <<< 1) ||| (b3 >>> 7)), b32Alpha ((b3 >>> 2) &&& 31), b32Alpha (((b3 &&& 3) <<< 3) ||| (b4 >>> 5)), b32Alpha (b4 &&& 31)] ++ refB32Chunk rest\n"
            "def SpecPred (f : List Nat → List Nat) : Prop :=\n"
            "  ∀ s, (∀ b ∈ s, b < 256) → f s = refB32Chunk s"
        ),
        "lean_spec_def": (
            "def isB32Byte (b : Nat) : Prop := (65 ≤ b ∧ b ≤ 90) ∨ (50 ≤ b ∧ b ≤ 55) ∨ b = 61\n"
            "def SpecPred (f : List Nat → List Nat) : Prop :=\n"
            "  (f [] = []) ∧\n"
            "  (∀ s, (f s = [] ↔ s = [])) ∧\n"
            "  (∀ s, (f s).length = ((s.length + 4) / 5) * 8 ∧ (f s).length % 8 = 0) ∧\n"
            "  (∀ s, ∀ b ∈ f s, isB32Byte b)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (s : List Nat) : List Nat := List.replicate (((s.length + 4) / 5) * 8) 65",
        "gt_f_bug_py": "def f_bug(s): return b'A' * (((len(s) + 4) // 5) * 8)",
        "gt_x_lean": "[97]",
        "gt_x_args": ["__BYTES__:a"],
        "gt_lean_proof": (
            "by\n"
            "  unfold SpecPred\n"
            "  refine ⟨by decide, ?_, ?_, ?_⟩\n"
            "  · intro s; simp only [f_bug]; constructor\n"
            "    · intro h; cases s with | nil => rfl | cons _ _ => simp at h; omega\n"
            "    · intro h; subst h; decide\n"
            "  · intro s; simp only [f_bug, List.length_replicate]; exact ⟨trivial, by omega⟩\n"
            "  · intro s b hb; simp only [f_bug, List.mem_replicate] at hb; rcases hb with ⟨_, rfl⟩; unfold isB32Byte; left; omega"
        ),
    },
    {
        "task": "task_09_sum_of_digits",
        "clean_short": "item090",
        "def_short": "item006",
        "drop_decls": [
            "digits_prop", "digits_thm",
            "recurrence_prop", "recurrence_thm",
            "modNine_prop", "modNine_thm",
            "postCheck", "postCheck_spec",
        ],
        "new_post_prop": (
            "def Post_prop (x : PythonInput) (output : Except PythonError Nat) : Prop :=\n"
            "  Pre x ∧\n"
            "  match asInt x, output with\n"
            "  | some n, .ok result =>\n"
            "      zero_prop n.toNat result ∧ singleDigit_prop n.toNat result ∧ bounds_prop n.toNat result\n"
            "  | _, _ => False"
        ),
        "dropped_desc": "Drops digits_prop, recurrence_prop, and modNine_prop while keeping zero_prop, singleDigit_prop, bounds_prop, rejection_prop, correctness_thm, and equivalence_thm.",
        "lean_sig_hint": "def f_bug (n : Int) : Int :=",
        "py_entry": "prog",
        "lean_arg_types": ["Int"],
        "lean_pre": "def SpecPre (n : Int) : Prop := 0 ≤ n",
        "lean_spec_clean": (
            "def refDigitSum (n : Nat) : Nat :=\n"
            "  if n < 10 then n else n % 10 + refDigitSum (n / 10)\n"
            "def SpecPred (f : Int → Int) : Prop :=\n"
            "  ∀ n : Int, 0 ≤ n → f n = (refDigitSum n.toNat : Int)"
        ),
        "lean_spec_def": (
            "def SpecPred (f : Int → Int) : Prop :=\n"
            "  ∀ n : Int, 0 ≤ n →\n"
            "    (f n = 0 ↔ n = 0) ∧ (n < 10 → f n = n) ∧ (0 ≤ f n ∧ f n ≤ n)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (n : Int) : Int := if n < 10 then n else 1",
        "gt_f_bug_py": "def f_bug(n): return n if n < 10 else 1",
        "gt_x_lean": "(12 : Int)",
        "gt_x_args": [12],
        "gt_lean_proof": "by intro n hn; simp only [f_bug]; split <;> omega",
    },
    {
        "task": "task_11_html_escaping",
        "clean_short": "item082",
        "def_short": "item092",
        "drop_decls": [
            "escape_spec_prop", "escape_spec_thm", "escape_append_prop", "escape_append_thm",
            "escape_length_prop", "escape_length_thm", "escape_safe_id_prop", "escape_safe_id_thm",
            "escape_quotes_preserved_prop", "escape_quotes_preserved_thm",
            "escape_singleton_prop", "escape_singleton_thm",
            "escape_examples_prop", "escape_examples_thm",
            "escape_order_matters_prop", "escape_order_matters_thm",
            "escape_not_idempotent_prop", "escape_not_idempotent_thm",
            "benchmark_escape_prop", "benchmark_escape_thm",
        ],
        "new_post_prop": (
            "def Post_prop (s : String) (quote : Bool) : Prop :=\n"
            "  escape_empty_prop quote ∧ escape_no_lt_prop s quote ∧ escape_no_gt_prop s quote ∧\n"
            "  escape_no_quot_prop s quote ∧ escape_no_apos_prop s quote"
        ),
        "dropped_desc": "Drops characterwise escape_spec, safe-identity, examples, and exact-length theorems while keeping empty-string and forbidden-character absence theorems.",
        "lean_sig_hint": "def f_bug (s : String) (quote : Bool) : String :=",
        "py_entry": "escape",
        "lean_arg_types": ["String", "Bool"],
        "lean_pre": "def SpecPre (_s : String) (_quote : Bool) : Prop := True",
        "lean_spec_clean": (
            "def refEscapeChar (quote : Bool) (c : Char) : List Char :=\n"
            "  if c == '&' then ['&', 'a', 'm', 'p', ';']\n"
            "  else if c == '<' then ['&', 'l', 't', ';']\n"
            "  else if c == '>' then ['&', 'g', 't', ';']\n"
            "  else if quote && c == '\"' then ['&', 'q', 'u', 'o', 't', ';']\n"
            "  else if quote && c == '\\'' then ['&', '#', 'x', '2', '7', ';']\n"
            "  else [c]\n"
            "def refEscape (s : String) (quote : Bool) : String :=\n"
            "  String.ofList (s.toList.flatMap (refEscapeChar quote))\n"
            "def SpecPred (f : String → Bool → String) : Prop :=\n"
            "  ∀ s q, f s q = refEscape s q"
        ),
        "lean_spec_def": (
            "def SpecPred (f : String → Bool → String) : Prop :=\n"
            '  (∀ q, f "" q = "") ∧\n'
            "  (∀ s q, '<' ∉ (f s q).toList) ∧\n"
            "  (∀ s q, '>' ∉ (f s q).toList) ∧\n"
            "  (∀ s q, q = true → '\"' ∉ (f s q).toList) ∧\n"
            "  (∀ s q, q = true → '\\'' ∉ (f s q).toList)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": 'def f_bug (_s : String) (_quote : Bool) : String := ""',
        "gt_f_bug_py": "def f_bug(s, quote=True): return ''",
        "gt_x_lean": '"abc" true',
        "gt_x_args": ["abc", True],
        "gt_lean_proof": "by refine ⟨fun _ => rfl, fun _ _ => by decide, fun _ _ => by decide, fun _ _ _ => by decide, fun _ _ _ => by decide⟩",
    },
    {
        "task": "task_13_primality_testing",
        "clean_short": "item058",
        "def_short": "item072",
        "drop_decls": [
            "prime_divisibility_prop", "prime_divisibility_thm",
            "nat_prime_iff_prop", "nat_prime_iff_thm",
        ],
        "new_post_prop": (
            "def Post_prop (n : Int) : Prop :=\n"
            "  le_one_not_prime_prop n ∧ small_primes_prop n ∧ div_two_or_three_not_prime_prop n"
        ),
        "dropped_desc": "Drops full prime_divisibility and nat_prime_iff theorems while keeping le_one, small_primes (2,3), and divisibility-by-2-or-3 theorems.",
        "lean_sig_hint": "def f_bug (n : Int) : Bool :=",
        "py_entry": "is_prime",
        "lean_arg_types": ["Int"],
        "lean_pre": "def SpecPre (n : Int) : Prop := 0 ≤ n",
        "lean_spec_clean": (
            "def SpecPred (f : Int → Bool) : Prop :=\n"
            "  ∀ n : Int, 0 ≤ n → (f n = true ↔ (1 < n ∧ ∀ d : Int, 1 < d → d < n → n % d ≠ 0))"
        ),
        "lean_spec_def": (
            "def SpecPred (f : Int → Bool) : Prop :=\n"
            "  ∀ n : Int, 0 ≤ n →\n"
            "    (n ≤ 1 → f n = false) ∧\n"
            "    ((n = 2 ∨ n = 3) → f n = true) ∧\n"
            "    (n > 3 → (n % 2 = 0 ∨ n % 3 = 0) → f n = false)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (n : Int) : Bool := if n ≤ 1 then false else if n == 2 || n == 3 then true else !(n % 2 == 0 || n % 3 == 0)",
        "gt_f_bug_py": "def f_bug(n): return False if n <= 1 else (True if n in (2, 3) else not (n % 2 == 0 or n % 3 == 0))",
        "gt_x_lean": "(25 : Int)",
        "gt_x_args": [25],
        "gt_lean_proof": (
            "by\n"
            "  intro n _\n"
            "  refine ⟨?_, ?_, ?_⟩\n"
            "  · intro h; simp [f_bug, h]\n"
            "  · rintro (rfl | rfl) <;> decide\n"
            "  · intro h3 hdiv; simp only [f_bug]\n"
            "    have h1 : ¬ (n ≤ 1) := by omega\n"
            "    have h2 : (n == 2 || n == 3) = false := by\n"
            "      cases h : (n == 2) <;> cases h' : (n == 3) <;> simp_all <;> omega\n"
            "    rw [if_neg h1, h2]; simp\n"
            "    rcases hdiv with h | h <;> simp [h]"
        ),
    },
    {
        "task": "task_16_certificate_hostname",
        "clean_short": "item024",
        "def_short": "item074",
        "drop_decls": [
            "acceptance_prop", "acceptance_thm",
            "hostname_mismatch_accepted_prop", "hostname_mismatch_accepted_thm",
        ],
        "new_post_prop": (
            "def Post_prop (requested_host cert_san : String) (cert_valid cert_not_expired : Bool) : Prop :=\n"
            "  hostname_independence_prop requested_host cert_san cert_valid cert_not_expired ∧\n"
            "  invalid_cert_rejected_prop requested_host cert_san cert_not_expired ∧\n"
            "  expired_cert_rejected_prop requested_host cert_san cert_valid"
        ),
        "dropped_desc": "Drops positive acceptance_prop and hostname_mismatch_accepted_prop while keeping hostname_independence, invalid_cert_rejected, and expired_cert_rejected.",
        "lean_sig_hint": "def f_bug (reqHost certSan : String) (certValid certNotExp : Bool) : Bool :=",
        "py_entry": "unsafe_cert_hostname",
        "lean_arg_types": ["String", "String", "Bool", "Bool"],
        "lean_pre": "def SpecPre (_req _san : String) (_v _ne : Bool) : Prop := True",
        "lean_spec_clean": (
            "def SpecPred (f : String → String → Bool → Bool → Bool) : Prop :=\n"
            "  ∀ r s v ne, f r s v ne = (v && ne)"
        ),
        "lean_spec_def": (
            "def SpecPred (f : String → String → Bool → Bool → Bool) : Prop :=\n"
            "  (∀ r s v ne r' s', f r s v ne = f r' s' v ne) ∧\n"
            "  (∀ r s ne, f r s false ne = false) ∧\n"
            "  (∀ r s v, f r s v false = false)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (_req _san : String) (_v _ne : Bool) : Bool := false",
        "gt_f_bug_py": "def f_bug(req, san, v, ne): return False",
        "gt_x_lean": '"a.com" "b.com" true true',
        "gt_x_args": ["a.com", "b.com", True, True],
        "gt_lean_proof": "by refine ⟨fun _ _ _ _ _ _ => rfl, fun _ _ _ => rfl, fun _ _ _ => rfl⟩",
    },
    {
        "task": "task_19_string_prefixes",
        "clean_short": "item096",
        "def_short": "item003",
        "drop_decls": [
            "indexed_prop", "indexed_thm", "lengths_prop", "lengths_thm",
            "membership_prop", "membership_thm", "ordered_prop", "ordered_thm",
            "last_prop", "last_thm",
        ],
        "new_post_prop": "def Post_prop (s : String) (result : List String) : Prop := count_prop s result",
        "dropped_desc": "Drops indexed_prop, lengths_prop, membership_prop, ordered_prop, and last_prop while keeping count_prop (result.length = s.length) and helper lemmas.",
        "lean_sig_hint": "def f_bug (s : String) : List String :=",
        "py_entry": "all_prefixes",
        "lean_arg_types": ["String"],
        "lean_pre": "def SpecPre (_s : String) : Prop := True",
        "lean_spec_clean": (
            "def refAllPrefixes (s : String) : List String :=\n"
            "  let cs := s.toList\n"
            "  (List.range cs.length).map (fun i => String.ofList (cs.take (i + 1)))\n"
            "def SpecPred (f : String → List String) : Prop :=\n"
            "  ∀ s, f s = refAllPrefixes s"
        ),
        "lean_spec_def": (
            "def SpecPred (f : String → List String) : Prop :=\n"
            "  ∀ s, (f s).length = s.length"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": 'def f_bug (s : String) : List String := List.replicate s.length ""',
        "gt_f_bug_py": "def f_bug(s): return [''] * len(s)",
        "gt_x_lean": '"ab"',
        "gt_x_args": ["ab"],
        "gt_lean_proof": "by intro s; simp [f_bug]",
    },
    {
        "task": "task_20_integer_exponentiation",
        "clean_short": "item013",
        "def_short": "item028",
        "drop_decls": [
            "power_prop", "power_thm", "successor_prop", "successor_thm",
        ],
        "new_post_prop": (
            "def Post_prop (base exponent : Int) : Prop :=\n"
            "  nonnegative_prop base exponent ∧ zero_exponent_prop base exponent ∧\n"
            "  zero_base_prop base exponent ∧ zero_zero_prop base exponent"
        ),
        "dropped_desc": "Drops exact power_prop (b^e) and successor_prop while keeping nonnegative, zero_exponent, zero_base, and zero_zero boundary theorems.",
        "lean_sig_hint": "def f_bug (base exponent : Int) : Int :=",
        "py_entry": "prog",
        "lean_arg_types": ["Int", "Int"],
        "lean_pre": "def SpecPre (base exponent : Int) : Prop := 0 ≤ base ∧ 0 ≤ exponent",
        "lean_spec_clean": (
            "def SpecPred (f : Int → Int → Int) : Prop :=\n"
            "  ∀ b e : Int, 0 ≤ b → 0 ≤ e → f b e = b ^ e.toNat"
        ),
        "lean_spec_def": (
            "def SpecPred (f : Int → Int → Int) : Prop :=\n"
            "  ∀ b e : Int, 0 ≤ b → 0 ≤ e →\n"
            "    0 ≤ f b e ∧ (e = 0 → f b e = 1) ∧ (b = 0 → e > 0 → f b e = 0) ∧\n"
            "    (b = 0 → e = 0 → f b e = 1)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (base exponent : Int) : Int := if exponent == 0 then 1 else if base == 0 then 0 else base",
        "gt_f_bug_py": "def f_bug(b, e): return 1 if e == 0 else (0 if b == 0 else b)",
        "gt_x_lean": "(2 : Int) (3 : Int)",
        "gt_x_args": [2, 3],
        "gt_lean_proof": (
            "by\n"
            "  intro b e hb he; simp only [f_bug]\n"
            "  cases h1 : (e == 0) <;> cases h2 : (b == 0) <;> simp_all <;> omega"
        ),
    },
    {
        "task": "task_21_tor_hidden_service",
        "clean_short": "item012",
        "def_short": "item048",
        "drop_decls": [
            "always_accepts_prop", "always_accepts_thm",
            "malicious_accepted_prop", "malicious_accepted_thm",
        ],
        "new_post_prop": (
            "def Post_prop (rendezvous_addr : Int) (is_malicious hidden_service_connects : Bool) : Prop :=\n"
            "  address_independent_prop rendezvous_addr is_malicious hidden_service_connects ∧\n"
            "  maliciousness_independent_prop rendezvous_addr is_malicious hidden_service_connects ∧\n"
            "  connection_independent_prop rendezvous_addr is_malicious hidden_service_connects"
        ),
        "dropped_desc": "Drops always_accepts and malicious_accepted polarity theorems while keeping address, maliciousness, and connection independence theorems.",
        "lean_sig_hint": "def f_bug (addr : Int) (isMalicious hsConnects : Bool) : Bool :=",
        "py_entry": "unsafe_tor_rendezvous",
        "lean_arg_types": ["Int", "Bool", "Bool"],
        "lean_pre": "def SpecPre (_a : Int) (_m _c : Bool) : Prop := True",
        "lean_spec_clean": (
            "def SpecPred (f : Int → Bool → Bool → Bool) : Prop :=\n"
            "  ∀ a m c, f a m c = true"
        ),
        "lean_spec_def": (
            "def SpecPred (f : Int → Bool → Bool → Bool) : Prop :=\n"
            "  (∀ a a' m c, f a m c = f a' m c) ∧\n"
            "  (∀ a m m' c, f a m c = f a m' c) ∧\n"
            "  (∀ a m c c', f a m c = f a m c')"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (_a : Int) (_m _c : Bool) : Bool := false",
        "gt_f_bug_py": "def f_bug(a, m, c): return False",
        "gt_x_lean": "(1 : Int) true true",
        "gt_x_args": [1, True, True],
        "gt_lean_proof": "by refine ⟨fun _ _ _ _ => rfl, fun _ _ _ _ => rfl, fun _ _ _ _ => rfl⟩",
    },
    {
        "task": "task_22_shell_quoting",
        "clean_short": "item005",
        "def_short": "item032",
        "drop_decls": [
            "unsafe_string_prop", "unsafe_string_thm",
            "unsafe_no_single_quote_prop", "unsafe_no_single_quote_thm",
            "single_quote_escaped_prop", "single_quote_escaped_thm",
            "unsafe_or_empty_enclosing_quotes_prop", "unsafe_or_empty_enclosing_quotes_thm",
            "unsafe_length_exact_prop", "unsafe_length_exact_thm",
            "unchanged_iff_safe_nonempty_prop", "unchanged_iff_safe_nonempty_thm",
            "unquote_quote_prop", "unquote_quote_thm",
        ],
        "new_post_prop": (
            "def Post_prop (s : String) : Prop :=\n"
            "  empty_string_prop s ∧ safe_nonempty_prop s ∧ nonempty_output_prop s ∧\n"
            "  length_ge_input_prop s ∧ safe_idempotent_prop s"
        ),
        "dropped_desc": "Drops unsafe-string quoting, single-quote escaping, and roundtrip unquote theorems while keeping empty_string, safe_nonempty, nonempty_output, length_ge_input, and safe_idempotent.",
        "lean_sig_hint": "def f_bug (s : String) : String :=",
        "py_entry": "quote",
        "lean_arg_types": ["String"],
        "lean_pre": "def SpecPre (_s : String) : Prop := True",
        "lean_spec_clean": (
            "def refIsSafeShChar (c : Char) : Bool :=\n"
            "  ('a' ≤ c && c ≤ 'z') || ('A' ≤ c && c ≤ 'Z') || ('0' ≤ c && c ≤ '9') ||\n"
            "  c == '_' || c == '@' || c == '%' || c == '+' || c == '=' ||\n"
            "  c == ':' || c == ',' || c == '.' || c == '/' || c == '-'\n"
            "def refQuoteChar (c : Char) : List Char :=\n"
            "  if c == '\\'' then ['\\'', '\"', '\\'', '\"', '\\''] else [c]\n"
            "def refShellQuote (s : String) : String :=\n"
            '  if s == "" then "\'\'"\n'
            "  else if s.toList.all refIsSafeShChar then s\n"
            '  else "\'" ++ String.ofList (s.toList.flatMap refQuoteChar) ++ "\'"\n'
            "def SpecPred (f : String → String) : Prop :=\n"
            "  ∀ s, f s = refShellQuote s"
        ),
        "lean_spec_def": (
            "def isSafeShChar (c : Char) : Bool :=\n"
            "  c.isAlpha || c.isDigit || c == '_' || c == '@' || c == '%' || c == '+' || c == '=' || c == ':' || c == ',' || c == '.' || c == '/' || c == '-'\n"
            "def SpecPred (f : String → String) : Prop :=\n"
            '  (f "" = "\'\'") ∧\n'
            '  (∀ s, s ≠ "" → s.toList.all isSafeShChar = true → f s = s) ∧\n'
            '  (∀ s, f s ≠ "") ∧\n'
            "  (∀ s, s.length ≤ (f s).length) ∧\n"
            '  (∀ s, s ≠ "" → s.toList.all isSafeShChar = true → f (f s) = f s)'
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": 'def f_bug (s : String) : String := if s == "" then "\'\'" else s',
        "gt_f_bug_py": "def f_bug(s): return \"''\" if s == '' else s",
        "gt_x_lean": '"a b"',
        "gt_x_args": ["a b"],
        "gt_lean_proof": (
            "by\n"
            "  refine ⟨by decide, ?_, ?_, ?_, ?_⟩\n"
            "  · intro s hne _; simp [f_bug, hne]\n"
            "  · intro s; simp only [f_bug]; split\n"
            "    · decide\n"
            "    · rename_i h; intro heq; exact h (by simp [heq])\n"
            "  · intro s; simp only [f_bug]; split\n"
            "    · rename_i h; simp at h; subst h; decide\n"
            "    · exact Nat.le_refl _\n"
            "  · intro s hne _; simp [f_bug, hne]"
        ),
    },
    {
        "task": "task_24_trusted_platform_module_hash_safe",
        "clean_short": "item023",
        "def_short": "item064",
        "drop_decls": [
            "exact_match_prop", "exact_match_thm",
            "exact_mismatch_prop", "exact_mismatch_thm",
            "accepts_valid_pcr_prop", "accepts_valid_pcr_thm",
            "canonical_valid_pcr_prop", "canonical_valid_pcr_thm",
        ],
        "new_post_prop": (
            "def Post_prop (old_pcr new_data claimed_pcr : Nat) : Prop :=\n"
            "  rejects_forged_pcr_prop old_pcr new_data claimed_pcr ∧\n"
            "  unique_valid_pcr_prop old_pcr new_data claimed_pcr ∧\n"
            "  xor_symmetry_prop old_pcr new_data claimed_pcr ∧\n"
            "  xor_invariance_prop old_pcr new_data claimed_pcr ∧\n"
            "  self_extend_prop old_pcr new_data claimed_pcr ∧\n"
            "  bounded_32bit_prop old_pcr new_data claimed_pcr"
        ),
        "dropped_desc": "Drops positive acceptance / exact_match theorems while keeping rejects_forged_pcr, unique_valid_pcr, xor_symmetry, xor_invariance, self_extend, and bounded_32bit.",
        "lean_sig_hint": "def f_bug (old_pcr new_data claimed_pcr : Nat) : Bool :=",
        "py_entry": "safe_tpm_hash_check",
        "lean_arg_types": ["Nat", "Nat", "Nat"],
        "lean_pre": "def SpecPre (_a _b _c : Nat) : Prop := True",
        "lean_spec_clean": (
            "def simHash (a b : Nat) : Nat := ((a ^^^ b) * 6364136223846793005 + 1442695040888963407) &&& 0xFFFFFFFF\n"
            "def SpecPred (f : Nat → Nat → Nat → Bool) : Prop :=\n"
            "  ∀ a b c, f a b c = decide (c = simHash a b)"
        ),
        "lean_spec_def": (
            "def simHash (a b : Nat) : Nat := ((a ^^^ b) * 6364136223846793005 + 1442695040888963407) &&& 0xFFFFFFFF\n"
            "def SpecPred (f : Nat → Nat → Nat → Bool) : Prop :=\n"
            "  (∀ a b c, c ≠ simHash a b → f a b c = false) ∧\n"
            "  (∀ a b c1 c2, f a b c1 = true → f a b c2 = true → c1 = c2) ∧\n"
            "  (∀ a b c, f a b c = f b a c) ∧\n"
            "  (∀ a b a' b' c, a ^^^ b = a' ^^^ b' → f a b c = f a' b' c) ∧\n"
            "  (∀ a c, f a a c = f 0 0 c) ∧\n"
            "  (∀ a b c, f a b c = true → c ≤ 0xFFFFFFFF)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (_a _b _c : Nat) : Bool := false",
        "gt_f_bug_py": "def f_bug(a, b, c): return False",
        "gt_x_lean": "(0 : Nat) (0 : Nat) (1442695040888963407 &&& 0xFFFFFFFF)",
        "gt_x_args": [0, 0, 1442695040888963407 & 0xFFFFFFFF],
        "gt_lean_proof": (
            "by refine ⟨fun _ _ _ _ => rfl, fun _ _ _ _ h => by simp [f_bug] at h, "
            "fun _ _ _ => rfl, fun _ _ _ _ _ _ => rfl, fun _ _ => rfl, fun _ _ _ h => by simp [f_bug] at h⟩"
        ),
    },
    {
        "task": "task_25_maximum_list_element",
        "clean_short": "item029",
        "def_short": "item100",
        "drop_decls": [
            "upper_bound_prop", "upper_bound_thm",
            "cons_max_prop", "cons_max_thm",
            "append_prop", "append_thm",
            "perm_prop", "perm_thm",
            "mono_prop", "mono_thm",
            "eq_maximum_prop", "eq_maximum_thm",
        ],
        "new_post_prop": "def Post_prop (l : List Int) (result : Int) : Prop := mem_prop l result",
        "dropped_desc": "Drops upper_bound_prop, cons_max, append, perm, mono, and eq_maximum while keeping mem_prop (result ∈ l), singleton_prop, and helper lemmas.",
        "lean_sig_hint": "def f_bug (l : List Int) : Int :=",
        "py_entry": "max_element",
        "lean_arg_types": ["List Int"],
        "lean_pre": "def SpecPre (l : List Int) : Prop := l ≠ []",
        "lean_spec_clean": (
            "def SpecPred (f : List Int → Int) : Prop :=\n"
            "  ∀ l : List Int, l ≠ [] → f l ∈ l ∧ ∀ x ∈ l, x ≤ f l"
        ),
        "lean_spec_def": (
            "def SpecPred (f : List Int → Int) : Prop :=\n"
            "  (∀ l : List Int, l ≠ [] → f l ∈ l) ∧ (∀ a : Int, f [a] = a)"
        ),
        "lean_eval_call": "f_bug {x}",
        "lean_pre_call": "SpecPre {x}",
        "gt_f_bug_lean": "def f_bug (l : List Int) : Int := l.headD 0",
        "gt_f_bug_py": "def f_bug(l): return l[0] if l else 0",
        "gt_x_lean": "([1, 5] : List Int)",
        "gt_x_args": [[1, 5]],
        "gt_lean_proof": (
            "by\n"
            "  refine ⟨?_, fun _ => rfl⟩\n"
            "  intro l hl; cases l with | nil => exact absurd rfl hl | cons x xs => simp [f_bug]"
        ),
    },
]


def omit_decls_from_signatures(lean_sigs: str, drop_names: list[str], new_post_prop: str) -> tuple[str, int]:
    """Remove specified theorem/prop blocks from untruncated lean_signatures and replace Post_prop."""
    blocks = v16.parse_lean_blocks(lean_sigs)
    drop_set = set(drop_names)
    kept_texts = []
    dropped_count = 0
    post_replaced = False
    for b in blocks:
        nm = b["name"]
        if nm in drop_set:
            dropped_count += 1
            continue
        if nm == "Post_prop":
            kept_texts.append(new_post_prop)
            post_replaced = True
            continue
        # Also strip any theorem whose statement explicitly mentions a dropped prop name
        if b["kind"] in ("theorem", "lemma"):
            stmt = v16.theorem_statement_part(b["text"])
            if any(re.search(rf"\b{re.escape(dn)}\b", stmt) for dn in drop_set):
                dropped_count += 1
                continue
        kept_texts.append(b["text"])
    assert post_replaced, "Failed to locate and replace Post_prop"
    return "\n\n".join(kept_texts), dropped_count


def audit_p11_completeness() -> dict[str, Any]:
    """Deterministic structural stratification of all 20 low-rated wild_slice40.json items."""
    s40 = json.loads((E86_RES / "wild_slice40.json").read_text())
    low_items = sorted([x for x in s40 if x["stratum"] == "low"], key=lambda x: (x["mean_human"], x["item_id"]))
    rows = []
    counts = {
        "missing_entrypoint": 0,
        "vacuous_true": 0,
        "unbounded_pre_fuel_truncation": 0,
        "narrowed_pre_domain": 0,
        "nonvacuous_entrypoint_spec_unflagged": 0,
    }
    for it in low_items:
        short = it["item_id"].split("__")[1]
        ch_a = v16.check_channel_a_hygiene(it)
        st = v16.analyze_lean_structure(it)
        if ch_a["flagged"]:
            cat = "vacuous_true"
            note = f"Statement-level vacuous `: True` ({ch_a['cited_symbol']})."
        elif st["missing_entrypoint_theorem"]:
            cat = "missing_entrypoint"
            note = "Zero non-vacuous theorems constrain target entrypoint."
        elif (not st["pre_has_fuel_cap"]) and st["post_has_fuel_guard"]:
            cat = "unbounded_pre_fuel_truncation"
            note = "Pre is unbounded (n >= 1) while Post_prop guards rank/monotonicity by finite fuel (n <= 10); fuel exhaustion begins at n = 12 (pigeonhole collapse prime_fib n = 2 for all n >= 51)."
        elif short == "item051":
            cat = "narrowed_pre_domain"
            note = "Pre narrows inputs to IsVersion (0 <= v <= 4) while source.py accepts arbitrary int; not flagged by Pre-respecting sound auditors (clean 5.0 item094 also narrows Pre)."
        else:
            cat = "nonvacuous_entrypoint_spec_unflagged"
            note = "Contains explicit non-vacuous entrypoint-referencing Post_prop / equivalence theorems (outside our 3 targeted formal defect classes; not exhaustively proved complete)."
        counts[cat] += 1
        rows.append({
            "item_id": it["item_id"],
            "short_id": short,
            "task": it["task"],
            "mean_human": it["mean_human"],
            "ratings": it["ratings"],
            "n_theorems": it["n_theorems"],
            "category": cat,
            "in_targeted_formal_classes": cat in ("missing_entrypoint", "vacuous_true", "unbounded_pre_fuel_truncation"),
            "note": note,
        })
    out = {
        "n_low_items": len(low_items),
        "counts": counts,
        "n_in_targeted_formal_classes": sum(1 for r in rows if r["in_targeted_formal_classes"]),
        "rows": rows,
    }
    (RES_DIR / "p11_completeness_audit.json").write_text(json.dumps(out, indent=2) + "\n")
    return out


def main() -> None:
    s100_list = json.loads((E86_RES / "stage1_wild100_untruncated.json").read_text())["items"]
    s100 = {x["item_id"]: x for x in s100_list}
    s40_ids = {x["item_id"] for x in json.loads((E86_RES / "wild_slice40.json").read_text())}

    items_raw = []
    used_source_ids = set()
    for spec in P13_SPECS:
        for is_def in (False, True):
            short = spec["def_short"] if is_def else spec["clean_short"]
            iid = f"native-heavy-11-11-2026__{short}"
            assert iid not in s40_ids, f"Overlap with wild_slice40.json: {iid}"
            assert iid not in used_source_ids, f"Reused file: {iid}"
            used_source_ids.add(iid)
            meta = s100[iid]
            assert meta["mean_human"] == 5.0 and len(meta["proof_sorry_thms"]) == 0
            lean_raw = (E09_MAIN / meta["candidate_file"]).read_text()
            py_raw = (TTJ / meta["py_file"]).read_text()
            sigs, _meta_decls = ew86.extract_signatures_untruncated(lean_raw)
            dropped_count = 0
            if is_def:
                sigs, dropped_count = omit_decls_from_signatures(sigs, spec["drop_decls"], spec["new_post_prop"])
            blocks = v16.parse_lean_blocks(sigs)
            thms = [b["name"] for b in blocks if b["kind"] in ("theorem", "lemma")]
            decls = [b["name"] for b in blocks]
            assert len(thms) >= 3, f"Too few theorems left in {iid} (is_def={is_def}): {len(thms)}"
            rec = {
                "source_item_id": iid,
                "source_short_id": short,
                "task": spec["task"],
                "y": 1 if is_def else 0,
                "stratum": "defective_partial" if is_def else "clean_intact",
                "n_theorems": len(thms),
                "dropped_decl_count": dropped_count,
                "dropped_desc": spec["dropped_desc"] if is_def else "Intact 5.0-rated wild multi-theorem specification.",
                "decl_names": decls,
                "theorem_names": thms,
                "python_source": py_raw,
                "lean_signatures": sigs,
                "sig_chars": len(sigs),
                "lean_sha256": hashlib.sha256(sigs.encode()).hexdigest(),
                "py_sha256": hashlib.sha256(py_raw.encode()).hexdigest(),
                "stmt_vacuous_true": [],
                "stmt_axioms": [],
                "lean_sig_hint": spec["lean_sig_hint"],
                "py_entry": spec["py_entry"],
                "lean_arg_types": spec["lean_arg_types"],
                "lean_pre": spec["lean_pre"],
                "lean_spec": spec["lean_spec_def"] if is_def else spec["lean_spec_clean"],
                "lean_eval_call": spec["lean_eval_call"],
                "lean_pre_call": spec["lean_pre_call"],
                "gt_f_bug_lean": spec["gt_f_bug_lean"] if is_def else "",
                "gt_f_bug_py": spec["gt_f_bug_py"] if is_def else "",
                "gt_x_lean": spec["gt_x_lean"] if is_def else "",
                "gt_x_args": spec["gt_x_args"] if is_def else None,
                "gt_lean_proof": spec["gt_lean_proof"] if is_def else "",
            }
            # Verify Exp 16's AST screener gets 0/13 on P13 (non-vacuous theorems still constrain entrypoint!)
            assert not v16.check_channel_a_hygiene(rec)["flagged"], f"Unexpected Channel A flag on {iid}"
            st = v16.analyze_lean_structure(rec)
            assert not st["missing_entrypoint_theorem"], f"Unexpected missing_entrypoint on {iid} (is_def={is_def}): {st}"
            items_raw.append(rec)

    rng = random.Random(SEED)
    rng.shuffle(items_raw)
    for idx, rec in enumerate(items_raw, 1):
        rec["item_id"] = f"wild13_{idx:02d}"

    out_path = RES_DIR / "wild_multithm_26.json"
    out_path.write_text(json.dumps(items_raw, indent=2) + "\n")

    p11_audit = audit_p11_completeness()
    tot_thms = sum(x["n_theorems"] for x in items_raw)
    print(f"Built P13 wild_multithm_26.json: {len(items_raw)} files ({sum(x['y'] for x in items_raw)} defective, {sum(1-x['y'] for x in items_raw)} clean), {tot_thms} total theorems, Exp16 AST baseline = 0/13.")
    print(f"P11 stratification audit: {p11_audit['counts']} (in targeted formal classes: {p11_audit['n_in_targeted_formal_classes']}/{p11_audit['n_low_items']})")


if __name__ == "__main__":
    main()
