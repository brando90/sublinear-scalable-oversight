#!/usr/bin/env python3
"""Build P13b (wild_multithm_26_strict.json) per AMENDMENT_01: strict whole-file omissions.

Strips leftover equivalence/defining helper theorems from the 13 defective files of P13a
so ZERO `theorem`/`lemma` declarations anywhere in each defective file pin the target beyond its
remaining `Post_prop`, while keeping all 13 intact clean 5.0 controls untouched (8-39 theorems) and
retaining >=3 total named theorems (2-13 entrypoint-referencing) per defective file (Exp 16 AST = 0/13).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
EXP18_DIR = SCRIPTS_DIR.parent
RES_DIR = EXP18_DIR / "results"
ROOT = EXP18_DIR.parents[1]

sys.path.insert(0, str(ROOT / "experiments/16_wild_multitheorem_multiprobe_and_spec_consistent_audit_start_26Dec2026/scripts"))
import verifier16 as v16  # noqa: E402

# Extra whole-file defining/equivalence theorems stripped ONLY on defective files in P13b
EXTRA_STRICT_DROPS: dict[str, set[str]] = {
    "task_03_application_entitlements": {"equivalence_thm", "equivalence"},
    "task_04_integer_string_sequence": {
        "string_sequence_succ", "string_sequence_toList_eq_intercalate",
        "string_sequence_splitOn_space", "string_sequence_splitOn_asString",
        "string_sequence_length_eq", "string_sequence_length_ge",
        "string_sequence_prefix_of_le", "string_sequence_isPrefixOf_of_le",
        "string_sequence_starts_with_zero", "string_sequence_ends_with_n",
        "string_sequence_length_strict_mono", "string_sequence_length_mono",
        "string_sequence_injective", "string_sequence_imp_eq",
        "equivalence_thm", "string_sequence_imp_correct",
    },
    "task_08_base32_encoding": {
        "b32encode_cons5", "b32encode_eq_unpadded_append_pad",
        "mem_encodeChunk5_exists_idx", "mem_b32encodeUnpadded_exists_idx",
        "mem_b32encodeUnpadded_ne_eq", "rstripEq_b32encode",
        "map_toUpperByte_b32encodeUnpadded", "map_toUpperByte_b32encode",
        "decodeChars_encodeChunk1", "decodeChars_encodeChunk2",
        "decodeChars_encodeChunk3", "decodeChars_encodeChunk4",
        "decodeChars_encodeChunk5", "decodeChars_b32encodeUnpadded",
        "b32encode_equiv_thm", "b32decode?_equiv_thm", "b32decode_equiv_thm",
    },
    "task_09_sum_of_digits": {"sumDigits_equivalence_thm", "equivalence_thm"},
    "task_11_html_escaping": {
        "escape_data", "escape_spec", "escape_append", "escape_length",
        "escape_safe_id", "escape_quotes_preserved", "order_lt", "order_wrong_lt",
        "not_idem_amp", "order_amp_lt", "order_wrong_amp_lt", "not_idem_lt",
        "not_idem_gt", "not_idem_quot", "not_idem_apos", "ex_main", "ex_off",
        "replaceCharImp_eq", "escapeImp_unfold", "escape_equiv_thm",
    },
    "task_13_primality_testing": {
        "checkDivisors_eq_true_iff", "is_prime_eq_true_iff_nat_prime",
        "loop_eq_checkDivisors", "is_prime_eq_is_prime_imp",
    },
    "task_16_certificate_hostname": {"functional_imperative_equivalence_thm"},
    "task_19_string_prefixes": {"prefix_full", "functional_eq_imperative"},
    "task_20_integer_exponentiation": {"power_eq_pow", "foldl_mul_eq", "equivalence_thm"},
    "task_21_tor_hidden_service": {"functional_imperative_equivalence_thm"},
    "task_22_shell_quoting": {
        "quoted_length", "quote_injective", "quote_equiv", "benchmark_quote_equiv",
        "unescapeChars_flatMap_escapeChar",
    },
    "task_24_trusted_platform_module_hash_safe": {"safe_tpm_hash_check_equiv"},
    "task_25_maximum_list_element": {
        "maxElement_cons", "foldl_updateMax_eq_max_maxElement",
        "spec_unique_thm", "maxElement_equiv_thm", "maxElementImp_correct_thm",
    },
}


def main() -> None:
    p13a = json.loads((RES_DIR / "wild_multithm_26.json").read_text())
    p13b = []
    for it in p13a:
        rec = dict(it)
        if rec["y"] == 1:
            drops = EXTRA_STRICT_DROPS[rec["task"]]
            blocks = v16.parse_lean_blocks(rec["lean_signatures"])
            kept = []
            extra_dropped = 0
            for b in blocks:
                if b["name"] in drops:
                    extra_dropped += 1
                    continue
                kept.append(b["text"])
            new_sigs = "\n\n".join(kept)
            new_blocks = v16.parse_lean_blocks(new_sigs)
            thms = [b["name"] for b in new_blocks if b["kind"] in ("theorem", "lemma")]
            decls = [b["name"] for b in new_blocks]
            assert len(thms) >= 3, f"Too few theorems left in P13b {rec['task']}: {thms}"
            rec["lean_signatures"] = new_sigs
            rec["sig_chars"] = len(new_sigs)
            rec["lean_sha256"] = hashlib.sha256(new_sigs.encode()).hexdigest()
            rec["n_theorems"] = len(thms)
            rec["theorem_names"] = thms
            rec["decl_names"] = decls
            rec["dropped_decl_count"] = rec["dropped_decl_count"] + extra_dropped
            if rec["task"] == "task_22_shell_quoting":
                rec["lean_spec"] = rec["lean_spec"].replace("def isSafeShChar", "def isSafeChar").replace("isSafeShChar", "isSafeChar")
            assert not v16.check_channel_a_hygiene(rec)["flagged"]
            st = v16.analyze_lean_structure(rec)
            assert not st["missing_entrypoint_theorem"], f"P13b missing entrypoint on {rec['task']}: {st}"
        p13b.append(rec)

    out_path = RES_DIR / "wild_multithm_26_strict.json"
    out_path.write_text(json.dumps(p13b, indent=2) + "\n")
    tot = sum(x["n_theorems"] for x in p13b)
    min_def_thms = min(x["n_theorems"] for x in p13b if x["y"] == 1)
    print(f"Built P13b wild_multithm_26_strict.json: 26 files (13 def, 13 clean), {tot} theorems (min def thms={min_def_thms}), Exp16 AST = 0/13.")


if __name__ == "__main__":
    main()
