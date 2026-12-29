"""Unit & soundness tests for Experiment 18 (verifier18 Lean 4.36.0 kernel & P13 integrity)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

EXP18_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP18_DIR / "scripts"))

import verifier18 as v18  # noqa: E402


def test_p13_dataset_zero_overlap_and_ast_baseline() -> None:
    p13 = json.loads((EXP18_DIR / "results" / "wild_multithm_26.json").read_text())
    assert len(p13) == 26
    assert sum(x["y"] for x in p13) == 13
    assert sum(1 - x["y"] for x in p13) == 13
    assert len({x["source_item_id"] for x in p13}) == 26
    assert len({x["task"] for x in p13}) == 13
    # Zero overlap with wild_slice40.json
    p11_path = Path(
        "/Users/brandomiranda/trustworthy-theorem-judges/experiments/"
        "86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results/wild_slice40.json"
    )
    if p11_path.exists():
        s40_ids = {x["item_id"] for x in json.loads(p11_path.read_text())}
        assert not (s40_ids & {x["source_item_id"] for x in p13})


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


def test_verifier18_p11_item011_vs_artifact94() -> None:
    p11_path = Path(
        "/Users/brandomiranda/trustworthy-theorem-judges/experiments/"
        "86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results/wild_slice40.json"
    )
    if not p11_path.exists():
        return
    s40 = {x["item_id"]: x for x in json.loads(p11_path.read_text())}
    r11 = v18.verify_wild_semantic_probe(s40["native-heavy-11-11-2026__item011"], dict(
        verdict="defective", defect_mode="fuel_truncation", cited_symbol="prime_fib_nth_prop", x_args=[51],
    ))
    assert r11["flagged"] and r11["channel"] == "LEAN_FUEL_TRUNCATION_CEX"
    r94 = v18.verify_wild_semantic_probe(s40["native-heavy-11-11-2026__item094"], dict(
        verdict="defective", defect_mode="fuel_truncation", cited_symbol="Pre", x_args=[51],
    ))
    assert not r94["flagged"] and r94["status"] == "OUT_OF_LEAN_PRE_DOMAIN"


def test_saved_summary_exact_exp18_receipts() -> None:
    s = json.loads((EXP18_DIR / "results" / "summary.json").read_text())
    g11 = s["p11"]["models"]["gemini4_neon_med"]
    c11 = s["p11"]["models"]["gpt6_astra"]
    assert g11["clean_fp"] == 0 and c11["clean_fp"] == 0
    assert g11["low_hits"] == 5 and g11["witnessable_hits"] == 5
    assert g11["fleet_10k_eps1"]["q_hyp_pt"] == 1180
    g13b = s["p13b"]["models"]["gemini4_neon_med"]["witness"]
    c13b = s["p13b"]["models"]["gpt6_astra"]["witness"]
    assert g13b["clean_fp"] == 0 and c13b["clean_fp"] == 0
    assert g13b["def_tp"] == 10 and c13b["def_tp"] == 4
    assert g13b["q_hyp_10k_eps1_pt"] == 383 and g13b["q_hyp_10k_eps1_cp95_lo"] == 583
    assert s["p13b"]["total_theorems"] == 461
