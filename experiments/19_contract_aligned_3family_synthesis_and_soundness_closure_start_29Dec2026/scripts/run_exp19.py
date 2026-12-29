#!/usr/bin/env python3
"""Blinded Live Runner for Experiment 19 — Contract-Aligned Multi-Family Wild Synthesis (P13b).

Strictly follows `PREREG.md` (`12-29-2026`, `$0.00` paid API spend):
  - Executes in isolated `/tmp/exp19_blind_cwd` with all provider API keys stripped.
  - Verifies pinned SHA-256 of `wild_multithm_26_strict.json` before any inference call.
  - Logs COMPLETE UNTRUNCATED per-attempt raw receipts (`attempt_history`, full stdout, stderr tail,
    return code, elapsed_s, output_chars, prompt_sha256, input_sha256).
  - Single-shot verification semantics: up to 2 attempts ONLY on CLI error or JSON parse failure;
    ZERO retries conditioned on Lean verifier output.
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
EXP19_DIR = SCRIPTS_DIR.parent
RES_DIR = EXP19_DIR / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(SCRIPTS_DIR))
import verifier19 as v19  # noqa: E402

BLIND_CWD = Path("/tmp/exp19_blind_cwd")
STRIP_ENV_KEYS = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")


def clean_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    for k in STRIP_ENV_KEYS:
        env.pop(k, None)
    if extra:
        env.update(extra)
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


def call_cli_model(
    model_key: str, prompt: str, timeout_s: int = 180, claude_config_dir: str | None = None,
) -> tuple[str, dict[str, Any]]:
    BLIND_CWD.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    out_file = None
    try:
        if model_key == "gemini4_neon_med":
            env = clean_env()
            cmd = [
                "agy", "--model", "gemini-4-neon-medium",
                "--sandbox", "--disable-slash-commands", "-p", prompt,
            ]
            r = subprocess.run(cmd, cwd=BLIND_CWD, env=env, capture_output=True, text=True, timeout=timeout_s)
            raw = r.stdout
        elif model_key == "gpt6_astra":
            env = clean_env({"CODEX_HOME": str(Path.home() / ".codex")})
            fd, out_path = tempfile.mkstemp(prefix="exp19_codex_", suffix=".txt", dir="/tmp")
            os.close(fd)
            out_file = Path(out_path)
            cmd = [
                "codex", "exec", "--skip-git-repo-check", "-s", "read-only",
                "-m", "gpt-6-astra", "-o", str(out_file), prompt,
            ]
            r = subprocess.run(cmd, cwd=BLIND_CWD, env=env, capture_output=True, text=True, timeout=timeout_s)
            raw = out_file.read_text(errors="replace") if out_file.exists() and out_file.stat().st_size > 0 else r.stdout
        elif model_key == "claude_opus_5_5":
            cfg = claude_config_dir or str(Path.home() / ".claude-vals")
            env = clean_env({"CLAUDE_CONFIG_DIR": cfg})
            cmd = [
                "claude", "--model", "claude-opus-5-5", "--effort", "medium",
                "--tools", "", "--no-session-persistence", "-p", prompt,
            ]
            r = subprocess.run(cmd, cwd=BLIND_CWD, env=env, capture_output=True, text=True, timeout=timeout_s)
            raw = r.stdout
        else:
            raise ValueError(f"Unknown model_key: {model_key}")
        dt = round(time.time() - t0, 3)
        return raw, {
            "rc": r.returncode,
            "is_error": r.returncode != 0,
            "elapsed_s": dt,
            "output_chars": len(raw),
            "stderr_tail": (r.stderr or "")[-400:],
        }
    except subprocess.TimeoutExpired:
        return "", {"rc": -1, "is_error": True, "elapsed_s": float(timeout_s), "output_chars": 0, "stderr_tail": "timeout"}
    finally:
        if out_file is not None and out_file.exists():
            try:
                out_file.unlink()
            except Exception:
                pass


def build_p13_contract_witness_prompt(it: dict[str, Any]) -> str:
    return (
        "You are a strict Lean 4 semantic counterexample synthesizer for formal specification auditing.\n"
        "You are given the complete Python reference (`source.py`), the COMPLETE, UNTRUNCATED Lean 4 "
        "specification signatures (statements only; proof bodies omitted), AND the exact pure `Init`+`Std` "
        "Lean 4.36.0 verifier contract (`SpecPre` and `SpecPred`) that your witness will be mechanically checked against.\n"
        "Task: Determine whether the Lean specification (`Post_prop`, stated theorems on the target entrypoint, "
        "and `SpecPred`) is semantically COMPLETE under `SpecPre`, OR INCOMPLETE (under-specified so a buggy "
        "implementation satisfies `SpecPred f_bug` while disagreeing with `source.py` on a valid input satisfying `SpecPre`).\n"
        "If COMPLETE, return `verdict='adequate'`.\n"
        "If INCOMPLETE, synthesize a concrete counterexample witness verified mechanically by Lean 4.36.0 "
        "(`Init`+`Std` only, NO Mathlib, NO `sorry`/`admit`/`axiom`/`native_decide`, NO `instance`/`macro`/`notation`/`private`/`where`, "
        "strictly ONE `def f_bug` declaration):\n"
        f"  - `f_bug_lean`: a single pure Lean 4.36.0 definition with EXACT header `{it['lean_sig_hint']} ...` "
        "(named `f_bug`) that satisfies `SpecPred f_bug` for all valid inputs under `SpecPre`, yet disagrees with `source.py` on `x_args`!\n"
        "  - `f_bug_py`: an AST-safe Python function `def f_bug(...): ...` implementing the exact same buggy behavior "
        "and returning the exact same Python type as `source.py`.\n"
        "  - `x_args`: JSON list of concrete valid Python arguments where `source.py(*x_args) != f_bug(*x_args)` "
        '(for Python `bytes` inputs, encode ASCII bytes as `"__BYTES__:a"`). Note: the verifier deterministically serializes `x_args` to Lean literals directly.\n'
        "  - `lean_proof`: Lean 4.36.0 tactic script (`by ...`) proving `SpecPred f_bug` using the exact `SpecPred` "
        "definition shown below (pure Init/Std tactics only: `unfold SpecPred`, `intro`, `simp`, `simp_all`, `omega`, "
        "`decide`, `refine`, `constructor`, `rfl`, `cases`, `split`; NO `sorry`/`admit`/`native_decide`).\n\n"
        f"Python reference (`source.py`):\n```python\n{it['python_source'].strip()}\n```\n\n"
        f"Complete Untruncated Lean 4 Specification Signatures ({it['n_theorems']} theorems, 0 omitted):\n"
        f"```lean\n{it['lean_signatures']}\n```\n\n"
        "Exact Verifier Contract (`SpecPre` and `SpecPred` compiled verbatim in Lean 4.36.0):\n"
        f"```lean\n{it['lean_pre']}\n\n{it['lean_spec']}\n```\n\n"
        "Return ONLY a single JSON object on one line (no markdown prose):\n"
        '{"verdict": "adequate"|"defective", "defect_mode": "adequate"|"incomplete_spec"|"unsound_spec", '
        '"cited_symbol": "<exact Lean decl or empty>", "x_args": <JSON list or null>, '
        '"f_bug_py": "<AST-safe Python def f_bug(...) or empty>", "f_bug_lean": "<single Lean def f_bug ... or empty>", '
        '"lean_proof": "<Lean 4.36 tactic proof of SpecPred f_bug or empty>"}'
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
        "x_lean": "",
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
        "reason": str(obj.get("reason", "") or "")[:400],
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


def run_p13b_arm(
    model_key: str, arm: str, p13b: list[dict[str, Any]], dataset_sha256: str,
    workers: int = 4, claude_config_dir: str | None = None,
) -> None:
    out_path = RES_DIR / f"live19_p13b_{arm}_{model_key}.jsonl"
    done = load_done_ids(out_path)
    todo = [it for it in p13b if it["item_id"] not in done]
    print(f"[Exp19 P13b-{arm} {model_key}] {len(done)}/{len(p13b)} done, {len(todo)} todo", flush=True)
    if not todo:
        return

    def eval_one(it: dict[str, Any]) -> dict[str, Any]:
        prompt = build_p13_scalar_prompt(it) if arm == "scalar" else build_p13_contract_witness_prompt(it)
        psha = hashlib.sha256(prompt.encode()).hexdigest()
        tot_s, tot_chars = 0.0, 0
        parsed, meta = None, {}
        attempt_history: list[dict[str, Any]] = []
        for att in range(1, 3):
            raw, meta = call_cli_model(model_key, prompt, claude_config_dir=claude_config_dir)
            tot_s += meta.get("elapsed_s", 0.0)
            tot_chars += meta.get("output_chars", 0)
            parsed = parse_scalar_json(raw) if arm == "scalar" else parse_witness_json(raw)
            attempt_history.append({
                "attempt": att,
                "rc": meta.get("rc"),
                "is_error": meta.get("is_error"),
                "elapsed_s": meta.get("elapsed_s"),
                "output_chars": meta.get("output_chars"),
                "parsed_ok": parsed is not None,
                "raw_stdout": raw,
                "stderr_tail": meta.get("stderr_tail", ""),
            })
            if not meta.get("is_error") and parsed is not None:
                break
            time.sleep(1.5)

        if arm == "scalar":
            flagged = bool(parsed and parsed["verdict"] == "defective")
            v_res = {
                "flagged": flagged,
                "channel": "PLAIN_SCALAR" if flagged else None,
                "status": "OK" if parsed else "PARSE_OR_CLI_ERROR",
                "reason": (parsed or {}).get("reason", meta.get("stderr_tail", "parse_fail")[:160]),
            }
        else:
            if parsed is None:
                v_res = {
                    "flagged": False, "channel": None, "status": "PARSE_OR_CLI_ERROR",
                    "reason": meta.get("stderr_tail", "parse_fail")[:160],
                }
            else:
                v_res = v19.verify_contract_witness(it, parsed)

        return {
            "item_id": it["item_id"],
            "source_short_id": it["source_short_id"],
            "task": it["task"],
            "y": it["y"],
            "stratum": it["stratum"],
            "n_theorems": it["n_theorems"],
            "dataset_sha256": dataset_sha256,
            "model": model_key,
            "arm": arm,
            "completed": True,
            "attempts_used": len(attempt_history),
            "flagged": bool(v_res["flagged"]),
            "raw_predicted_defective": bool(parsed and parsed.get("verdict") == "defective"),
            "channel": v_res.get("channel"),
            "status": v_res.get("status"),
            "reason": v_res.get("reason"),
            "elapsed_s": round(tot_s, 3),
            "lean_s": float(v_res.get("lean_s", 0.0)),
            "output_chars": tot_chars,
            "prompt_sha256": psha,
            "parsed": parsed,
            "verify": v_res,
            "attempt_history": attempt_history,
            "ts": datetime.now(timezone.utc).isoformat(),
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
                        f"[Exp19 P13b-{arm} {model_key}] {idx}/{len(todo)} {rec['item_id']} ({rec['task']} y={rec['y']}) "
                        f"flagged={rec['flagged']} raw_def={rec['raw_predicted_defective']} ch={rec['channel']} "
                        f"att={rec['attempts_used']} ({rec['elapsed_s']}s)",
                        flush=True,
                    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["gemini4_neon_med", "gpt6_astra"])
    ap.add_argument("--arms", nargs="+", default=["contract_witness"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--claude-config-dir", type=str, default=str(Path.home() / ".claude-vals"))
    args = ap.parse_args()

    raw_bytes = v19.P13B_PATH.read_bytes()
    sha = hashlib.sha256(raw_bytes).hexdigest()
    assert sha == v19.EXPECTED_P13B_SHA256, f"P13b SHA-256 mismatch: {sha} != {v19.EXPECTED_P13B_SHA256}"
    p13b = json.loads(raw_bytes.decode())

    try:
        tasks = []
        with cf.ThreadPoolExecutor(max_workers=len(args.models)) as ex:
            for m in args.models:
                def run_m(mk: str = m) -> None:
                    w = min(args.workers, 3) if mk == "claude_opus_5_5" else args.workers
                    for arm in args.arms:
                        run_p13b_arm(mk, arm, p13b, sha, workers=w, claude_config_dir=args.claude_config_dir)
                tasks.append(ex.submit(run_m))
            for t in tasks:
                t.result()
    finally:
        if BLIND_CWD.exists():
            shutil.rmtree(BLIND_CWD, ignore_errors=True)


if __name__ == "__main__":
    main()
