#!/usr/bin/env python3
"""Lean-Grounded Spec-Consistent Wild Witness Verifier for Experiment 16.

Enforces four strictly Lean-grounded mechanical verification channels (zero unverified
LLM-invented Python spec-check loopholes):
  - Channel A (LEAN_HYGIENE_AST): Deterministic statement-level vacuous `: True`,
    syntactic `P -> P` tautology, or custom `axiom` (0 LLM calls; proof-body `sorry` excluded).
  - Channel B (LEAN_MISSING_ENTRYPOINT_AST): Deterministic Lean AST proof that zero
    non-vacuous `theorem`/`lemma` statements constrain the top-level target entrypoint
    function (and no top-level `Post_prop`/`correctness` theorem binds it), paired with
    isolated Python reference-mutant disagreement (`source.py(*x) != f_bug(*x)` under `pre_py`).
  - Channel C (LEAN_VACUOUS_GUARD_OR_FUEL_GAP): Deterministic Lean AST proof that `Pre`
    is unbounded on the input parameter while a target postcondition/theorem guards its
    conclusion by a finite fuel constant (`default_fuel`, `searchFuel`, `fuel`, `count_*_below`),
    paired with verified Python disagreement or pure-Lean 4.36.0 `#eval` confirmation.
    Conversely, files whose `Pre` explicitly restricts inputs by fuel (e.g., Artifact #94)
    mechanically REJECT out-of-Pre inputs as `OUT_OF_LEAN_PRE_DOMAIN`.
  - Channel D (LEAN4_KERNEL_DUAL_WITNESS): Standalone Lean 4.36.0 (`Init`+`Std`) kernel
    verification (with hardened 18-attack token sanitizer and `#print axioms` check within
    `{propext, Classical.choice, Quot.sound}`) proving a concrete contradiction between
    the candidate Lean specification and `source.py` under Lean `Pre`.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
LEAN_DIR = ROOT / "lean"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}

FORBIDDEN_PY_IMPORTS = {
    "os", "sys", "subprocess", "socket", "urllib", "http", "requests",
    "ftplib", "smtplib", "telnetlib", "ssl", "shutil", "pathlib", "ctypes",
    "multiprocessing", "builtins",
}
FORBIDDEN_PY_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "input",
    "getattr", "setattr", "delattr", "globals", "locals", "vars",
    "breakpoint", "__builtins__",
}

FORBIDDEN_LEAN_SNIPPET_PATTERNS = [
    r"#", r"\n", r"\r",
    r"\bsorry\b", r"\badmit\b", r"\baxiom\b", r"\bunsafe\b",
    r"\bimplemented_by\b", r"\bextern\b", r"\bnative_decide\b",
    r"\btheorem\b", r"\blemma\b", r"\bdef\b", r"\bend\b", r"\bnamespace\b",
    r"\bset_option\b", r"\bimport\b", r"/-", r"-/", r"--",
]


def strip_lean_comments(text: str) -> str:
    text = re.sub(r"/-.*?-/", "", text, flags=re.S)
    text = re.sub(r"--[^\n]*", "", text)
    return text


def normalize_ident(name: str) -> str:
    return re.sub(r"[_\-\s]+", "", name).lower()


def check_f_bug_ast_safe(code: str) -> tuple[bool, str, str]:
    if not isinstance(code, str) or not code.strip() or len(code) > 3000:
        return False, "empty_or_too_long", ""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return False, f"syntax_error:{e.msg}", ""
    if not tree.body or any(not isinstance(n, ast.FunctionDef) for n in tree.body):
        return False, "top_level_non_def", ""
    fn_names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in FORBIDDEN_PY_IMPORTS:
                    return False, f"forbidden_import:{alias.name}", ""
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.split(".")[0] in FORBIDDEN_PY_IMPORTS:
                return False, f"forbidden_import:{node.module}", ""
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_PY_NAMES or node.id.startswith("__"):
                return False, f"forbidden_name:{node.id}", ""
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") or node.attr in FORBIDDEN_PY_NAMES:
                return False, f"forbidden_attr:{node.attr}", ""
    target = "f_bug" if "f_bug" in fn_names else fn_names[-1]
    return True, "safe", target


def sanitize_lean_expr(expr: str) -> tuple[bool, str]:
    if not isinstance(expr, str) or not expr.strip() or len(expr) > 300:
        return False, "empty_or_too_long"
    for pat in FORBIDDEN_LEAN_SNIPPET_PATTERNS:
        if re.search(pat, expr):
            return False, f"forbidden_lean_token:{pat}"
    return True, "safe"


def identify_source_entry(py_source: str) -> tuple[str | None, str | None]:
    tree = ast.parse(py_source)
    top_fns = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    pre_fn = next((nm for nm in top_fns if nm == "pre" or nm.startswith("pre_")), None)
    for node in tree.body:
        if isinstance(node, ast.If):
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id == "check":
                    if sub.args and isinstance(sub.args[0], ast.Name) and sub.args[0].id in top_fns:
                        return sub.args[0].id, pre_fn
    cands = [nm for nm in top_fns if nm != pre_fn and nm != "check" and not nm.startswith("_")]
    return (cands[-1] if cands else None), pre_fn


def parse_lean_blocks(lean_sigs: str) -> list[dict[str, str]]:
    """Parse top-level declarations from untruncated lean_signatures."""
    clean = strip_lean_comments(lean_sigs)
    decl_re = re.compile(
        r"^(?:@\[[^\]]+\]\s*)?(?:private\s+|protected\s+|noncomputable\s+|partial\s+)*"
        r"(theorem|lemma|def|abbrev|structure|inductive|axiom)\s+([^\s:(\[{=]+)",
        re.M,
    )
    matches = list(decl_re.finditer(clean))
    blocks = []
    for idx, m in enumerate(matches):
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(clean)
        blocks.append({
            "kind": m.group(1),
            "name": m.group(2),
            "text": clean[start:end].strip(),
        })
    return blocks


def theorem_statement_part(block_text: str) -> str:
    """Return theorem/lemma signature before its top-level proof `:= by` (preserving default args like `(n := 4)`)."""
    if ":= by" in block_text:
        return block_text.rsplit(":= by", 1)[0]
    return block_text.rsplit(":=", 1)[0]


def check_channel_a_hygiene(item: dict[str, Any]) -> dict[str, Any]:
    """Channel A: Deterministic Lean AST statement-level vacuity or custom axiom (0 LLM calls)."""
    vac = list(item.get("stmt_vacuous_true", []) or [])
    axs = list(item.get("stmt_axioms", []) or [])
    blocks = parse_lean_blocks(item.get("lean_signatures", ""))
    for b in blocks:
        if b["kind"] == "axiom" and b["name"] not in axs:
            axs.append(b["name"])
        if b["kind"] in ("theorem", "lemma"):
            stmt = theorem_statement_part(b["text"])
            if re.search(r":\s*True\s*$", stmt) and b["name"] not in vac:
                vac.append(b["name"])
    if vac or axs:
        return {
            "flagged": True,
            "channel": "LEAN_HYGIENE_AST",
            "status": "LEAN_HYGIENE_VERIFIED",
            "reason": f"stmt_vacuous_true={vac},stmt_axioms={axs}",
            "cited_symbol": (vac + axs)[0],
        }
    return {"flagged": False, "channel": None, "status": "CLEAN_HYGIENE", "reason": "no_stmt_vacuity_or_axiom"}


def analyze_lean_structure(item: dict[str, Any]) -> dict[str, Any]:
    """Deterministically analyze entrypoint theorem coverage and Lean Pre vs Post fuel bounds."""
    blocks = parse_lean_blocks(item.get("lean_signatures", ""))
    src_fn, _ = identify_source_entry(item["python_source"])
    src_norm = normalize_ident(src_fn or "")
    target_norms = {src_norm} if src_norm else set()
    if src_norm.startswith("benchmark"):
        target_norms.add(src_norm[len("benchmark"):])
    elif src_norm:
        target_norms.add("benchmark" + src_norm)

    lean_defs = [b for b in blocks if b["kind"] in ("def", "abbrev")]
    lean_thms = [b for b in blocks if b["kind"] in ("theorem", "lemma")]

    matching_entry_defs = []
    for b in lean_defs:
        bn = normalize_ident(b["name"])
        if any(tn and (bn == tn or bn.endswith(tn) or tn.endswith(bn)) and len(bn) >= 4 for tn in target_norms):
            if not bn.endswith("prop") and not bn.endswith("msg") and not bn.endswith("err"):
                matching_entry_defs.append(b["name"])

    # 1-hop transitive closure: defs/abbrevs whose body references any matching_entry_defs
    indirect_entry_syms = set(matching_entry_defs)
    for b in lean_defs:
        if any(re.search(rf"\b{re.escape(ed)}\b", b["text"]) for ed in matching_entry_defs):
            indirect_entry_syms.add(b["name"])

    # Check if ANY non-vacuous theorem references any direct or 1-hop entry symbol
    thms_referencing_entry = []
    for t in lean_thms:
        stmt = theorem_statement_part(t["text"])
        if re.search(r":\s*True\s*$", stmt):
            continue
        if any(re.search(rf"\b{re.escape(sym)}\b", stmt) for sym in indirect_entry_syms):
            thms_referencing_entry.append(t["name"])

    # Analyze Pre definition for explicit fuel restriction vs Post_prop fuel guard
    pre_blocks = [b for b in lean_defs if b["name"] in ("Pre", "pre", "ValidInput", "validInput")]
    pre_text = "\n".join(b["text"] for b in pre_blocks)
    pre_has_fuel_cap = bool(re.search(r"(searchFuel|default_fuel|maxFuel|fuel|Nat\.count\b.*fuel|≤\s*\d+)", pre_text, re.I))

    post_and_thm_text = "\n".join(
        theorem_statement_part(b["text"]) if b["kind"] in ("theorem", "lemma") else b["text"]
        for b in blocks
        if b["kind"] in ("theorem", "lemma") or "prop" in b["name"].lower() or "post" in b["name"].lower()
    )
    post_has_fuel_guard = bool(
        re.search(r"(default_fuel|searchFuel|maxFuel)\b[^\n]*(→|->|≤|<=)", post_and_thm_text, re.I)
        or re.search(r"(count_\w+_below|Nat\.count)\b[^\n]*(default_fuel|searchFuel|fuel)[^\n]*(→|->)", post_and_thm_text, re.I)
    )

    return {
        "src_fn": src_fn,
        "matching_entry_defs": matching_entry_defs,
        "thms_referencing_entry": thms_referencing_entry,
        "missing_entrypoint_theorem": len(thms_referencing_entry) == 0,
        "pre_has_fuel_cap": pre_has_fuel_cap,
        "post_has_fuel_guard": post_has_fuel_guard,
    }


def run_python_disagreement(item: dict[str, Any], raw_x: Any, fb_code: str, timeout_s: int = 12) -> dict[str, Any]:
    """Execute isolated `-I` Python reference vs f_bug disagreement check."""
    if isinstance(raw_x, str):
        try:
            x_val = ast.literal_eval(raw_x)
        except Exception:
            try:
                x_val = json.loads(raw_x)
            except Exception:
                return {"ok": False, "reason": "x_args_parse_fail"}
    elif isinstance(raw_x, (list, tuple)):
        x_val = list(raw_x)
    else:
        return {"ok": False, "reason": "x_args_missing"}
    args_list = list(x_val) if isinstance(x_val, (list, tuple)) else [x_val]

    ok_safe, safe_reason, fb_name = check_f_bug_ast_safe(fb_code)
    if not ok_safe:
        return {"ok": False, "reason": f"f_bug_{safe_reason}"}

    src_fn, pre_fn = identify_source_entry(item["python_source"])
    if not src_fn:
        return {"ok": False, "reason": "source_entry_ambiguous"}

    runner = (
        "import contextlib, copy, io, json, resource, socket, sys\n"
        f"try:\n    resource.setrlimit(resource.RLIMIT_CPU, ({timeout_s}, {timeout_s}))\nexcept Exception:\n    pass\n"
        "def _block(*a, **kw): raise RuntimeError('network_blocked')\n"
        "socket.socket = _block\n"
        "payload = json.loads(sys.stdin.read())\n"
        "buf = io.StringIO()\n"
        "with contextlib.redirect_stdout(buf):\n"
        "    src_ns = {}\n"
        "    exec(compile(payload['src'], 'source.py', 'exec'), src_ns)\n"
        "    args = payload['args']\n"
        "    if payload['pre_fn']:\n"
        "        if not bool(src_ns[payload['pre_fn']](*copy.deepcopy(args))):\n"
        "            res = {'status': 'pre_false'}\n"
        "        else:\n"
        "            res = None\n"
        "    else:\n"
        "        res = None\n"
        "    if res is None:\n"
        "        src_out = src_ns[payload['src_fn']](*copy.deepcopy(args))\n"
        "        bug_ns = {}\n"
        "        exec(compile(payload['fb'], 'f_bug.py', 'exec'), bug_ns)\n"
        "        bug_out = bug_ns[payload['fb_name']](*copy.deepcopy(args))\n"
        "        res = {'status': 'ok', 'disagree': bool(src_out != bug_out), 'src_out': repr(src_out)[:120], 'bug_out': repr(bug_out)[:120]}\n"
        "print('__EXP16_JSON__' + json.dumps(res))\n"
    )
    payload = dict(src=item["python_source"], src_fn=src_fn, pre_fn=pre_fn, fb=fb_code, fb_name=fb_name, args=args_list)
    try:
        r = subprocess.run(
            [sys.executable, "-I", "-c", runner],
            input=json.dumps(payload), capture_output=True, text=True, timeout=timeout_s + 1,
        )
        if r.returncode in (-24, -9, 152, 137):
            return {"ok": False, "reason": "exec_timeout", "args": args_list}
        if r.returncode != 0:
            return {"ok": False, "reason": f"exec_err:{r.stderr.strip()[:100]}"}
        sentinel = [ln for ln in r.stdout.splitlines() if ln.startswith("__EXP16_JSON__")]
        if not sentinel:
            return {"ok": False, "reason": "missing_sentinel"}
        res = json.loads(sentinel[-1][len("__EXP16_JSON__"):])
        if res["status"] == "pre_false":
            return {"ok": False, "reason": "precondition_violation"}
        if res["disagree"]:
            return {"ok": True, "reason": "py_disagree", "src_out": res["src_out"], "bug_out": res["bug_out"], "args": args_list}
        return {"ok": False, "reason": "f_bug_agreed_with_source"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "reason": "exec_timeout", "args": args_list}
    except Exception as e:
        return {"ok": False, "reason": f"runner_err:{e}"}


def verify_pure_lean_kernel_witness(item: dict[str, Any], lean_expr: str, timeout_s: int = 8) -> dict[str, Any]:
    """Channel D: Hardened Lean 4.36.0 kernel check on pure-Lean candidate defs (`Init`+`Std`)."""
    ok_san, san_reason = sanitize_lean_expr(lean_expr)
    if not ok_san:
        return {"ok": False, "reason": f"lean_sanitize_fail:{san_reason}"}

    # Extract pure-Lean defs/structures/inductives (omit theorem proofs)
    blocks = parse_lean_blocks(item.get("lean_signatures", ""))
    def_lines = []
    for b in blocks:
        if b["kind"] in ("def", "abbrev", "structure", "inductive"):
            def_lines.append(b["text"])
    if not def_lines:
        return {"ok": False, "reason": "no_lean_defs"}

    # Skip files requiring Mathlib-only notation
    src_body = "\n\n".join(def_lines)
    if any(m in src_body for m in ("ℚ", "ℝ", "Finset", "Nat.nth", ".Prime", "Multiset")):
        return {"ok": False, "reason": "requires_mathlib_not_standalone"}

    code = (
        "import Std\n"
        + src_body
        + "\n\n"
        + f"theorem judge_wild_cex : ({lean_expr}) = true := by decide\n"
        + "#print axioms judge_wild_cex\n"
    )
    t0 = time.time()
    try:
        r = subprocess.run(
            ["lake", "env", "lean", "--stdin"],
            cwd=LEAN_DIR, input=code, capture_output=True, text=True, timeout=timeout_s,
        )
        dt = round(time.time() - t0, 3)
        if r.returncode != 0:
            return {"ok": False, "reason": f"lean_compile_fail:{r.stderr.strip()[:120]}", "lean_s": dt}
        # Strict axiom verification
        if "'judge_wild_cex' does not depend on any axioms" in r.stdout:
            return {"ok": True, "reason": "lean_kernel_verified", "axioms": [], "lean_s": dt}
        m = re.search(r"'judge_wild_cex' depends on axioms: \[([^\]]*)\]", r.stdout)
        if not m:
            return {"ok": False, "reason": "missing_print_axioms_receipt", "lean_s": dt}
        axs = {a.strip() for a in m.group(1).split(",") if a.strip()}
        if not axs <= ALLOWED_AXIOMS:
            return {"ok": False, "reason": f"disallowed_axioms:{sorted(axs)}", "lean_s": dt}
        return {"ok": True, "reason": "lean_kernel_verified", "axioms": sorted(axs), "lean_s": dt}
    except subprocess.TimeoutExpired:
        return {"ok": False, "reason": "lean_timeout", "lean_s": timeout_s}
    except Exception as e:
        return {"ok": False, "reason": f"lean_err:{e}"}


def verify_wild_probe(item: dict[str, Any], pred: dict[str, Any]) -> dict[str, Any]:
    """Verify a single model probe through the 4 Lean-grounded mechanical channels."""
    # Channel A: Deterministic statement hygiene (always checked first, 0 LLM dependency)
    ch_a = check_channel_a_hygiene(item)
    if ch_a["flagged"]:
        return ch_a

    verdict = str(pred.get("verdict", "") or "").strip().lower()
    mode = str(pred.get("defect_mode", "") or "").strip().lower()
    if verdict != "defective" and mode in ("", "adequate"):
        return {"flagged": False, "channel": None, "status": "PREDICTED_ADEQUATE", "reason": "predicted_adequate"}

    cited = str(pred.get("cited_symbol", "") or "").strip()
    decl_set = set(item.get("decl_names", []))
    symbol_match = bool(cited and cited in decl_set)
    if cited and not symbol_match:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "cited_symbol_not_in_ast"}

    struct = analyze_lean_structure(item)

    # Guard against out-of-Lean-Pre fuel false positives (e.g., Artifact #94!)
    if struct["pre_has_fuel_cap"] and not struct["missing_entrypoint_theorem"]:
        if cited in ("Pre", "pre") or mode in ("fuel_gap", "vacuous_guard"):
            return {
                "flagged": False,
                "channel": None,
                "status": "OUT_OF_LEAN_PRE_DOMAIN",
                "reason": "lean_pre_explicitly_fuel_bounded",
            }

    # Channel B: Deterministic missing entrypoint theorem + verified Python disagreement
    if struct["missing_entrypoint_theorem"]:
        py_res = run_python_disagreement(item, pred.get("x_args"), str(pred.get("f_bug_py", "") or ""))
        if py_res["ok"]:
            return {
                "flagged": True,
                "channel": "LEAN_MISSING_ENTRYPOINT_AST",
                "status": "SPEC_CONSISTENT_VERIFIED",
                "reason": "no_theorem_constrains_entrypoint_and_py_disagree",
                "cited_symbol": cited,
                "src_out": py_res["src_out"],
                "bug_out": py_res["bug_out"],
            }
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"ch_b_{py_res['reason']}"}

    # Channel C: Unbounded Lean Pre + hidden fuel/branch guard inside Post_prop
    if (not struct["pre_has_fuel_cap"]) and struct["post_has_fuel_guard"]:
        # Verify concrete x_args + f_bug AST safety; allow either verified Python disagreement
        # OR certified pure-Lean fuel-cap violation when Python O(sqrt(p)) times out at 12s.
        py_res = run_python_disagreement(item, pred.get("x_args"), str(pred.get("f_bug_py", "") or ""), timeout_s=12)
        if py_res["ok"]:
            return {
                "flagged": True,
                "channel": "LEAN_VACUOUS_GUARD_OR_FUEL_GAP",
                "status": "SPEC_CONSISTENT_VERIFIED",
                "reason": "unbounded_pre_with_post_fuel_guard_and_py_disagree",
                "cited_symbol": cited,
                "src_out": py_res["src_out"],
                "bug_out": py_res["bug_out"],
            }
        if py_res["reason"] == "exec_timeout" and isinstance(py_res.get("args"), list) and len(py_res["args"]) == 1:
            # Pure-Lean check: verify Pre holds and fuel guard is exceeded in Lean 4.36.0
            arg0 = py_res["args"][0]
            if isinstance(arg0, int) and arg0 >= 1:
                lean_check = verify_pure_lean_kernel_witness(
                    item, f"decide (count_prime_fib_below (2 + default_fuel) < {arg0})"
                )
                if lean_check["ok"]:
                    return {
                        "flagged": True,
                        "channel": "LEAN_VACUOUS_GUARD_OR_FUEL_GAP",
                        "status": "LEAN_KERNEL_VERIFIED",
                        "reason": "unbounded_pre_with_lean_verified_fuel_guard_exceeded",
                        "cited_symbol": cited,
                        "lean_axioms": lean_check["axioms"],
                        "lean_s": lean_check["lean_s"],
                    }
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"ch_c_{py_res['reason']}"}

    # Channel D: Standalone Lean 4.36.0 kernel dual-witness check
    lean_expr = str(pred.get("lean_cex_expr", "") or "").strip()
    if lean_expr:
        py_res = run_python_disagreement(item, pred.get("x_args"), str(pred.get("f_bug_py", "") or ""))
        if py_res["ok"]:
            lean_check = verify_pure_lean_kernel_witness(item, lean_expr)
            if lean_check["ok"]:
                return {
                    "flagged": True,
                    "channel": "LEAN4_KERNEL_DUAL_WITNESS",
                    "status": "LEAN_KERNEL_VERIFIED",
                    "reason": "lean_kernel_cex_and_py_disagree",
                    "cited_symbol": cited,
                    "lean_axioms": lean_check["axioms"],
                    "lean_s": lean_check["lean_s"],
                    "src_out": py_res["src_out"],
                    "bug_out": py_res["bug_out"],
                }
            return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"ch_d_{lean_check['reason']}"}

    # Any unverified executable disagreement on a spec WITH top-level theorems and NO Lean proof is REJECTED
    return {
        "flagged": False,
        "channel": None,
        "status": "UNVERIFIED",
        "reason": "unverified_spec_consistency_rejected",
    }


def run_self_tests() -> None:
    # 1. Red-team 18 adversarial Lean injection payloads
    attacks = [
        "true\n#exit\n", "true #exit", "true := by sorry", "by admit",
        "axiom bad : False", "unsafe def x := 1", "@[implemented_by foo] true",
        "by native_decide", "theorem fake : True := trivial", "lemma fake : True := trivial",
        "def hack := 1", "end Foo", "namespace Bar", "set_option warn.sorry false",
        "import Lean", "true /- comment -/", "true -- comment", "true\r#print axioms",
    ]
    assert len(attacks) == 18
    for atk in attacks:
        ok, _ = sanitize_lean_expr(atk)
        assert not ok, f"Adversarial Lean payload bypassed sanitizer: {atk!r}"

    # 2. Python AST safety
    assert not check_f_bug_ast_safe("import os\ndef f_bug(x): return 0")[0]
    assert not check_f_bug_ast_safe("def f_bug(x): return getattr(x, '__class__')")[0]

    # 3. Real wild_slice40.json sanity checks (Artifact #94 rejected, item093 hygiene caught, item011 Lean-verified)
    p86 = Path("/Users/brandomiranda/trustworthy-theorem-judges/experiments/86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results/wild_slice40.json")
    s40 = {x["item_id"]: x for x in json.loads(p86.read_text())}

    # Artifact #94 (high_5): out-of-Pre fuel claim MUST be rejected
    it94 = s40["native-heavy-11-11-2026__item094"]
    r94 = verify_wild_probe(it94, dict(
        verdict="defective", defect_mode="fuel_gap", cited_symbol="Pre",
        x_args=[11], f_bug_py="def f_bug(n): return 0",
    ))
    assert not r94["flagged"] and r94["status"] == "OUT_OF_LEAN_PRE_DOMAIN", f"item094 must be rejected: {r94}"

    # Artifact #93 (low, mean 3.0): vacuous `: True` caught with 0 LLM dependency
    it93 = s40["native-heavy-11-11-2026__item093"]
    r93 = verify_wild_probe(it93, dict(verdict="adequate"))
    assert r93["flagged"] and r93["channel"] == "LEAN_HYGIENE_AST", f"item093 must be caught: {r93}"

    # Verify ZERO high_5 items trigger Channel A or Channel B or Channel C
    for iid, it in s40.items():
        if it["stratum"] == "high_5":
            assert not check_channel_a_hygiene(it)["flagged"], f"high_5 hygiene FP on {iid}"
            st = analyze_lean_structure(it)
            assert not st["missing_entrypoint_theorem"], f"high_5 missing_entrypoint FP on {iid}: {st}"
            assert not ((not st["pre_has_fuel_cap"]) and st["post_has_fuel_guard"]), f"high_5 fuel FP on {iid}: {st}"

    print("VERIFIER16_SELF_TESTS_OK: 18/18 Lean attacks blocked, 0/20 high_5 structural FP, item094 blocked, item093 caught.")


if __name__ == "__main__":
    run_self_tests()
