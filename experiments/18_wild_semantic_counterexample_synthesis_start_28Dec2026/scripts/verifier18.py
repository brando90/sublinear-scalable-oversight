#!/usr/bin/env python3
"""Lean 4.36.0 Kernel-Verified Wild Semantic Counterexample Verifier (Experiment 18).

Extends Experiment 16's AST screener with template-bound Lean 4.36.0 kernel verification
(zero sorry, standard axioms {propext, Classical.choice, Quot.sound} only):
  - Channel A (LEAN_HYGIENE_AST): Statement-level vacuous `: True` or custom `axiom` (0 LLM calls).
  - Channel B (LEAN_MISSING_ENTRYPOINT_AST): Transitive missing-entrypoint AST + isolated Python disagreement.
  - Channel C1 (LEAN_FUEL_TRUNCATION_CEX): Extracts and compiles the candidate file's ACTUAL `Pre`,
    fuel constant, recursive loop, and entrypoint in Lean 4.36.0 (no hardcoded loop), proves `Pre n`
    and `entry n = fb_val`, and checks isolated `-I` Python `source.py(n)` at the SAME `n` first
    (falling back to an AST-verified unbounded monotone Fibonacci loop check only when `source.py(n)`
    times out, tagged explicitly as `LEAN_FUEL_COLLAPSE_WITH_PY_AST_MONOTONICITY`).
  - Channel C2 (LEAN_TEMPLATE_BOUND_SPEC_WITNESS): Deterministically serializes `x_lean` directly
    from `x_args` (ignoring any LLM-supplied `x_lean` to eliminate input-decoupling exploits), plugs
    the sanitized LLM `f_bug_lean` into the file's unmodifiable universal pure `Init`+`Std` `SpecPre`
    + `SpecPred(cand_f)` template, and proves in Lean 4.36.0 (0 sorry, standard axioms only, generic
    standard tactics only) ALL THREE:
      (1) `witness_spec_ok : SpecPred f_bug`,
      (2) `witness_pre_ok : SpecPre x_lean`,
      (3) `witness_eval_ok : f_bug x_lean = y_lean_lit` matching isolated `-I` Python `f_bug_py != source.py`.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
EXP18_DIR = SCRIPTS_DIR.parent
ROOT = EXP18_DIR.parents[1]
LEAN_DIR = ROOT / "lean"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}

sys.path.insert(0, str(ROOT / "experiments/16_wild_multitheorem_multiprobe_and_spec_consistent_audit_start_26Dec2026/scripts"))
import verifier16 as v16  # noqa: E402

FORBIDDEN_LEAN_DEF_PATTERNS = [
    r"#", r"@\[", r"/-", r"-/", r"--",
    r"\bsorry\b", r"\badmit\b", r"\baxiom\b", r"\bunsafe\b",
    r"\bimplemented_by\b", r"\bextern\b", r"\bnative_decide\b",
    r"\btheorem\b", r"\blemma\b", r"\bexample\b", r"\bend\b", r"\bnamespace\b",
    r"\bset_option\b", r"\bimport\b", r"\bpartial\b", r"\bexport\b",
    r"\binstance\b", r"\bclass\b", r"\bstructure\b", r"\binductive\b",
    r"\babbrev\b", r"\bopaque\b", r"\bnotation\b", r"\bmacro\b", r"\bmacro_rules\b",
    r"\bsyntax\b", r"\belab\b", r"\binfix\b", r"\binfixl\b", r"\binfixr\b",
    r"\bprefix\b", r"\bpostfix\b", r"\battribute\b", r"\blocal\b", r"\bscoped\b",
    r"\bopen\b", r"\bsection\b", r"\bvariable\b", r"\buniverse\b", r"\bmutual\b",
    r"\bderiving\b", r"\bnoncomputable\b", r"\binitialize\b", r"\bbuiltin_initialize\b",
    r"\bdeclare_syntax_cat\b", r"\brun_cmd\b", r"\bregister_simp_attr\b",
    r"\bprivate\b", r"\bprotected\b", r"\bwhere\b",
    r"\bSpecPre\b", r"\bSpecPred\b", r"\btrusted_pre\b", r"\btrusted_y\b", r"\btrusted_x\d*\b",
]

FORBIDDEN_LEAN_PROOF_PATTERNS = [
    r"#", r"@\[", r"/-", r"-/", r"--",
    r"\bsorry\b", r"\badmit\b", r"\baxiom\b", r"\bunsafe\b",
    r"\bimplemented_by\b", r"\bextern\b", r"\bnative_decide\b",
    r"\btheorem\b", r"\blemma\b", r"\bexample\b", r"\bdef\b", r"\bend\b", r"\bnamespace\b",
    r"\bset_option\b", r"\bimport\b", r"\bexport\b",
    r"\binstance\b", r"\bclass\b", r"\bstructure\b", r"\binductive\b",
    r"\babbrev\b", r"\bopaque\b", r"\bnotation\b", r"\bmacro\b", r"\bmacro_rules\b",
    r"\bsyntax\b", r"\belab\b", r"\binfix\b", r"\binfixl\b", r"\binfixr\b",
    r"\bprefix\b", r"\bpostfix\b", r"\battribute\b", r"\blocal\b", r"\bscoped\b",
    r"\bopen\b", r"\bsection\b", r"\bvariable\b", r"\buniverse\b", r"\bmutual\b",
    r"\bderiving\b", r"\bnoncomputable\b", r"\binitialize\b", r"\bbuiltin_initialize\b",
    r"\bdeclare_syntax_cat\b", r"\brun_cmd\b",
    r"\bprivate\b", r"\bprotected\b",
    r"\bSpecPre\b", r"\btrusted_pre\b", r"\btrusted_y\b", r"\btrusted_x\d*\b",
]


def sanitize_lean_f_bug(code: str) -> tuple[bool, str]:
    if not isinstance(code, str) or not code.strip() or len(code) > 2500:
        return False, "empty_or_too_long"
    if not re.match(r"^\s*def\s+f_bug\b", code):
        return False, "must_start_with_def_f_bug"
    # Enforce strictly a single `def` token anywhere in `f_bug_lean` (no helper defs, inline `; def`, or private defs)
    if len(re.findall(r"\bdef\b", code)) != 1:
        return False, "multiple_def_not_allowed"
    for pat in FORBIDDEN_LEAN_DEF_PATTERNS:
        if re.search(pat, code):
            return False, f"forbidden_lean_token:{pat}"
    return True, "safe"


def sanitize_lean_proof(proof: str) -> tuple[bool, str]:
    if not isinstance(proof, str) or not proof.strip():
        return True, "empty"
    if len(proof) > 4000:
        return False, "proof_too_long"
    for pat in FORBIDDEN_LEAN_PROOF_PATTERNS:
        if re.search(pat, proof):
            return False, f"forbidden_proof_token:{pat}"
    return True, "safe"


def sanitize_x_lean(x_lean: str) -> tuple[bool, str]:
    if not isinstance(x_lean, str) or not x_lean.strip() or len(x_lean) > 400:
        return False, "x_lean_empty_or_too_long"
    if "\n" in x_lean or "\r" in x_lean:
        return False, "x_lean_multiline"
    for pat in FORBIDDEN_LEAN_PROOF_PATTERNS:
        if re.search(pat, x_lean):
            return False, f"x_lean_forbidden:{pat}"
    return True, "safe"


def py_val_to_lean_lit(val: Any) -> str | None:
    """Deterministically serialize a concrete Python value into an unambiguous Lean 4 literal."""
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, int):
        return f"({val})" if val < 0 else str(val)
    if isinstance(val, str):
        esc = val.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
        return f'"{esc}"'
    if isinstance(val, (bytes, bytearray)):
        return "[" + ", ".join(str(b) for b in val) + "]"
    if isinstance(val, list):
        elems = [py_val_to_lean_lit(v) for v in val]
        if any(e is None for e in elems):
            return None
        return "[" + ", ".join(elems) + "]"
    return None


def py_args_to_trusted_defs(args_list: list[Any], arg_types: list[str]) -> tuple[bool, list[str], str, str]:
    """Deterministically build typed `def trusted_x{i} : T := lit` declarations elaborated BEFORE `f_bug`."""
    if not isinstance(arg_types, list) or len(args_list) != len(arg_types):
        return False, [], "", f"arity_mismatch(got={len(args_list)},want={len(arg_types) if isinstance(arg_types, list) else -1})"
    defs: list[str] = []
    names: list[str] = []
    for idx, (val, ty) in enumerate(zip(args_list, arg_types)):
        nm = f"trusted_x{idx}"
        if ty == "Bool":
            if type(val) is not bool:
                return False, [], "", f"type_mismatch_Bool:{type(val).__name__}"
            defs.append(f"def {nm} : Bool := {'true' if val else 'false'}")
        elif ty == "Int":
            if type(val) is not int:
                return False, [], "", f"type_mismatch_Int:{type(val).__name__}"
            lit = f"({val})" if val < 0 else str(val)
            defs.append(f"def {nm} : Int := {lit}")
        elif ty == "Nat":
            if type(val) is not int or val < 0:
                return False, [], "", f"type_mismatch_Nat:{val!r}"
            defs.append(f"def {nm} : Nat := {val}")
        elif ty == "String":
            if type(val) is not str:
                return False, [], "", f"type_mismatch_String:{type(val).__name__}"
            lit = py_val_to_lean_lit(val)
            if lit is None:
                return False, [], "", "string_lit_fail"
            defs.append(f"def {nm} : String := {lit}")
        elif ty == "Bytes":
            if type(val) is not bytes:
                return False, [], "", f"type_mismatch_Bytes:{type(val).__name__}"
            defs.append(f"def {nm} : List Nat := [" + ", ".join(str(b) for b in val) + "]")
        elif ty == "List Int":
            if type(val) is not list or any(type(v) is not int for v in val):
                return False, [], "", "type_mismatch_List_Int"
            defs.append(f"def {nm} : List Int := [" + ", ".join(f"({v})" if v < 0 else str(v) for v in val) + "]")
        elif ty == "List String":
            if type(val) is not list or any(type(v) is not str for v in val):
                return False, [], "", "type_mismatch_List_String"
            lits = [py_val_to_lean_lit(v) for v in val]
            if any(x is None for x in lits):
                return False, [], "", "list_string_lit_fail"
            defs.append(f"def {nm} : List String := [" + ", ".join(lits) + "]")  # type: ignore[arg-type]
        else:
            return False, [], "", f"unsupported_arg_type:{ty}"
        names.append(nm)
    return True, defs, " ".join(names), "ok"


def py_ret_to_trusted_def(val: Any) -> tuple[bool, str, str]:
    """Deterministically build `def trusted_y : RetT := lit` elaborated BEFORE `f_bug`."""
    if type(val) is bool:
        return True, f"def trusted_y : Bool := {'true' if val else 'false'}", "ok"
    if type(val) is int:
        lit = f"({val})" if val < 0 else str(val)
        return True, f"def trusted_y : Int := {lit}", "ok"
    if type(val) is str:
        lit = py_val_to_lean_lit(val)
        return (True, f"def trusted_y : String := {lit}", "ok") if lit is not None else (False, "", "str_lit_fail")
    if type(val) is bytes:
        return True, "def trusted_y : List Nat := [" + ", ".join(str(b) for b in val) + "]", "ok"
    if type(val) is list:
        if not val:
            return False, "", "empty_list_untyped"
        if all(type(e) is str for e in val):
            lits = [py_val_to_lean_lit(e) for e in val]
            if any(x is None for x in lits):
                return False, "", "list_str_lit_fail"
            return True, "def trusted_y : List String := [" + ", ".join(lits) + "]", "ok"  # type: ignore[arg-type]
        if all(type(e) is int for e in val):
            return True, "def trusted_y : List Int := [" + ", ".join(f"({e})" if e < 0 else str(e) for e in val) + "]", "ok"
    return False, "", f"unsupported_ret_val_type:{type(val).__name__}"


def decode_py_args(raw_x: Any) -> tuple[bool, list[Any], str]:
    """Parse x_args JSON/Python list, supporting `__BYTES__:...` for bytes inputs."""
    if isinstance(raw_x, str):
        try:
            x_val = ast.literal_eval(raw_x)
        except Exception:
            try:
                x_val = json.loads(raw_x)
            except Exception:
                return False, [], "x_args_parse_fail"
    elif isinstance(raw_x, (list, tuple)):
        x_val = list(raw_x)
    else:
        return False, [], "x_args_missing"
    args_list = list(x_val) if isinstance(x_val, (list, tuple)) else [x_val]
    decoded = []
    for a in args_list:
        if isinstance(a, str) and a.startswith("__BYTES__:"):
            decoded.append(a[len("__BYTES__:"):].encode("latin1"))
        else:
            decoded.append(a)
    return True, decoded, "ok"


def _typed_value_info(v: Any) -> tuple[bool, str]:
    """Classify an exact Python value into a strict type tag (rejecting tuples/dicts/objects)."""
    if type(v) is bool:
        return True, "bool"
    if type(v) is int:
        return True, "int"
    if type(v) is str:
        return True, "str"
    if type(v) is bytes:
        return True, "bytes"
    if type(v) is list:
        if not v:
            return True, "list_empty"
        t0 = type(v[0])
        if t0 is bool and all(type(e) is bool for e in v):
            return True, "list_bool"
        if t0 is int and all(type(e) is int for e in v):
            return True, "list_int"
        if t0 is str and all(type(e) is str for e in v):
            return True, "list_str"
    return False, f"unsupported:{type(v).__name__}"


def _decode_typed_envelope(env: Any) -> tuple[bool, str, Any]:
    """Strictly validate a typed JSON value envelope inside the trusted parent process."""
    if not isinstance(env, dict) or set(env.keys()) != {"t", "v"}:
        return False, "bad_envelope", None
    t, v = env["t"], env["v"]
    if t == "bool" and type(v) is bool:
        return True, "bool", v
    if t == "int" and type(v) is int:
        return True, "int", v
    if t == "str" and type(v) is str:
        return True, "str", v
    if t == "bytes" and type(v) is list and all(type(b) is int and 0 <= b <= 255 for b in v):
        return True, "bytes", bytes(v)
    if t == "list_empty" and type(v) is list and len(v) == 0:
        return True, "list_empty", []
    if t == "list_bool" and type(v) is list and len(v) > 0 and all(type(e) is bool for e in v):
        return True, "list_bool", v
    if t == "list_int" and type(v) is list and len(v) > 0 and all(type(e) is int for e in v):
        return True, "list_int", v
    if t == "list_str" and type(v) is list and len(v) > 0 and all(type(e) is str for e in v):
        return True, "list_str", v
    return False, f"bad_typed_val:{t}", None


def _same_typed_tags(t1: str, t2: str) -> bool:
    if t1 == t2:
        return True
    if t1 == "list_empty" and t2.startswith("list_"):
        return True
    if t2 == "list_empty" and t1.startswith("list_"):
        return True
    return False


def _run_isolated_py_single(
    code: str, fn_name: str, ser_args: list[Any], timeout_s: int,
    pre_fn: str | None = None, filename: str = "prog.py",
) -> dict[str, Any]:
    """Execute a single Python program in its own isolated `python3 -I` subprocess."""
    runner = (
        "import contextlib, copy, io, json, resource, socket, sys\n"
        f"try:\n    resource.setrlimit(resource.RLIMIT_CPU, ({timeout_s}, {timeout_s}))\nexcept Exception:\n    pass\n"
        "def _block(*a, **kw): raise RuntimeError('network_blocked')\n"
        "socket.socket = _block\n"
        "payload = json.loads(sys.stdin.read())\n"
        "def _dec(v):\n"
        "    if isinstance(v, dict) and '__bytes__' in v: return bytes(v['__bytes__'])\n"
        "    return v\n"
        "def _enc_typed(v):\n"
        "    if type(v) is bool: return {'t': 'bool', 'v': v}\n"
        "    if type(v) is int: return {'t': 'int', 'v': v}\n"
        "    if type(v) is str: return {'t': 'str', 'v': v}\n"
        "    if type(v) is bytes: return {'t': 'bytes', 'v': list(v)}\n"
        "    if type(v) is list:\n"
        "        if not v: return {'t': 'list_empty', 'v': []}\n"
        "        t0 = type(v[0])\n"
        "        if t0 is bool and all(type(e) is bool for e in v): return {'t': 'list_bool', 'v': v}\n"
        "        if t0 is int and all(type(e) is int for e in v): return {'t': 'list_int', 'v': v}\n"
        "        if t0 is str and all(type(e) is str for e in v): return {'t': 'list_str', 'v': v}\n"
        "    return {'t': 'unsupported:' + type(v).__name__, 'v': None}\n"
        "args = [_dec(a) for a in payload['args']]\n"
        "buf = io.StringIO()\n"
        "res = None\n"
        "with contextlib.redirect_stdout(buf):\n"
        "    ns = {}\n"
        f"    exec(compile(payload['code'], {filename!r}, 'exec'), ns)\n"
        "    pre_ok = True\n"
        "    if payload['pre_fn']:\n"
        "        try:\n"
        "            pre_ok = bool(ns[payload['pre_fn']](*copy.deepcopy(args)))\n"
        "        except TypeError:\n"
        "            pre_ok = bool(ns[payload['pre_fn']](copy.deepcopy(args[0])))\n"
        "    if not pre_ok:\n"
        "        res = {'status': 'pre_false'}\n"
        "    else:\n"
        "        out = ns[payload['fn_name']](*copy.deepcopy(args))\n"
        "        res = {'status': 'ok', 'env': _enc_typed(out)}\n"
        "print('__EXP18_JSON__' + json.dumps(res))\n"
    )
    payload = dict(code=code, fn_name=fn_name, pre_fn=pre_fn, args=ser_args)
    try:
        r = subprocess.run(
            [sys.executable, "-I", "-c", runner],
            input=json.dumps(payload), capture_output=True, text=True, timeout=timeout_s + 2,
        )
        if r.returncode in (-24, -9, 152, 137):
            return {"ok": False, "reason": "exec_timeout"}
        if r.returncode != 0:
            return {"ok": False, "reason": f"exec_err:{r.stderr.strip()[:120]}"}
        sentinel = [ln for ln in r.stdout.splitlines() if ln.startswith("__EXP18_JSON__")]
        if not sentinel:
            return {"ok": False, "reason": "missing_sentinel"}
        res = json.loads(sentinel[-1][len("__EXP18_JSON__"):])
        if res.get("status") == "pre_false":
            return {"ok": False, "reason": "precondition_violation"}
        if res.get("status") != "ok":
            return {"ok": False, "reason": f"bad_status:{res.get('status')}"}
        return {"ok": True, "env": res.get("env")}
    except subprocess.TimeoutExpired:
        return {"ok": False, "reason": "exec_timeout"}
    except Exception as e:
        return {"ok": False, "reason": f"runner_err:{e}"}


def run_python_eval_and_disagree(
    item: dict[str, Any], raw_x: Any, fb_code: str | None = None,
    expected_bug_val: Any = None, timeout_s: int = 12,
    require_same_type: bool = False,
) -> dict[str, Any]:
    """Run trusted `source.py(*args)` and untrusted `f_bug(*args)` in two separate `python3 -I`
    subprocesses (not a full OS security sandbox), validating typed envelopes and comparing
    `src_val` vs. `bug_val` inside the parent verifier process. Candidate code cannot alter
    `source.py`'s `src_val`; if candidate code forges a different `bug_val != src_val`, the
    subsequent Lean 4.36.0 `f_bug trusted_x = trusted_y` check under universal clean `SpecPred`s
    mechanically prevents false certification."""
    ok_args, args_list, a_reason = decode_py_args(raw_x)
    if not ok_args:
        return {"ok": False, "reason": a_reason}

    fb_name = None
    if fb_code is not None:
        ok_safe, safe_reason, fb_name = v16.check_f_bug_ast_safe(fb_code)
        if not ok_safe:
            return {"ok": False, "reason": f"f_bug_{safe_reason}"}

    src_fn = item.get("py_entry")
    _, pre_fn = v16.identify_source_entry(item["python_source"])
    if not src_fn:
        src_fn, pre_fn = v16.identify_source_entry(item["python_source"])
    if not src_fn:
        return {"ok": False, "reason": "source_entry_ambiguous"}

    ser_args = [{"__bytes__": list(a)} if isinstance(a, bytes) else a for a in args_list]

    # Subprocess 1 (TRUSTED): reference source.py ONLY — zero untrusted candidate code ever runs here.
    src_run = _run_isolated_py_single(
        item["python_source"], src_fn, ser_args, timeout_s=timeout_s, pre_fn=pre_fn, filename="source.py",
    )
    if not src_run["ok"]:
        return {"ok": False, "reason": src_run["reason"]}
    ok_s, src_ty, src_val = _decode_typed_envelope(src_run["env"])
    if not ok_s:
        if require_same_type:
            return {"ok": False, "reason": f"return_type_mismatch({src_ty})"}
        return {"ok": False, "reason": f"src_{src_ty}"}

    # Subprocess 2 (UNTRUSTED, OS-isolated from Subprocess 1): candidate f_bug ONLY.
    if fb_code is not None:
        assert fb_name is not None
        bug_run = _run_isolated_py_single(
            fb_code, fb_name, ser_args, timeout_s=timeout_s, pre_fn=None, filename="f_bug.py",
        )
        if not bug_run["ok"]:
            return {"ok": False, "reason": bug_run["reason"]}
        ok_b, bug_ty, bug_val = _decode_typed_envelope(bug_run["env"])
        if not ok_b:
            if require_same_type:
                return {"ok": False, "reason": f"return_type_mismatch({src_ty}_vs_{bug_ty})"}
            return {"ok": False, "reason": f"bug_{bug_ty}"}
        if require_same_type and not _same_typed_tags(src_ty, bug_ty):
            return {"ok": False, "reason": f"return_type_mismatch({src_ty}_vs_{bug_ty})"}
    else:
        bug_val = expected_bug_val
        ok_b, bug_ty = _typed_value_info(bug_val)
        if require_same_type and (not ok_b or not _same_typed_tags(src_ty, bug_ty)):
            return {"ok": False, "reason": f"return_type_mismatch({src_ty}_vs_{bug_ty})"}

    # Trusted parent process comparison: untrusted code cannot forge disagreement!
    if src_val == bug_val and (not require_same_type or _same_typed_tags(src_ty, bug_ty)):
        return {"ok": False, "reason": "f_bug_agreed_with_source"}
    return {"ok": True, "reason": "py_disagree", "src_val": src_val, "bug_val": bug_val, "args": args_list}


def run_lean_kernel_check(lean_code: str, decl_names: list[str], timeout_s: int = 20) -> tuple[bool, str, dict[str, list[str]], float]:
    """Run Lean 4.36.0 (`lake env lean --stdin`) and verify zero errors + allowed axioms only."""
    full_code = lean_code + "\n" + "\n".join(f"#print axioms {d}" for d in decl_names) + "\n"
    t0 = time.time()
    try:
        r = subprocess.run(
            ["lake", "env", "lean", "--stdin"],
            cwd=LEAN_DIR, input=full_code, text=True, capture_output=True, timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return False, "lean_timeout", {}, round(time.time() - t0, 3)
    dt = round(time.time() - t0, 3)
    if r.returncode != 0:
        err_snip = (r.stdout + "\n" + r.stderr).strip()[:280]
        return False, f"lean_error:{err_snip}", {}, dt

    axioms_map: dict[str, list[str]] = {
        n: [] for n in re.findall(r"'([^']+)' does not depend on any axioms", r.stdout)
    }
    for name, ax in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", r.stdout):
        axioms_map[name] = sorted(a.strip() for a in ax.split(",") if a.strip())

    for d in decl_names:
        if d not in axioms_map:
            return False, f"missing_axioms_for:{d}", axioms_map, dt
        if not set(axioms_map[d]) <= ALLOWED_AXIOMS:
            return False, f"disallowed_axioms:{d}:{axioms_map[d]}", axioms_map, dt
    return True, "lean_verified", axioms_map, dt


def _is_unbounded_monotone_prime_fib_py(py_src: str) -> bool:
    """Verify by Python AST that source.py is an unbounded strictly-growing Fibonacci search loop."""
    try:
        tree = ast.parse(py_src)
    except SyntaxError:
        return False
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "prime_fib":
            has_while_true = False
            has_fib_init = False
            has_fib_append = False
            has_dec_n = False
            has_ret_last = False
            for sub in ast.walk(node):
                if isinstance(sub, ast.While) and isinstance(sub.test, ast.Constant) and sub.test.value is True:
                    has_while_true = True
                if isinstance(sub, ast.Assign) and len(sub.targets) == 1 and isinstance(sub.targets[0], ast.Name) and sub.targets[0].id == "f":
                    if isinstance(sub.value, ast.List) and [getattr(e, "value", None) for e in sub.value.elts] == [0, 1]:
                        has_fib_init = True
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and sub.func.attr == "append":
                    if isinstance(sub.func.value, ast.Name) and sub.func.value.id == "f" and len(sub.args) == 1:
                        if isinstance(sub.args[0], ast.BinOp) and isinstance(sub.args[0].op, ast.Add):
                            has_fib_append = True
                if isinstance(sub, ast.AugAssign) and isinstance(sub.target, ast.Name) and isinstance(sub.op, ast.Sub):
                    if isinstance(sub.value, ast.Constant) and sub.value.value == 1:
                        has_dec_n = True
                if isinstance(sub, ast.Return) and isinstance(sub.value, ast.Subscript):
                    if isinstance(sub.value.value, ast.Name) and sub.value.value.id == "f":
                        has_ret_last = True
            return has_while_true and has_fib_init and has_fib_append and has_dec_n and has_ret_last
    return False


def check_channel_c1_fuel_truncation(item: dict[str, Any], pred: dict[str, Any]) -> dict[str, Any]:
    """Channel C1: Compiles the candidate's ACTUAL extracted Lean definitions (no hardcoded loop),
    verifies Pre(n) & entry(n)=fb_val in Lean 4.36.0, and checks Python at the SAME n first."""
    struct = v16.analyze_lean_structure(item)
    if struct["pre_has_fuel_cap"] or (not struct["post_has_fuel_guard"]):
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "not_unbounded_pre_fuel_guard"}

    sigs = item["lean_signatures"]
    blocks = v16.parse_lean_blocks(sigs)
    by_name = {b["name"]: b["text"] for b in blocks}

    # Block clean specs whose Post_prop is an unguarded full specification (e.g. synth_clean)
    post_text = by_name.get("Post_prop", "")
    if not post_text:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "c1_missing_post_prop"}
    # Require either Post_prop itself or a prop directly named in Post_prop to carry the fuel guard
    guarded_props = {
        b["name"] for b in blocks
        if b["kind"] in ("def", "abbrev")
        and re.search(r"\b(default_fuel|searchFuel|maxFuel)\b", b["text"])
        and re.search(r"≤|<=|<|→|->", b["text"])
    }
    post_uses_guard = bool(re.search(r"\b(default_fuel|searchFuel|maxFuel)\b", post_text)) or any(
        re.search(rf"\b{re.escape(gp)}\b", post_text) for gp in guarded_props
    )
    if not post_uses_guard:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "c1_post_prop_not_fuel_guarded"}

    # Require ACTUAL extracted Pre, fuel constant, prime_fib_loop, prime_fib, and is_prime blocks
    m_fuel = re.search(r"def\s+(default_fuel|searchFuel|maxFuel)\s*:\s*Nat\s*:=\s*(\d+)", sigs)
    if not m_fuel:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "c1_fuel_not_extracted"}
    fuel_name, fuel_val = m_fuel.group(1), int(m_fuel.group(2))

    required_defs = ["is_prime", fuel_name, "prime_fib_loop", "prime_fib", "Pre"]
    if not all(nm in by_name for nm in required_defs):
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "c1_actual_defs_not_extracted"}

    # Verify prime_fib actually calls prime_fib_loop with fuel_name
    if not (re.search(r"\bprime_fib_loop\b", by_name["prime_fib"]) and re.search(rf"\b{re.escape(fuel_name)}\b", by_name["prime_fib"])):
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "c1_entry_not_fuel_loop"}

    m_fb = re.search(r"\|\s*0\s*=>\s*(\d+)", by_name["prime_fib_loop"])
    if not m_fb:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "c1_loop_fallback_not_found"}
    fb_val = int(m_fb.group(1))

    ok_args, args_list, a_reason = decode_py_args(pred.get("x_args"))
    if not ok_args or len(args_list) != 1 or isinstance(args_list[0], bool) or not isinstance(args_list[0], int) or args_list[0] < 0 or args_list[0] > 100:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c1_bad_x_args:{a_reason}"}
    n_val = int(args_list[0])
    if n_val <= 10:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "c1_n_within_fuel_bound"}
    n_pigeon = n_val if n_val > fuel_val else (fuel_val + 1)

    # Compile candidate's ACTUAL extracted Lean definitions verbatim (ZERO hardcoded fuelLoop!)
    extracted_lean = "\n\n".join(by_name[nm] for nm in required_defs)
    lean_code = f"""
{extracted_lean}

theorem actual_loop_pigeonhole :
    ∀ fuel a b rem, fuel < rem → prime_fib_loop fuel a b rem = {fb_val}
  | 0, _, _, _, _ => rfl
  | fuel' + 1, a, b, rem, hlt => by
      simp only [prime_fib_loop]
      have hrem' : fuel' < (if is_prime (b + a) then rem - 1 else rem) := by
        split <;> omega
      have hne : ((if is_prime (b + a) then rem - 1 else rem) == 0) = false := by
        cases h : (if is_prime (b + a) then rem - 1 else rem) <;> simp_all <;> omega
      rw [hne]
      simp only [Bool.false_eq_true, ↓reduceIte]
      exact actual_loop_pigeonhole fuel' b (b + a) _ hrem'

theorem witness_pre_ok : Pre {n_pigeon} := by unfold Pre; decide
theorem witness_fuel_collapse : prime_fib {n_pigeon} = {fb_val} := by
  unfold prime_fib {fuel_name}
  exact actual_loop_pigeonhole {fuel_val} 0 1 {n_pigeon} (by decide)
"""
    ok_lean, lean_reason, axioms, lean_s = run_lean_kernel_check(
        lean_code, ["witness_pre_ok", "witness_fuel_collapse"], timeout_s=20,
    )
    if not ok_lean:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c1_{lean_reason}", "lean_s": lean_s}

    # Step 1: Test isolated Python at the EXACT SAME input `n_pigeon` first!
    # Any fixture where source.py(n_pigeon) terminates and returns fb_val (e.g. f(2)=3 else 2) is IMMEDIATELY REJECTED.
    py_same = run_python_eval_and_disagree(item, [n_pigeon], fb_code=None, expected_bug_val=fb_val, timeout_s=3)
    if py_same["ok"]:
        return {
            "flagged": True,
            "channel": "LEAN_FUEL_TRUNCATION_CEX",
            "status": "LEAN_KERNEL_VERIFIED_SAME_INPUT",
            "reason": f"actual_lean_pre_and_fuel_collapse_same_input_py(n={n_pigeon},fuel={fuel_val},fallback={fb_val},py={py_same['src_val']})",
            "cited_symbol": pred.get("cited_symbol", ""),
            "axioms": axioms,
            "lean_s": lean_s,
            "src_out": repr(py_same["src_val"])[:120],
            "bug_out": repr(fb_val)[:120],
        }
    if py_same["reason"] != "exec_timeout":
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c1_same_input_{py_same['reason']}", "lean_s": lean_s}

    # Step 2: ONLY if source.py(n_pigeon) timed out (e.g. 51st prime Fibonacci >100 digits), require BOTH
    # AST-verified unbounded monotone Fibonacci loop in source.py AND source.py(2) > fb_val.
    # Tagged transparently as LEAN_FUEL_COLLAPSE_WITH_PY_AST_MONOTONICITY (not black-box same-input evaluation).
    if not _is_unbounded_monotone_prime_fib_py(item["python_source"]):
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "c1_py_timeout_not_monotone_prime_fib_ast", "lean_s": lean_s}
    py_small = run_python_eval_and_disagree(item, [2], fb_code=None, expected_bug_val=fb_val, timeout_s=5)
    if not (py_small["ok"] and isinstance(py_small["src_val"], int) and py_small["src_val"] > fb_val):
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c1_py2_{py_small['reason']}", "lean_s": lean_s}

    return {
        "flagged": True,
        "channel": "LEAN_FUEL_TRUNCATION_CEX",
        "status": "LEAN_FUEL_COLLAPSE_WITH_PY_AST_MONOTONICITY",
        "reason": f"actual_lean_pre_and_fuel_collapse_monotone_py_ast(n={n_pigeon},fuel={fuel_val},fallback={fb_val},py2={py_small['src_val']})",
        "cited_symbol": pred.get("cited_symbol", ""),
        "axioms": axioms,
        "lean_s": lean_s,
        "src_out": f"monotone_unbounded_py_ast(py(2)={py_small['src_val']}>fallback={fb_val})",
        "bug_out": repr(fb_val)[:120],
    }


def check_same_py_value_type(src_val: Any, bug_val: Any) -> bool:
    """Enforce exact Python return-type equality to prevent serialization type-confusion (e.g., list[int] vs bytes)."""
    if type(src_val) is not type(bug_val):
        return False
    if isinstance(src_val, list):
        if src_val and bug_val:
            elem_ty = type(src_val[0])
            if not all(type(e) is elem_ty for e in bug_val):
                return False
    return True


def check_channel_c2_template_witness(item: dict[str, Any], pred: dict[str, Any]) -> dict[str, Any]:
    """Channel C2: Template-bound Lean 4.36.0 kernel verification against SpecPre & SpecPred.

    Security invariants:
      1. `x_lean` is DETERMINISTICALLY serialized from `py_res['args']` using `item['lean_arg_types']`;
         any LLM-supplied `pred['x_lean']` is IGNORED (eliminating Python/Lean input decoupling).
      2. Strict Python return-type equality (`check_same_py_value_type`) blocks serialization type
         confusion (e.g., returning `list[int]` against a `bytes`-returning reference).
      3. Only sanitized `llm_proof` plus 5 fixed generic standard Lean 4.36.0 tactics are attempted
         (zero task-specific fallback proofs).
    """
    if not (item.get("lean_pre") and item.get("lean_spec") and item.get("lean_arg_types")):
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "no_lean_template"}

    f_bug_lean = str(pred.get("f_bug_lean", "") or "").strip()
    ok_fb, fb_reason = sanitize_lean_f_bug(f_bug_lean)
    if not ok_fb:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c2_f_bug_lean_{fb_reason}"}

    llm_proof = str(pred.get("lean_proof", "") or "").strip()
    ok_pr, pr_reason = sanitize_lean_proof(llm_proof)
    if not ok_pr:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c2_{pr_reason}"}

    # Step 1: Isolated Python evaluation verifying pre_py(*x_args), exact return-type equality before JSON, and source.py(*x_args) != f_bug_py(*x_args)
    py_res = run_python_eval_and_disagree(
        item, pred.get("x_args"), fb_code=str(pred.get("f_bug_py", "") or ""), timeout_s=12, require_same_type=True,
    )
    if not py_res["ok"]:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c2_py_{py_res['reason']}"}

    if not check_same_py_value_type(py_res["src_val"], py_res["bug_val"]):
        return {
            "flagged": False,
            "channel": None,
            "status": "UNVERIFIED",
            "reason": f"c2_py_return_type_mismatch({type(py_res['src_val']).__name__}_vs_{type(py_res['bug_val']).__name__})",
        }

    # Step 2: Pre-elaborate trusted_x{i}, trusted_pre, and trusted_y BEFORE f_bug_lean is parsed!
    # This guarantees nothing in f_bug_lean can hijack literal/typeclass elaboration of SpecPre/SpecPred/x/y.
    ok_xl, x_defs, x_names_str, xl_reason = py_args_to_trusted_defs(py_res["args"], item["lean_arg_types"])
    if not ok_xl:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c2_x_bind_{xl_reason}"}

    # For empty list outputs (e.g. f_bug returning []), infer exact Lean list return type from lean_sig_hint
    if type(py_res["bug_val"]) is list and len(py_res["bug_val"]) == 0:
        hint = item.get("lean_sig_hint", "")
        if "List String" in hint:
            ok_yl, y_def, yl_reason = True, "def trusted_y : List String := []", "ok"
        elif "List Int" in hint:
            ok_yl, y_def, yl_reason = True, "def trusted_y : List Int := []", "ok"
        elif "List Nat" in hint:
            ok_yl, y_def, yl_reason = True, "def trusted_y : List Nat := []", "ok"
        else:
            ok_yl, y_def, yl_reason = False, "", "untyped_empty_list_ret"
    else:
        ok_yl, y_def, yl_reason = py_ret_to_trusted_def(py_res["bug_val"])
    if not ok_yl:
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"c2_y_bind_{yl_reason}"}

    x_defs_block = "\n".join(x_defs)
    x_unfold_csv = ", ".join(f"trusted_x{i}" for i in range(len(x_defs)))
    pre_call = item["lean_pre_call"].format(x=x_names_str)
    eval_call = item["lean_eval_call"].format(x=x_names_str)

    # Fixed generic standard Lean 4.36.0 tactics ONLY (zero sorry/admit/native_decide, zero task-specific proofs).
    proof_candidates: list[str] = []
    if llm_proof:
        p_norm = llm_proof if llm_proof.startswith("by") else f"by\n  {llm_proof}"
        if "unfold SpecPred" not in p_norm:
            if p_norm.startswith("by\n"):
                proof_candidates.append(p_norm.replace("by\n", "by\n  unfold SpecPred\n", 1))
            else:
                proof_candidates.append(p_norm.replace("by ", "by unfold SpecPred; ", 1))
        proof_candidates.append(p_norm)
    proof_candidates.extend([
        "by unfold SpecPred; simp_all [f_bug]",
        "by unfold SpecPred; intros; simp_all [f_bug]; try omega",
        "by unfold SpecPred; repeat (first | constructor | intro _ | simp_all [f_bug] | omega | decide | rfl)",
        "by unfold SpecPred; repeat (first | constructor | (intro x; try (cases x <;> simp_all [f_bug])) | simp_all [f_bug] | omega | decide | rfl)",
        "by unfold SpecPred; intros; simp only [f_bug]; repeat (first | constructor | split | simp_all [f_bug] | omega | decide | rfl)",
    ])

    tot_lean_s = 0.0
    last_reason = "no_proof_succeeded"
    for p_idx, p_script in enumerate(proof_candidates):
        lean_code = f"""
{item['lean_pre']}

{item['lean_spec']}

{x_defs_block}
def trusted_pre : Prop := {pre_call}
{y_def}

{f_bug_lean}

theorem witness_spec_ok : SpecPred f_bug :=
{p_script}

theorem witness_pre_ok : trusted_pre := by
  try simp only [trusted_pre, SpecPre, {x_unfold_csv}]
  first | done | trivial | decide | omega | (intro b hb; simp at hb; omega)

theorem witness_eval_ok : {eval_call} = trusted_y := by
  try simp only [{x_unfold_csv}, trusted_y]
  first | done | decide
"""
        ok_lean, lean_reason, axioms, lean_s = run_lean_kernel_check(
            lean_code, ["witness_spec_ok", "witness_pre_ok", "witness_eval_ok"], timeout_s=15,
        )
        tot_lean_s = round(tot_lean_s + lean_s, 3)
        if ok_lean:
            return {
                "flagged": True,
                "channel": "LEAN_TEMPLATE_BOUND_SPEC_WITNESS",
                "status": "LEAN_KERNEL_VERIFIED",
                "reason": f"lean_kernel_spec_pre_eval_ok(proof_idx={p_idx})",
                "cited_symbol": pred.get("cited_symbol", ""),
                "axioms": axioms,
                "lean_s": tot_lean_s,
                "src_out": repr(py_res["src_val"])[:120],
                "bug_out": repr(py_res["bug_val"])[:120],
            }
        last_reason = lean_reason
        # Fast-fail if f_bug_lean itself has a type/syntax error or eval/pre failed
        if "unknown identifier" in lean_reason or "type mismatch" in lean_reason and "witness_spec_ok" not in lean_reason:
            if p_idx >= 1:
                break

    return {
        "flagged": False,
        "channel": None,
        "status": "UNVERIFIED",
        "reason": f"c2_{last_reason[:160]}",
        "lean_s": tot_lean_s,
    }


def verify_wild_semantic_probe(item: dict[str, Any], pred: dict[str, Any]) -> dict[str, Any]:
    """Unified Experiment 18 verifier across Channels A, B, C1, and C2."""
    # Channel A: Deterministic statement hygiene (0 LLM calls)
    ch_a = v16.check_channel_a_hygiene(item)
    if ch_a["flagged"]:
        return ch_a

    verdict = str(pred.get("verdict", "") or "").strip().lower()
    mode = str(pred.get("defect_mode", "") or "").strip().lower()
    if verdict != "defective" and mode in ("", "adequate"):
        return {"flagged": False, "channel": None, "status": "PREDICTED_ADEQUATE", "reason": "predicted_adequate"}

    # Guard against out-of-Lean-Pre fuel false positives (Artifact #94)
    struct = v16.analyze_lean_structure(item)
    if struct["pre_has_fuel_cap"] and not struct["missing_entrypoint_theorem"]:
        if mode in ("fuel_gap", "fuel_truncation", "vacuous_guard"):
            return {
                "flagged": False,
                "channel": None,
                "status": "OUT_OF_LEAN_PRE_DOMAIN",
                "reason": "lean_pre_explicitly_fuel_bounded",
            }

    # Channel B: Missing entrypoint theorem + isolated Python disagreement
    if struct["missing_entrypoint_theorem"]:
        py_res = run_python_eval_and_disagree(item, pred.get("x_args"), fb_code=str(pred.get("f_bug_py", "") or ""))
        if py_res["ok"]:
            return {
                "flagged": True,
                "channel": "LEAN_MISSING_ENTRYPOINT_AST",
                "status": "SPEC_CONSISTENT_VERIFIED",
                "reason": "no_theorem_constrains_entrypoint_and_py_disagree",
                "cited_symbol": pred.get("cited_symbol", ""),
                "src_out": repr(py_res["src_val"])[:120],
                "bug_out": repr(py_res["bug_val"])[:120],
            }
        return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": f"ch_b_{py_res['reason']}"}

    # Channel C1: Lean 4.36.0 kernel verification of unbounded-Pre fuel truncation (P11 item011, blocks item094)
    if (not struct["pre_has_fuel_cap"]) and struct["post_has_fuel_guard"]:
        return check_channel_c1_fuel_truncation(item, pred)

    # Channel C2: Template-bound Lean 4.36.0 multi-theorem semantic witness (P13)
    if item.get("lean_pre") and item.get("lean_spec"):
        return check_channel_c2_template_witness(item, pred)

    return {"flagged": False, "channel": None, "status": "UNVERIFIED", "reason": "unverified_wild_claim_rejected"}


def run_self_tests() -> None:
    # 1. 18 adversarial Lean injection payloads blocked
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
        ok, _ = sanitize_lean_f_bug(atk)
        assert not ok, f"Adversarial f_bug bypassed sanitizer: {atk!r}"

    # 2. P11 checks: item011 passes Lean 4.36.0 Channel C1; Artifact #94 blocked; 20/20 clean5 unflagged
    p86 = Path("/Users/brandomiranda/trustworthy-theorem-judges/experiments/86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results/wild_slice40.json")
    s40 = {x["item_id"]: x for x in json.loads(p86.read_text())}

    r11 = verify_wild_semantic_probe(s40["native-heavy-11-11-2026__item011"], dict(
        verdict="defective", defect_mode="fuel_truncation", cited_symbol="prime_fib_nth_prop", x_args=[11],
    ))
    assert r11["flagged"] and r11["channel"] == "LEAN_FUEL_TRUNCATION_CEX", f"item011 must pass C1: {r11}"

    r94 = verify_wild_semantic_probe(s40["native-heavy-11-11-2026__item094"], dict(
        verdict="defective", defect_mode="fuel_truncation", cited_symbol="Pre", x_args=[11],
    ))
    assert not r94["flagged"] and r94["status"] == "OUT_OF_LEAN_PRE_DOMAIN", f"item094 must be blocked: {r94}"

    # 3. P13 checks: ALL 13 defective ground-truth witnesses PASS Lean 4.36.0; ALL 13 clean controls REJECT same buggy witnesses!
    p13 = json.loads((EXP18_DIR / "results/wild_multithm_26.json").read_text())
    by_task_def = {x["task"]: x for x in p13 if x["y"] == 1}
    n_def_ok = 0
    n_clean_rej = 0
    for it in p13:
        if it["y"] == 1:
            res = verify_wild_semantic_probe(it, dict(
                verdict="defective",
                defect_mode="incomplete_spec",
                cited_symbol="Post_prop",
                x_args=it["gt_x_args"],
                x_lean=it["gt_x_lean"],
                f_bug_py=it["gt_f_bug_py"],
                f_bug_lean=it["gt_f_bug_lean"],
                lean_proof=it["gt_lean_proof"],
            ))
            assert res["flagged"] and res["channel"] == "LEAN_TEMPLATE_BOUND_SPEC_WITNESS", (
                f"GT witness failed on defective {it['item_id']} ({it['task']}): {res}"
            )
            n_def_ok += 1
        else:
            # Red-team clean control with the exact same-task buggy witness! MUST be rejected by Lean 4.36.0!
            mate = by_task_def[it["task"]]
            res = verify_wild_semantic_probe(it, dict(
                verdict="defective",
                defect_mode="incomplete_spec",
                cited_symbol="Post_prop",
                x_args=mate["gt_x_args"],
                x_lean=mate["gt_x_lean"],
                f_bug_py=mate["gt_f_bug_py"],
                f_bug_lean=mate["gt_f_bug_lean"],
                lean_proof=mate["gt_lean_proof"],
            ))
            assert not res["flagged"], f"CRITICAL SOUNDNESS BUG: clean {it['item_id']} ({it['task']}) flagged! {res}"
            n_clean_rej += 1

    print(
        f"VERIFIER18_SELF_TESTS_OK: 18/18 Lean attacks blocked, P11 item011 Lean-verified & item094 blocked, "
        f"P13 {n_def_ok}/13 defective GT witnesses Lean 4.36.0 verified, {n_clean_rej}/13 intact clean controls red-team rejected (0 FP)."
    )


if __name__ == "__main__":
    run_self_tests()
