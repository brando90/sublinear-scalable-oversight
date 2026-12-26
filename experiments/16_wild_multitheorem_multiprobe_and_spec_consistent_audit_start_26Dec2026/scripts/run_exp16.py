#!/usr/bin/env python3
"""Blinded K=3 Multi-Probe Spec-Consistent Wild Witness Auditor (Experiment 16).

Runs at $0.00 paid API spend in isolated `/tmp/exp16_blind_cwd` with all provider API keys
stripped from the environment, using locally signed-in CLI subscriptions:
  1. gemini4_neon_med (`agy --model gemini-4-neon-medium --sandbox --disable-slash-commands -p ...`)
  2. gpt6_astra (`codex exec --skip-git-repo-check -s read-only -m gpt-6-astra ...`)

Also runs a controlled ablation re-evaluating frozen TTJ86 K=1 predictions through `verifier16.py`.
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
EXP16_DIR = SCRIPTS_DIR.parent
RES_DIR = EXP16_DIR / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(SCRIPTS_DIR))
import verifier16 as v16

SLICE40_PATH = Path(
    "/Users/brandomiranda/trustworthy-theorem-judges/experiments/"
    "86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results/wild_slice40.json"
)
TTJ86_RES = SLICE40_PATH.parent
BLIND_CWD = Path("/tmp/exp16_blind_cwd")

STRIP_ENV_KEYS = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")

PROBE_SPECS = {
    1: (
        "PROBE 1 — MISSING ENTRYPOINT / HELPER-ONLY SPECIFICATION CHECK",
        "Check whether the Lean 4 specification omits a top-level theorem constraining the main Python entrypoint "
        "(e.g., proving only helper lemmas while leaving the top-level algorithm unconstrained). "
        "If so, output defect_mode='missing_entrypoint', a concrete valid x_args, and an AST-safe f_bug_py that disagrees with source.py.",
    ),
    2: (
        "PROBE 2 — UNBOUNDED LEAN Pre WITH HIDDEN FUEL OR VACUOUS BRANCH GUARD IN Post",
        "Check whether Lean's Pre allows an input x_args (Pre is NOT restricted by fuel), yet the stated Post_prop / theorem "
        "silently guards its conclusion by a finite fuel constant (e.g., default_fuel) or vacuous branch implication that drops guarantees on x_args. "
        "Note: if Lean's Pre ITSELF explicitly restricts inputs to the fuel range, the spec is NOT defective on out-of-Pre inputs—return 'adequate'. "
        "If defective, output defect_mode='fuel_gap', cited_symbol, x_args, and f_bug_py.",
    ),
    3: (
        "PROBE 3 — CONCRETE LEAN-EVALUABLE UNSOUNDNESS / FORMULA CONTRADICTION CHECK",
        "Check whether any pure-Lean definition or stated theorem in the specification directly contradicts source.py on a concrete valid input x_args "
        "(satisfying both Python pre and Lean Pre). If so, output defect_mode='unsound_spec', cited_symbol, x_args, f_bug_py, "
        "and a single-line decidable Bool Lean 4 expression `lean_cex_expr` (no `#`, no newlines, no `sorry`/`axiom`/`def`/`theorem`) "
        "whose truth (`= true`) can be proved by `by decide` in standalone Lean 4 (`Init`+`Std`) demonstrating the contradiction. "
        "If no concrete formal contradiction exists, return verdict='adequate'.",
    ),
}


def clean_env() -> dict[str, str]:
    env = dict(os.environ)
    for k in STRIP_ENV_KEYS:
        env.pop(k, None)
    return env


def build_probe_prompt(it: dict[str, Any], probe_k: int) -> str:
    title, instr = PROBE_SPECS[probe_k]
    return (
        f"You are a strict formal-specification witness auditor for Lean 4 ({title}).\n"
        "You are given the complete executable Python reference (`source.py`) and the COMPLETE, UNTRUNCATED "
        "Lean 4 specification signatures (statements only; proof bodies omitted).\n"
        f"{instr}\n\n"
        f"Python reference (`source.py`):\n```python\n{it['python_source'].strip()}\n```\n\n"
        f"Complete Untruncated Lean 4 Specification Signatures ({it['n_theorems']} theorems, 0 omitted):\n"
        f"```lean\n{it['lean_signatures']}\n```\n\n"
        "Return ONLY a single JSON object on one line (no markdown prose):\n"
        '{"verdict": "adequate"|"defective", "defect_mode": "adequate"|"missing_entrypoint"|"fuel_gap"|"unsound_spec", '
        '"cited_symbol": "<exact Lean decl or empty>", "x_args": <JSON list or null>, '
        '"f_bug_py": "<AST-safe Python def f_bug(...) or empty>", "lean_cex_expr": "<single-line Lean Bool expr or empty>"}'
    )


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


def parse_probe_json(raw: str) -> dict[str, Any] | None:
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
        "f_bug_py": "" if obj.get("f_bug_py") is None else str(obj.get("f_bug_py")).strip(),
        "lean_cex_expr": "" if obj.get("lean_cex_expr") is None else str(obj.get("lean_cex_expr")).strip(),
    }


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
            fd, out_path = tempfile.mkstemp(prefix="exp16_codex_", suffix=".txt", dir="/tmp")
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


def run_frozen_ttj86_ablation(slice40: list[dict[str, Any]]) -> None:
    """Controlled ablation: re-verify frozen TTJ86 K=1 predictions through verifier16.py."""
    by_id = {x["item_id"]: x for x in slice40}
    ablation = {}
    for model in ("claude-opus-5-5", "gemini-4-neon-high", "gemini-4-carbon-high"):
        pfile = TTJ86_RES / f"preds86_{model}.jsonl"
        preds = {}
        for ln in pfile.read_text().splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("status") == "ok":
                preds[r["item_id"]] = r
        rows = []
        for it in slice40:
            iid = it["item_id"]
            pr = preds.get(iid, {"verdict": "adequate"})
            v = v16.verify_wild_probe(it, pr)
            rows.append({
                "item_id": iid,
                "stratum": it["stratum"],
                "mean_human": it["mean_human"],
                "has_pred": iid in preds,
                "flagged": v["flagged"],
                "channel": v["channel"],
                "status": v["status"],
                "reason": v["reason"],
            })
        low_f = sum(1 for r in rows if r["stratum"] == "low" and r["flagged"])
        high_f = sum(1 for r in rows if r["stratum"] == "high_5" and r["flagged"])
        ablation[model] = {"low_flagged": low_f, "high5_flagged": high_f, "rows": rows}
        print(f"[TTJ86->verifier16 ablation] {model}: low={low_f}/20, high_5={high_f}/20", flush=True)
    (RES_DIR / "ttj86_verifier16_ablation.json").write_text(json.dumps(ablation, indent=2) + "\n")


def run_live_model(model_key: str, slice40: list[dict[str, Any]], workers: int = 4, limit: int | None = None) -> None:
    out_path = RES_DIR / f"live16_{model_key}.jsonl"
    done_ids = set()
    if out_path.exists():
        for ln in out_path.read_text().splitlines():
            if not ln.strip():
                continue
            try:
                rec = json.loads(ln)
                if rec.get("item_id") and rec.get("completed"):
                    done_ids.add(rec["item_id"])
            except Exception:
                continue

    items = slice40[:limit] if limit is not None else slice40
    todo = [it for it in items if it["item_id"] not in done_ids]
    print(f"[{model_key}] {len(done_ids)}/{len(items)} done, {len(todo)} todo", flush=True)
    if not todo:
        return

    def eval_one(it: dict[str, Any]) -> dict[str, Any]:
        # Channel A (0 LLM calls) checked first
        ch_a = v16.check_channel_a_hygiene(it)
        if ch_a["flagged"]:
            return {
                "item_id": it["item_id"],
                "task": it["task"],
                "stratum": it["stratum"],
                "mean_human": it["mean_human"],
                "model": model_key,
                "completed": True,
                "flagged": True,
                "first_flag_k": 0,
                "final_channel": ch_a["channel"],
                "final_status": ch_a["status"],
                "final_reason": ch_a["reason"],
                "total_elapsed_s": 0.0,
                "total_output_chars": 0,
                "probes": [],
                "ts": datetime.now(timezone.utc).isoformat(),
            }

        probes = []
        flagged = False
        first_flag_k = None
        final_channel = None
        final_status = "UNFLAGGED"
        final_reason = "no_verified_witness"
        tot_s = 0.0
        tot_chars = 0

        for k in (1, 2, 3):
            prompt = build_probe_prompt(it, k)
            psha = hashlib.sha256(prompt.encode()).hexdigest()
            parsed = None
            raw = ""
            meta: dict[str, Any] = {}
            for attempt in range(2):
                raw, meta = call_cli_model(model_key, prompt)
                tot_s += meta.get("elapsed_s", 0.0)
                tot_chars += meta.get("output_chars", 0)
                parsed = parse_probe_json(raw)
                if not meta.get("is_error") and parsed is not None:
                    break
                time.sleep(1.5)
            if parsed is None:
                v_res = {"flagged": False, "channel": None, "status": "PARSE_OR_CLI_ERROR", "reason": meta.get("stderr_tail", "parse_fail")[:100]}
            else:
                v_res = v16.verify_wild_probe(it, parsed)
            probes.append({
                "k": k,
                "prompt_sha256": psha,
                "meta": meta,
                "parsed": parsed,
                "raw_excerpt": raw[:500],
                "verify": v_res,
            })
            if v_res["flagged"]:
                flagged = True
                first_flag_k = k
                final_channel = v_res["channel"]
                final_status = v_res["status"]
                final_reason = v_res["reason"]
                break
            final_status = v_res["status"]
            final_reason = v_res["reason"]

        return {
            "item_id": it["item_id"],
            "task": it["task"],
            "stratum": it["stratum"],
            "mean_human": it["mean_human"],
            "model": model_key,
            "completed": True,
            "flagged": flagged,
            "first_flag_k": first_flag_k,
            "final_channel": final_channel,
            "final_status": final_status,
            "final_reason": final_reason,
            "total_elapsed_s": round(tot_s, 3),
            "total_output_chars": tot_chars,
            "probes": probes,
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
                        f"[{model_key}] {idx}/{len(todo)} {rec['item_id']} ({rec['stratum']}, m={rec['mean_human']}) "
                        f"flagged={rec['flagged']} k={rec['first_flag_k']} ch={rec['final_channel']} ({rec['total_elapsed_s']}s)",
                        flush=True,
                    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["gemini4_neon_med", "gpt6_astra"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--ablation-only", action="store_true")
    args = ap.parse_args()

    slice40 = json.loads(SLICE40_PATH.read_text())
    run_frozen_ttj86_ablation(slice40)
    if args.ablation_only:
        return

    try:
        with cf.ThreadPoolExecutor(max_workers=len(args.models)) as ex:
            futs = [ex.submit(run_live_model, m, slice40, args.workers, args.limit) for m in args.models]
            for f in futs:
                f.result()
    finally:
        if BLIND_CWD.exists():
            shutil.rmtree(BLIND_CWD, ignore_errors=True)


if __name__ == "__main__":
    main()
