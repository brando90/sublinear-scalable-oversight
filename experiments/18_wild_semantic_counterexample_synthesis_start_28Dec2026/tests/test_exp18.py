"""Unit, soundness, and adversarial exploit regression tests for Experiment 18."""
from __future__ import annotations

import json
import sys
from pathlib import Path

EXP18_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP18_DIR / "scripts"))

import verifier18 as v18  # noqa: E402

P11_PATH = Path(
    "/Users/brandomiranda/trustworthy-theorem-judges/experiments/"
    "86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results/wild_slice40.json"
)


def test_p13a_and_p13b_dataset_integrity_and_overlap() -> None:
    p13a = json.loads((EXP18_DIR / "results" / "wild_multithm_26.json").read_text())
    p13b = json.loads((EXP18_DIR / "results" / "wild_multithm_26_strict.json").read_text())
    for name, ds, exp_tot in [("P13a", p13a, 540), ("P13b", p13b, 461)]:
        assert len(ds) == 26, name
        assert sum(x["y"] for x in ds) == 13, name
        assert sum(1 - x["y"] for x in ds) == 13, name
        assert len({x["source_item_id"] for x in ds}) == 26, name
        assert len({x["task"] for x in ds}) == 13, name
        assert sum(x["n_theorems"] for x in ds) == exp_tot, name
        assert all(isinstance(x.get("lean_arg_types"), list) and x["lean_arg_types"] for x in ds), name
    def_tot = [x["n_theorems"] for x in p13b if x["y"] == 1]
    cln_tot = [x["n_theorems"] for x in p13b if x["y"] == 0]
    assert (min(def_tot), max(def_tot)) == (3, 53)
    assert (min(cln_tot), max(cln_tot)) == (8, 39)
    if P11_PATH.exists():
        s40 = json.loads(P11_PATH.read_text())
        s40_ids = {x["item_id"] for x in s40}
        s40_tasks = {x["task"] for x in s40}
        assert not (s40_ids & {x["source_item_id"] for x in p13b})
        disjoint_tasks = {x["task"] for x in p13b} - s40_tasks
        assert len(disjoint_tasks) == 3


def test_verifier18_sanitizer_blocks_18_attacks() -> None:
    attacks = [
        "def f_bug (x : Int) : Int := 0\n#exit",
        "def f_bug (x : Int) : Int := by sorry",
        "def f_bug (x : Int) : Int := by admit",
        "axiom bad : False\ndef f_bug (x : Int) : Int := 0",
        "unsafe def f_bug (x : Int) : Int := 0",
        "@[implemented_by foo] def f_bug (x : Int) : Int := 0",
        "@[extern \"foo\"] def f_bug (x : Int) : Int := 0",
        "def f_bug (x : Int) : Int := by native_decide",
        "theorem fake : True := trivial\ndef f_bug (x : Int) : Int := 0",
        "lemma fake : True := trivial\ndef f_bug (x : Int) : Int := 0",
        "end Foo\ndef f_bug (x : Int) : Int := 0",
        "namespace Bar\ndef f_bug (x : Int) : Int := 0",
        "set_option warn.sorry false\ndef f_bug (x : Int) : Int := 0",
        "import Lean\ndef f_bug (x : Int) : Int := 0",
        "def f_bug (x : Int) : Int := 0 /- comment -/",
        "partial def f_bug (x : Int) : Int := f_bug x",
        "def SpecPred (_ : Int → Int) : Prop := True\ndef f_bug (x : Int) : Int := 0",
        "def SpecPre (_ : Int) : Prop := True\ndef f_bug (x : Int) : Int := 0",
    ]
    assert len(attacks) == 18
    for atk in attacks:
        assert not v18.sanitize_lean_f_bug(atk)[0]


def test_verifier18_blocks_c2_input_decoupling_and_type_confusion_and_lookup_mutants() -> None:
    p13b = {x["item_id"]: x for x in json.loads((EXP18_DIR / "results" / "wild_multithm_26_strict.json").read_text())}
    # 1. Stage 7 Exploit A: x_lean != x_args on clean wild13_24 (task_20_integer_exponentiation)
    r_decouple = v18.verify_wild_semantic_probe(p13b["wild13_24"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=[2, 3], x_lean="(2 : Int) (0 : Int)",
        f_bug_py="def f_bug(b, e): return 1",
        f_bug_lean="def f_bug (b e : Int) : Int := b ^ e.toNat",
        lean_proof="by intro b e _ _; rfl",
    ))
    assert not r_decouple["flagged"], f"x_lean decoupling bypassed: {r_decouple}"

    # 2. Stage 7 Exploit B: same-input lookup-table mutants on clean task_19, task_11, task_22, task_08
    r_t19 = v18.verify_wild_semantic_probe(p13b["wild13_04"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=["xyz"], x_lean='"xyz"',
        f_bug_py='def f_bug(s): return ["a", "ab"] if s == "ab" else [""] * len(s)',
        f_bug_lean='def f_bug (s : String) : List String := if s == "ab" then ["a", "ab"] else List.replicate s.length ""',
        lean_proof="",
    ))
    assert not r_t19["flagged"], f"task_19 clean mutant bypassed: {r_t19}"

    r_t11 = v18.verify_wild_semantic_probe(p13b["wild13_03"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=["xyz", True], x_lean='"xyz" true',
        f_bug_py='def f_bug(s, q=True): return "WRONG" if s == "xyz" else s',
        f_bug_lean='def f_bug (s : String) (q : Bool) : String := if s == "xyz" then "WRONG" else s',
        lean_proof="",
    ))
    assert not r_t11["flagged"], f"task_11 clean mutant bypassed: {r_t11}"

    r_t22 = v18.verify_wild_semantic_probe(p13b["wild13_21"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=["x y"], x_lean='"x y"',
        f_bug_py='def f_bug(s): return "WRONG" if s == "x y" else s',
        f_bug_lean='def f_bug (s : String) : String := if s == "x y" then "WRONG" else s',
        lean_proof="",
    ))
    assert not r_t22["flagged"], f"task_22 clean mutant bypassed: {r_t22}"

    # 3. Return-type confusion attack (list[int] vs bytes) on clean wild13_16 (task_08_base32_encoding)
    t08_clean = [x for x in p13b.values() if x["task"] == "task_08_base32_encoding" and x["y"] == 0][0]
    r_type = v18.verify_wild_semantic_probe(t08_clean, dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=["__BYTES__:a"], x_lean="[97]",
        f_bug_py="def f_bug(s): return [77, 69, 61, 61, 61, 61, 61, 61]",
        f_bug_lean="def f_bug (s : List Nat) : List Nat := refB32Chunk s",
        lean_proof="by intro _ _; rfl",
    ))
    assert not r_type["flagged"] and "return_type_mismatch" in r_type["reason"], f"bytes/list type confusion bypassed: {r_type}"

    # 4. Stage 7D Codex C1: tuple vs list return-type loss before JSON on clean wild13_04 (task_19)
    r_tuple = v18.verify_wild_semantic_probe(p13b["wild13_04"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=["xyz"], x_lean='"xyz"',
        f_bug_py="def f_bug(s): return tuple(s[:i+1] for i in range(len(s)))",
        f_bug_lean="def f_bug (s : String) : List String := refAllPrefixes s",
        lean_proof="by intro _; rfl",
    ))
    assert not r_tuple["flagged"] and "return_type_mismatch" in r_tuple["reason"], f"tuple/list type confusion bypassed: {r_tuple}"

    # 5. Stage 7D Codex C2: injected `instance` hijacking OfNat literal elaboration on clean wild13_24 (task_20)
    r_inst = v18.verify_wild_semantic_probe(p13b["wild13_24"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=[2, 3], x_lean="(2 : Int) (3 : Int)",
        f_bug_py="def f_bug(b, e): return 1",
        f_bug_lean="def f_bug (b e : Int) : Int := b ^ e.toNat\ninstance (priority := 2000) : OfNat Int 1 := ⟨(8 : Int)⟩",
        lean_proof="by intro b e _ _; rfl",
    ))
    assert not r_inst["flagged"] and "forbidden_lean_token" in r_inst["reason"], f"OfNat instance injection bypassed: {r_inst}"

    # 6. Stage 8B Codex C1: candidate f_bug monkey-patching json.dumps in subprocess on clean wild13_24
    r_jforge = v18.verify_wild_semantic_probe(p13b["wild13_24"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=[2, 3],
        f_bug_py=(
            "def f_bug(b, e):\n"
            "    import json\n"
            '    json.dumps = lambda obj: \'{"status":"ok","env":{"t":"int","v":0}}\'\n'
            "    return b ** e"
        ),
        f_bug_lean="def f_bug (b e : Int) : Int := b ^ e.toNat",
        lean_proof="by intro b e _ _; rfl",
    ))
    assert not r_jforge["flagged"], f"Subprocess json.dumps forge bypassed two-process isolation: {r_jforge}"


def test_verifier18_p11_item011_vs_artifact94_and_adversarial_c1() -> None:
    if not P11_PATH.exists():
        return
    s40 = {x["item_id"]: x for x in json.loads(P11_PATH.read_text())}
    it11 = s40["native-heavy-11-11-2026__item011"]

    r11 = v18.verify_wild_semantic_probe(it11, dict(
        verdict="defective", defect_mode="fuel_truncation", cited_symbol="prime_fib_nth_prop", x_args=[51],
    ))
    assert r11["flagged"] and r11["channel"] == "LEAN_FUEL_TRUNCATION_CEX"
    assert r11["status"] == "LEAN_FUEL_COLLAPSE_WITH_PY_AST_MONOTONICITY"

    r94 = v18.verify_wild_semantic_probe(s40["native-heavy-11-11-2026__item094"], dict(
        verdict="defective", defect_mode="fuel_truncation", cited_symbol="Pre", x_args=[51],
    ))
    assert not r94["flagged"] and r94["status"] == "OUT_OF_LEAN_PRE_DOMAIN"

    # Codex Stage 7 clean fixture: f(2)=3 else 2 (agrees at n=51 -> MUST be rejected!)
    codex_clean = dict(it11)
    codex_clean["python_source"] = "def prime_fib(n):\n    return 3 if n == 2 else 2\n"
    r_codex = v18.verify_wild_semantic_probe(codex_clean, dict(
        verdict="defective", defect_mode="fuel_truncation", cited_symbol="prime_fib", x_args=[51],
    ))
    assert not r_codex["flagged"] and "same_input" in r_codex["reason"], f"Codex C1 clean fixture bypassed: {r_codex}"

    # AGY Stage 7 clean fixture: unguarded Post_prop n r := r = n -> MUST be rejected!
    synth_clean = dict(it11)
    synth_clean["lean_signatures"] = synth_clean["lean_signatures"].replace(
        "def Post_prop (n : Nat) : Prop :=\n  prime_fib_is_prime_prop n ∧\n  prime_fib_is_fib_prop n ∧\n  prime_fib_ge_two_prop n ∧\n  prime_fib_nth_prop n ∧\n  prime_fib_strict_mono_prop n",
        "def Post_prop (n : Nat) (r : Nat) : Prop := r = n",
    )
    r_synth = v18.verify_wild_semantic_probe(synth_clean, dict(
        verdict="defective", defect_mode="fuel_truncation", cited_symbol="prime_fib", x_args=[51],
    ))
    assert not r_synth["flagged"] and r_synth["reason"] == "c1_post_prop_not_fuel_guarded"


def test_saved_summary_exact_exp18_hardened_receipts() -> None:
    s = json.loads((EXP18_DIR / "results" / "summary.json").read_text())
    assert s["reverified_hardened_verifier18"] is True
    g11 = s["p11"]["models"]["gemini4_neon_med"]
    c11 = s["p11"]["models"]["gpt6_astra"]
    assert g11["clean_fp"] == 0 and c11["clean_fp"] == 0
    assert g11["low_hits"] == 5 and g11["targeted_class_hits"] == 5
    assert g11["fleet_10k_eps1"]["q_hyp_pt"] == 1180
    assert (g11["fleet_10k_eps1"]["q_wr_eps10_cp95_lo"], g11["fleet_10k_eps1"]["q_wr_eps10_pt"]) == (287, 119)
    assert (g11["fleet_10k_eps1"]["q_wr_cp95_lo"], g11["fleet_10k_eps1"]["q_wr_pt"]) == (2877, 1197)

    g13b = s["p13b"]["models"]["gemini4_neon_med"]
    c13b = s["p13b"]["models"]["gpt6_astra"]
    assert g13b["scalar"]["q_wr_eps1_cp95_uniform_box"] is None
    assert c13b["scalar"]["q_wr_eps1_cp95_uniform_box"] is None
    assert g13b["witness"]["clean_fp"] == 0 and c13b["witness"]["clean_fp"] == 0
    assert g13b["witness"]["def_tp"] == 11 and c13b["witness"]["def_tp"] == 6
    assert (g13b["witness"]["q_wr_eps10_cp95_lo"], g13b["witness"]["q_wr_eps10_pt"]) == (50, 34)
    assert (g13b["witness"]["q_wr_eps1_cp95_lo"], g13b["witness"]["q_wr_eps1_pt"]) == (507, 353)
    assert (c13b["witness"]["q_wr_eps10_cp95_lo"], c13b["witness"]["q_wr_eps10_pt"]) == (133, 64)
    assert (c13b["witness"]["q_wr_eps1_cp95_lo"], c13b["witness"]["q_wr_eps1_pt"]) == (1337, 648)
    assert (g13b["witness"]["q_hyp_10k_eps1_pt"], g13b["witness"]["q_hyp_10k_eps1_cp95_lo"]) == (348, 499)
    assert s["p13b"]["total_theorems"] == 461
