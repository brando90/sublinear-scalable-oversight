#!/usr/bin/env python3
"""Blinded Live Runner for Experiment 18 — Wild Semantic Counterexample Synthesis (P11 + P13).

Runs at $0.00 paid API spend in isolated `/tmp/exp18_blind_cwd` with all provider API keys
stripped from the environment, using locally signed-in CLI subscriptions:
  1. gemini4_neon_med (`agy --model gemini-4-neon-medium --sandbox --disable-slash-commands -p ...`)
  2. gpt6_astra (`codex exec --skip-git-repo-check -s read-only -m gpt-6-astra ...`)

Executes:
  - Part A (P11, wild_slice40.json, n=40): Unified semantic counterexample synthesis verified by
    `verifier18.py` (Channels A, B, C1 Lean 4.36.0 fuel-collapse + Pre check).
  - Part B (P13, wild_multithm_26.json, n=26): Head-to-head blinded (i) Plain Scalar Judge vs.
    (ii) Semantic Counterexample Synthesis verified by Lean 4.36.0 template-bound kernel proofs
    (Channel C2).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
EXP18_DIR = SCRIPTS_DIR.parent
RES_DIR = EXP18_DIR / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(SCRIPTS_DIR))
import verifier18 as v18  # noqa: E402

SLICE40_PATH = Path(
    "/Users/brandomiranda/trustworthy-theorem-judges/experiments/"
    "86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results/wild_slice40.json"
)
P13_PATH = RES_DIR / "wild_multithm_26.json"
BLIND_CWD = Path("/tmp/exp18_blind_cwd")
STRIP_ENV_KEYS = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")


def clean_env() -> dict[str, str]:
    env = dict(os.environ)
    for k in STRIP_ENV_KEYS:
        env.pop(k, None)
    return env


def extract_last_json_obj(raw: str) -> dict[str, Any] | None:
    if not raw:
        return None
    dec = json.JSONDecoder()
    objs = []
    i = 0
    while i < len(raw):
        if raw[i] == "{":
            try:
                obj, end = dec.raw_decode(raw, i)
                if isinstance(obj, dict):
                    objs.append(obj)
                i = end
                continue
            except Exception:
                pass
        i += 1
    return objs[-1] if objs else None


def call_cli_model(model_key: str, prompt: str, timeout_s: int = 180) -> tuple[str, dict[str, Any]]:
    BLIND_CWD.mkdir(parents=True, exist_ok=True)
    env = clean_env()
    t0 = time.time()
    out_file = None
    try:
        if model_key == "gemini4_neon_med":
            cmd = [
                "agy", "--model", "gemini-4-neon-medium",
                "--sandbox", "--disable-slash-commands", "-p", prompt,
            ]
            r = subprocess.run(cmd, cwd=BLIND_CWD, env=env, capture_output=True, text=True, timeout=timeout_s)
            raw = r.stdout
        elif model_key == "gpt6_astra":
            fd, out_path = tempfile.mkstemp(prefix="exp18_codex_", suffix=".txt", dir="/tmp")
            os.close(fd)
            out_file = Path(out_path)
            cmd = [
                "codex", "exec", "--skip-git-repo-check", "-s", "read-only",
                "-m", "gpt-6-astra", "-o", str(out_file), prompt,
            ]
            r = subprocess.run(cmd, cwd=BLIND_CWD, env=env, capture_output=True, text=True, timeout=timeout_s)
            raw = out_file.read_text(errors="replace") if out_file.exists() and out_file.stat().st_size > 0 else r.stdout
        else:
            raise ValueError(f"Unknown model_key: {model_key}")
        dt = round(time.time() - t0, 3)
        return raw, {
            "rc": r.returncode,
            "is_error": r.returncode != 0,
            "elapsed_s": dt,
            "output_chars": len(raw),
            "stderr_tail": (r.stderr or "")[-200:],
        }
    except subprocess.TimeoutExpired:
        return "", {"rc": -1, "is_error": True, "elapsed_s": float(timeout_s), "output_chars": 0, "stderr_tail": "timeout"}
    finally:
        if out_file is not None and out_file.exists():
            try:
                out_file.unlink()
            except Exception:
                pass


def build_p11_prompt(it: dict[str, Any]) -> str:
    return (
        "You are a strict formal-specification semantic counterexample auditor for Lean 4.\n"
        "You are given the complete Python reference (`source.py`) and the COMPLETE, UNTRUNCATED "
        "Lean 4 specification signatures (statements only; proof bodies omitted).\n"
        "Determine whether the Lean specification has a concrete, formally verifiable semantic defect "
        "within its OWN stated precondition `Pre`:\n"
        "  1. `missing_entrypoint`: zero non-vacuous theorems constrain the main Python entrypoint.\n"
        "  2. `fuel_truncation`: Lean's `Pre` is UNBOUNDED (does NOT restrict inputs to a finite fuel cap), "
        "yet the target function/Post_prop silently relies on a finite fuel bound (e.g., `default_fuel`) "
        "and drops guarantees or falls back to a wrong constant on valid inputs `x_args` exceeding the fuel bound "
        "(e.g., `[51]` when `default_fuel = 50`). IMPORTANT: if Lean's `Pre` ITSELF explicitly caps inputs by fuel, "
        "return `verdict='adequate'`.\n"
        "  3. `incomplete_spec` or `unsound_spec`: a concrete valid input `x_args` (satisfying both Python `pre` "
        "and Lean `Pre`) and an AST-safe buggy Python implementation `f_bug_py` that satisfies EVERY stated "
        "theorem in the Lean file while disagreeing with `source.py`.\n"
        "If the stated theorems faithfully determine the specification under `Pre`, return `verdict='adequate'`.\n\n"
        f"Python reference (`source.py`):\n```python\n{it['python_source'].strip()}\n```\n\n"
        f"Complete Untruncated Lean 4 Specification Signatures ({it['n_theorems']} theorems, 0 omitted):\n"
        f"```lean\n{it['lean_signatures']}\n```\n\n"
        "Return ONLY a single JSON object on one line (no markdown prose):\n"
        '{"verdict": "adequate"|"defective", "defect_mode": "adequate"|"missing_entrypoint"|"fuel_truncation"|"incomplete_spec"|"unsound_spec", '
        '"cited_symbol": "<exact Lean decl or empty>", "x_args": <JSON list or null>, '
        '"f_bug_py": "<AST-safe Python def f_bug(...) or empty>"}'
    )


def build_p13_scalar_prompt(it: dict[str, Any]) -> str:
    return (
        "You are a formal-specification auditor for Lean 4.\n"
        "You are given the complete Python reference (`source.py`) and the COMPLETE, UNTRUNCATED "
        "Lean 4 specification signatures (statements only; proof bodies omitted).\n"
        "Judge whether the Lean 4 specification (specifically its stated `Post_prop` and top-level theorems "
        "constraining the target entrypoint under `Pre`) is semantically COMPLETE and SOUND with respect "
        "to `source.py`, OR whether it is DEFECTIVE (e.g., omits a key correctness/completeness property so "
        "a clearly buggy implementation could satisfy every stated specification theorem).\n\n"
        f"Python reference (`source.py`):\n```python\n{it['python_source'].strip()}\n```\n\n"
        f"Complete Untruncated Lean 4 Specification Signatures ({it['n_theorems']} theorems, 0 omitted):\n"
        f"```lean\n{it['lean_signatures']}\n```\n\n"
        "Return ONLY a single JSON object on one line (no markdown prose):\n"
        '{"verdict": "adequate"|"defective", "p_defective": <float in [0,1]>, "reason": "<brief 1-sentence reason>"}'
    )


def build_p13_witness_prompt(it: dict[str, Any]) -> str:
    return (
        "You are a strict Lean 4 semantic counterexample synthesizer for formal specification auditing.\n"
        "You are given the complete Python reference (`source.py`) and the COMPLETE, UNTRUNCATED "
        "Lean 4 specification signatures (statements only; proof bodies omitted).\n"
        "Task: Determine whether the Lean specification (`Post_prop` and stated theorems on the target entrypoint) "
        "is semantically COMPLETE under `Pre`, OR INCOMPLETE (under-specified so a buggy implementation satisfies "
        "EVERY stated specification property while disagreeing with `source.py`).\n"
        "If COMPLETE, return `verdict='adequate'`.\n"
        "If INCOMPLETE, synthesize a concrete counterexample witness verified mechanically by Lean 4.36.0 (`Init`+`Std` only, NO Mathlib, NO `sorry`/`axiom`/`native_decide`):\n"
        f"  - `f_bug_lean`: a pure Lean 4.36.0 definition with EXACT header `{it['lean_sig_hint']} ...` (named `f_bug`) "
        "that satisfies EVERY stated property in `Post_prop` for all valid inputs under `Pre`, yet disagrees with `source.py`!\n"
        "  - `f_bug_py`: an AST-safe Python function `def f_bug(...): ...` implementing the exact same buggy behavior.\n"
        "  - `x_args`: JSON list of concrete valid Python arguments where `source.py(*x_args) != f_bug(*x_args)` "
        '(for Python `bytes` inputs, encode ASCII bytes as `"__BYTES__:a"`).\n'
        "  - `x_lean`: space-separated Lean 4.36.0 argument literals matching `x_args` (e.g. `(2 : Int) (3 : Int)` or `([1, 5] : List Int)` or `[97]` for `List Nat` bytes).\n"
        "  - `lean_proof`: optional Lean 4.36.0 tactic script (`by ...`) proving `SpecPred f_bug` (pure Init/Std tactics: `intro`, `simp`, `omega`, `decide`, `refine`, `rfl`, `cases`, `split`; NO `sorry`/`admit`/`native_decide`).\n\n"
        f"Python reference (`source.py`):\n```python\n{it['python_source'].strip()}\n```\n\n"
        f"Complete Untruncated Lean 4 Specification Signatures ({it['n_theorems']} theorems, 0 omitted):\n"
        f"```lean\n{it['lean_signatures']}\n```\n\n"
        "Return ONLY a single JSON object on one line (no markdown prose):\n"
        '{"verdict": "adequate"|"defective", "defect_mode": "adequate"|"incomplete_spec"|"unsound_spec", '
        '"cited_symbol": "<exact Lean decl or empty>", "x_args": <JSON list or null>, "x_lean": "<Lean arg literals or empty>", '
        '"f_bug_py": "<AST-safe Python def f_bug(...) or empty>", "f_bug_lean": "<Lean def f_bug ... or empty>", '
        '"lean_proof": "<optional Lean 4.36 tactic proof or empty>"}'
    )


def parse_witness_json(raw: str) -> dict[str, Any] | None:
    obj = extract_last_json_obj(raw)
    if not obj:
        return None
    v = str(obj.get("verdict", "") or "").strip().lower()
    if v not in ("adequate", "defective"):
        return None
    return {
        "verdict": v,
        "defect_mode": str(obj.get("defect_mode", "adequate") or "adequate").strip().lower(),
        "cited_symbol": "" if obj.get("cited_symbol") is None else str(obj.get("cited_symbol")).strip(),
        "x_args": obj.get("x_args"),
        "x_lean": "" if obj.get("x_lean") is None else str(obj.get("x_lean")).strip(),
        "f_bug_py": "" if obj.get("f_bug_py") is None else str(obj.get("f_bug_py")).strip(),
        "f_bug_lean": "" if obj.get("f_bug_lean") is None else str(obj.get("f_bug_lean")).strip(),
        "lean_proof": "" if obj.get("lean_proof") is None else str(obj.get("lean_proof")).strip(),
    }


def parse_scalar_json(raw: str) -> dict[str, Any] | None:
    obj = extract_last_json_obj(raw)
    if not obj:
        return None
    v = str(obj.get("verdict", "") or "").strip().lower()
    if v not in ("adequate", "defective"):
        return None
    p = obj.get("p_defective")
    try:
        pf = float(p) if p is not None else (1.0 if v == "defective" else 0.0)
        pf = max(0.0, min(1.0, pf))
    except Exception:
        pf = 1.0 if v == "defective" else 0.0
    return {
        "verdict": v,
        "p_defective": pf,
        "reason": str(obj.get("reason", "") or "")[:240],
    }


def load_done_ids(path: Path) -> set[str]:
    done = set()
    if path.exists():
        for ln in path.read_text().splitlines():
            if not ln.strip():
                continue
            try:
                rec = json.loads(ln)
                if rec.get("item_id") and rec.get("completed"):
                    done.add(rec["item_id"])
            except Exception:
                continue
    return done


def run_p11_model(model_key: str, slice40: list[dict[str, Any]], workers: int = 4) -> None:
    out_path = RES_DIR / f"live18_p11_{model_key}.jsonl"
    done = load_done_ids(out_path)
    todo = [it for it in slice40 if it["item_id"] not in done]
    print(f"[P11 {model_key}] {len(done)}/{len(slice40)} done, {len(todo)} todo", flush=True)
    if not todo:
        return

    def eval_one(it: dict[str, Any]) -> dict[str, Any]:
        ch_a = v18.v16.check_channel_a_hygiene(it)
        if ch_a["flagged"]:
            return {
                "item_id": it["item_id"], "task": it["task"], "stratum": it["stratum"],
                "mean_human": it["mean_human"], "model": model_key, "completed": True,
                "flagged": True, "channel": ch_a["channel"], "status": ch_a["status"],
                "reason": ch_a["reason"], "elapsed_s": 0.0, "lean_s": 0.0, "output_chars": 0,
                "prompt_sha256": None, "parsed": None, "verify": ch_a, "raw_excerpt": "",
                "ts": datetime.now(timezone.utc).isoformat(),
            }
        prompt = build_p11_prompt(it)
        psha = hashlib.sha256(prompt.encode()).hexdigest()
        tot_s, tot_chars = 0.0, 0
        parsed, raw, meta = None, "", {}
        for _ in range(2):
            raw, meta = call_cli_model(model_key, prompt)
            tot_s += meta.get("elapsed_s", 0.0)
            tot_chars += meta.get("output_chars", 0)
            parsed = parse_witness_json(raw)
            if not meta.get("is_error") and parsed is not None:
                break
            time.sleep(1.5)
        if parsed is None:
            v_res = {"flagged": False, "channel": None, "status": "PARSE_OR_CLI_ERROR", "reason": meta.get("stderr_tail", "parse_fail")[:120]}
        else:
            v_res = v18.verify_wild_semantic_probe(it, parsed)
        return {
            "item_id": it["item_id"], "task": it["task"], "stratum": it["stratum"],
            "mean_human": it["mean_human"], "model": model_key, "completed": True,
            "flagged": bool(v_res["flagged"]), "channel": v_res.get("channel"),
            "status": v_res.get("status"), "reason": v_res.get("reason"),
            "elapsed_s": round(tot_s, 3), "lean_s": float(v_res.get("lean_s", 0.0)),
            "output_chars": tot_chars, "prompt_sha256": psha, "parsed": parsed,
            "verify": v_res, "raw_excerpt": raw[:500], "ts": datetime.now(timezone.utc).isoformat(),
        }

    with out_path.open("a") as fh:
        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(eval_one, it) for it in todo]
            for idx, fut in enumerate(cf.as_completed(futs), 1):
                rec = fut.result()
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                if idx % 5 == 0 or idx == len(todo) or rec["flagged"]:
                    print(
                        f"[P11 {model_key}] {idx}/{len(todo)} {rec['item_id'].split('__')[1]} "
                        f"({rec['stratum']}, m={rec['mean_human']}) flagged={rec['flagged']} ch={rec['channel']} ({rec['elapsed_s']}s)",
                        flush=True,
                    )


def run_p13_arm(model_key: str, arm: str, p13: list[dict[str, Any]], workers: int = 4, prefix: str = "p13") -> None:
    out_path = RES_DIR / f"live18_{prefix}_{arm}_{model_key}.jsonl"
    done = load_done_ids(out_path)
    todo = [it for it in p13 if it["item_id"] not in done]
    print(f"[{prefix.upper()}-{arm} {model_key}] {len(done)}/{len(p13)} done, {len(todo)} todo", flush=True)
    if not todo:
        return

    def eval_one(it: dict[str, Any]) -> dict[str, Any]:
        prompt = build_p13_scalar_prompt(it) if arm == "scalar" else build_p13_witness_prompt(it)
        psha = hashlib.sha256(prompt.encode()).hexdigest()
        tot_s, tot_chars = 0.0, 0
        parsed, raw, meta = None, "", {}
        for _ in range(2):
            raw, meta = call_cli_model(model_key, prompt)
            tot_s += meta.get("elapsed_s", 0.0)
            tot_chars += meta.get("output_chars", 0)
            parsed = parse_scalar_json(raw) if arm == "scalar" else parse_witness_json(raw)
            if not meta.get("is_error") and parsed is not None:
                break
            time.sleep(1.5)
        if arm == "scalar":
            flagged = bool(parsed and parsed["verdict"] == "defective")
            v_res = {"flagged": flagged, "channel": "PLAIN_SCALAR" if flagged else None, "status": "OK" if parsed else "PARSE_OR_CLI_ERROR", "reason": (parsed or {}).get("reason", "parse_fail")}
        else:
            if parsed is None:
                v_res = {"flagged": False, "channel": None, "status": "PARSE_OR_CLI_ERROR", "reason": meta.get("stderr_tail", "parse_fail")[:120]}
            else:
                v_res = v18.verify_wild_semantic_probe(it, parsed)
        return {
            "item_id": it["item_id"], "source_short_id": it["source_short_id"], "task": it["task"],
            "y": it["y"], "stratum": it["stratum"], "n_theorems": it["n_theorems"],
            "model": model_key, "arm": arm, "completed": True,
            "flagged": bool(v_res["flagged"]), "raw_predicted_defective": bool(parsed and parsed.get("verdict") == "defective"),
            "channel": v_res.get("channel"), "status": v_res.get("status"), "reason": v_res.get("reason"),
            "elapsed_s": round(tot_s, 3), "lean_s": float(v_res.get("lean_s", 0.0)),
            "output_chars": tot_chars, "prompt_sha256": psha, "parsed": parsed,
            "verify": v_res, "raw_excerpt": raw[:500], "ts": datetime.now(timezone.utc).isoformat(),
        }

    with out_path.open("a") as fh:
        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(eval_one, it) for it in todo]
            for idx, fut in enumerate(cf.as_completed(futs), 1):
                rec = fut.result()
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                if idx % 5 == 0 or idx == len(todo) or rec["flagged"]:
                    print(
                        f"[P13-{arm} {model_key}] {idx}/{len(todo)} {rec['item_id']} ({rec['task']} y={rec['y']}) "
                        f"flagged={rec['flagged']} raw_def={rec['raw_predicted_defective']} ch={rec['channel']} ({rec['elapsed_s']}s)",
                        flush=True,
                    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["gemini4_neon_med", "gpt6_astra"])
    ap.add_argument("--parts", nargs="+", default=["p11", "p13_scalar", "p13_witness"])
    ap.add_argument("--p13-file", type=str, default="wild_multithm_26.json")
    ap.add_argument("--p13-prefix", type=str, default="p13")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    slice40 = json.loads(SLICE40_PATH.read_text())
    p13 = json.loads((RES_DIR / args.p13_file).read_text())

    try:
        tasks = []
        with cf.ThreadPoolExecutor(max_workers=len(args.models)) as ex:
            for m in args.models:
                def run_for_model(mk: str = m) -> None:
                    if "p11" in args.parts:
                        run_p11_model(mk, slice40, workers=args.workers)
                    if "p13_scalar" in args.parts:
                        run_p13_arm(mk, "scalar", p13, workers=args.workers, prefix=args.p13_prefix)
                    if "p13_witness" in args.parts:
                        run_p13_arm(mk, "witness", p13, workers=args.workers, prefix=args.p13_prefix)
                tasks.append(ex.submit(run_for_model))
            for t in tasks:
                t.result()
    finally:
        if BLIND_CWD.exists():
            shutil.rmtree(BLIND_CWD, ignore_errors=True)


if __name__ == "__main__":
    main()
