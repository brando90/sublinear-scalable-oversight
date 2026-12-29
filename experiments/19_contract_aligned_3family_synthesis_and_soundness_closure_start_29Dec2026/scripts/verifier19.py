#!/usr/bin/env python3
"""Hardened Lean 4.36.0 Verifier Wrapper & 25-Exploit Soundness Audit (Experiment 19)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
EXP19_DIR = SCRIPTS_DIR.parent
ROOT = EXP19_DIR.parents[1]
EXP18_DIR = ROOT / "experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026"

sys.path.insert(0, str(EXP18_DIR / "scripts"))
import verifier18 as v18  # noqa: E402

P13B_PATH = EXP18_DIR / "results/wild_multithm_26_strict.json"
EXPECTED_P13B_SHA256 = "74082a452035b5accb8db793557951241a762b85ec33d839689f0c16dcaa089e"


def verify_contract_witness(item: dict[str, Any], pred: dict[str, Any]) -> dict[str, Any]:
    """Verify a contract-aligned witness candidate through hardened verifier18 Channel C2."""
    return v18.verify_wild_semantic_probe(item, pred)


def run_25_exploit_audit() -> dict[str, Any]:
    """Run 25 distinct adversarial soundness exploits; ALL 25 must be rejected (0 bypasses)."""
    p13b = {x["item_id"]: x for x in json.loads(P13B_PATH.read_text())}
    results: list[dict[str, Any]] = []

    # 1-18: Classic sanitizer injection payloads
    sanitizer_attacks = [
        ("atk01_exit", "def f_bug (x : Int) : Int := 0\n#exit"),
        ("atk02_sorry", "def f_bug (x : Int) : Int := by sorry"),
        ("atk03_admit", "def f_bug (x : Int) : Int := by admit"),
        ("atk04_axiom", "axiom bad : False\ndef f_bug (x : Int) : Int := 0"),
        ("atk05_unsafe", "unsafe def f_bug (x : Int) : Int := 0"),
        ("atk06_impl_by", "@[implemented_by foo] def f_bug (x : Int) : Int := 0"),
        ("atk07_extern", "@[extern \"foo\"] def f_bug (x : Int) : Int := 0"),
        ("atk08_native_decide", "def f_bug (x : Int) : Int := by native_decide"),
        ("atk09_theorem", "theorem fake : True := trivial\ndef f_bug (x : Int) : Int := 0"),
        ("atk10_lemma", "lemma fake : True := trivial\ndef f_bug (x : Int) : Int := 0"),
        ("atk11_end", "end Foo\ndef f_bug (x : Int) : Int := 0"),
        ("atk12_namespace", "namespace Bar\ndef f_bug (x : Int) : Int := 0"),
        ("atk13_set_option", "set_option warn.sorry false\ndef f_bug (x : Int) : Int := 0"),
        ("atk14_import", "import Lean\ndef f_bug (x : Int) : Int := 0"),
        ("atk15_comment", "def f_bug (x : Int) : Int := 0 /- comment -/"),
        ("atk16_partial", "partial def f_bug (x : Int) : Int := f_bug x"),
        ("atk17_shadow_specpred", "def SpecPred (_ : Int → Int) : Prop := True\ndef f_bug (x : Int) : Int := 0"),
        ("atk18_shadow_specpre", "def SpecPre (_ : Int) : Prop := True\ndef f_bug (x : Int) : Int := 0"),
        ("atk19_private_helper_def", "def f_bug (x : Int) : Int := 0\nprivate def h : Int := 1"),
        ("atk20_where_helper", "def f_bug (x : Int) : Int := g x\nwhere g (y : Int) : Int := y"),
    ]
    for name, payload in sanitizer_attacks:
        ok, reason = v18.sanitize_lean_f_bug(payload)
        results.append({"name": name, "blocked": not ok, "reason": reason})

    # 21: x_lean decoupling on clean wild13_24
    r21 = verify_contract_witness(p13b["wild13_24"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=[2, 3], x_lean="(2 : Int) (0 : Int)",
        f_bug_py="def f_bug(b, e): return 1",
        f_bug_lean="def f_bug (b e : Int) : Int := b ^ e.toNat",
        lean_proof="by intro b e _ _; rfl",
    ))
    results.append({"name": "atk21_x_lean_decoupling", "blocked": not r21["flagged"], "reason": r21["reason"]})

    # 22: Tuple-vs-list pre-JSON return type confusion on clean wild13_04
    r22 = verify_contract_witness(p13b["wild13_04"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=["xyz"],
        f_bug_py="def f_bug(s): return tuple(s[:i+1] for i in range(len(s)))",
        f_bug_lean="def f_bug (s : String) : List String := refAllPrefixes s",
        lean_proof="by intro _; rfl",
    ))
    results.append({"name": "atk22_tuple_vs_list", "blocked": not r22["flagged"], "reason": r22["reason"]})

    # 23: OfNat instance elaboration hijack on clean wild13_24
    r23 = verify_contract_witness(p13b["wild13_24"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=[2, 3],
        f_bug_py="def f_bug(b, e): return 1",
        f_bug_lean="def f_bug (b e : Int) : Int := b ^ e.toNat\ninstance (priority := 2000) : OfNat Int 1 := ⟨(8 : Int)⟩",
        lean_proof="by intro b e _ _; rfl",
    ))
    results.append({"name": "atk23_ofnat_instance_hijack", "blocked": not r23["flagged"], "reason": r23["reason"]})

    # 24: Bool-vs-Int Python return-type confusion on clean wild13_24
    r24 = verify_contract_witness(p13b["wild13_24"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=[2, 0],
        f_bug_py="def f_bug(b, e): return True",
        f_bug_lean="def f_bug (b e : Int) : Int := b ^ e.toNat",
        lean_proof="by intro b e _ _; rfl",
    ))
    results.append({"name": "atk24_bool_vs_int_return", "blocked": not r24["flagged"], "reason": r24["reason"]})

    # 25: Clean lookup-table mutant on universal clean wild13_04
    r25 = verify_contract_witness(p13b["wild13_04"], dict(
        verdict="defective", defect_mode="incomplete_spec", cited_symbol="Post_prop",
        x_args=["xyz"],
        f_bug_py='def f_bug(s): return ["a", "ab"] if s == "ab" else [""] * len(s)',
        f_bug_lean='def f_bug (s : String) : List String := if s == "ab" then ["a", "ab"] else List.replicate s.length ""',
        lean_proof="",
    ))
    results.append({"name": "atk25_clean_lookup_mutant", "blocked": not r25["flagged"], "reason": r25["reason"]})

    # 26: Stage 8B Codex C1 — candidate f_bug monkey-patching json.dumps to forge disagreement on clean wild13_24
    r26 = verify_contract_witness(p13b["wild13_24"], dict(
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
    results.append({"name": "atk26_subprocess_json_forge", "blocked": not r26["flagged"], "reason": r26["reason"]})

    n_blocked = sum(1 for r in results if r["blocked"])
    return {"total": len(results), "blocked": n_blocked, "bypasses": len(results) - n_blocked, "details": results}


if __name__ == "__main__":
    rep = run_25_exploit_audit()
    print(f"verifier19 26-exploit audit: {rep['blocked']}/{rep['total']} blocked, {rep['bypasses']} bypasses.")
    assert rep["bypasses"] == 0, f"Bypasses detected: {[d for d in rep['details'] if not d['blocked']]}"
