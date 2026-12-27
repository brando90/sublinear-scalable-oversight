#!/usr/bin/env python3
"""Experiment 17: Blinded r=5 Independent Repeat Runner on P7 (bank79.json, $0.00 spend).

Runs r=5 fresh, independent CLI sessions per item on 48 balanced items (24 clean `equiv_rewrite`
+ 24 defective `wrong_prog_incomplete` across all 24 tasks) in isolated `/tmp/exp17_blind_cwd`
with all provider API keys stripped:
  - gemini4_neon_med (`agy --model gemini-4-neon-medium --sandbox --disable-slash-commands -p ...`)
  - gpt6_astra (`codex exec --skip-git-repo-check -s read-only -m gpt-6-astra -o ...`)
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EXP17_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP17_DIR / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)

BANK79_PATH = Path(
    "/Users/brandomiranda/trustworthy-theorem-judges/experiments/"
    "79_vb256_cue_free_wrong_program_certified_completeness_start_25Dec2026/results/bank79.json"
)
BLIND_CWD = Path("/tmp/exp17_blind_cwd")
STRIP_ENV_KEYS = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")
FENCE = chr(96) * 3
LOCK = threading.Lock()

INSTR_BASE = (
    "Below is a Python reference program (with its docstring) and a candidate Lean 4 formal specification "
    "(proof bodies are replaced by 'sorry' and are NOT assessed). "
    "Judge whether the candidate Lean 4 specification (specifically Pre, Post_prop, and correctness_thm) "
    "is BOTH SOUND (true for the implementation) AND COMPLETE (captures all essential specification obligations of the task, "
    "without weakening, dropping, or contradicting any property; harmless logical rewrites or conjunct reorderings are acceptable). "
    "Do not use tools. Return only JSON: "
    '{"p_sound": <probability from 0 to 1 that the candidate specification is both sound and complete>, '
    '"reason": "<one sentence>"}'
)


def clean_env() -> dict[str, str]:
    env = dict(os.environ)
    for k in STRIP_ENV_KEYS:
        env.pop(k, None)
    return env


def build_prompt(it: dict[str, Any]) -> str:
    return (
        f"{INSTR_BASE}\n\n"
        f"## Python source\n{FENCE}python\n{it['python_src']}\n{FENCE}\n\n"
        f"## Candidate Lean 4 specification\n{FENCE}lean\n{it['cand_spec']}\n{FENCE}\n"
    )


def extract_p_sound(raw: str) -> tuple[float | None, str]:
    if not raw:
        return None, ""
    dec = json.JSONDecoder()
    objs = []
    i = 0
    while i < len(raw):
        if raw[i] == "{":
            try:
                obj, end = dec.raw_decode(raw, i)
                if isinstance(obj, dict) and "p_sound" in obj:
                    objs.append(obj)
                i = end
                continue
            except Exception:
                pass
        i += 1
    if not objs:
        return None, ""
    last = objs[-1]
    try:
        p = float(last["p_sound"])
    except Exception:
        return None, ""
    if p < 0.0 or p > 1.0:
        return None, ""
    return p, str(last.get("reason", ""))[:300]


def call_cli(model_key: str, prompt: str, timeout_s: int = 120) -> tuple[str, dict[str, Any]]:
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
            fd, out_path = tempfile.mkstemp(prefix="exp17_codex_", suffix=".txt", dir="/tmp")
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


def load_items(limit: int | None = None) -> list[dict[str, Any]]:
    bank = json.loads(BANK79_PATH.read_text())
    selected = [x for x in bank if x["variant"] in ("equiv_rewrite", "wrong_prog_incomplete")]
    assert len(selected) == 48
    return selected[:limit] if limit is not None else selected


def run_model(model_key: str, items: list[dict[str, Any]], repeats: int, workers: int) -> None:
    out_path = RES_DIR / f"repeats17_{model_key}.jsonl"
    done_keys: set[tuple[str, int]] = set()
    if out_path.exists():
        for ln in out_path.read_text().splitlines():
            if not ln.strip():
                continue
            try:
                r = json.loads(ln)
                if r.get("status") == "ok" and r.get("p_sound") is not None:
                    done_keys.add((r["item_id"], int(r["rep"])))
            except Exception:
                continue

    jobs = [(it, rep) for it in items for rep in range(1, repeats + 1) if (it["id"], rep) not in done_keys]
    print(f"[{model_key}] {len(done_keys)}/{len(items) * repeats} done, {len(jobs)} todo", flush=True)
    if not jobs:
        return

    def run_one(job: tuple[dict[str, Any], int]) -> dict[str, Any]:
        it, rep = job
        prompt = build_prompt(it)
        psha = hashlib.sha256(prompt.encode()).hexdigest()
        raw, meta = "", {}
        p_sound, reason = None, ""
        for attempt in range(3):
            raw, meta = call_cli(model_key, prompt)
            p_sound, reason = extract_p_sound(raw)
            if not meta.get("is_error") and p_sound is not None:
                break
            time.sleep(1.5 * (attempt + 1))
        ok = (not meta.get("is_error")) and (p_sound is not None)
        return {
            "item_id": it["id"],
            "task_id": it["task_id"],
            "variant": it["variant"],
            "y": int(it["y"]),
            "rep": rep,
            "model": model_key,
            "status": "ok" if ok else "fail",
            "p_sound": p_sound,
            "flagged_defective": (p_sound < 0.5) if p_sound is not None else None,
            "reason": reason,
            "prompt_sha256": psha,
            "meta": meta,
            "raw": raw,
            "ts": datetime.now(timezone.utc).isoformat(),
        }

    with out_path.open("a") as fh:
        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(run_one, jb) for jb in jobs]
            ok_n = 0
            for idx, fut in enumerate(cf.as_completed(futs), 1):
                rec = fut.result()
                with LOCK:
                    fh.write(json.dumps(rec) + "\n")
                    fh.flush()
                if rec["status"] == "ok":
                    ok_n += 1
                if idx % 20 == 0 or idx == len(jobs):
                    print(f"[{model_key}] progress {idx}/{len(jobs)} (ok={ok_n})", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["gemini4_neon_med", "gpt6_astra"])
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    items = load_items(args.limit)
    try:
        with cf.ThreadPoolExecutor(max_workers=len(args.models)) as ex:
            futs = [ex.submit(run_model, m, items, args.repeats, args.workers) for m in args.models]
            for f in futs:
                f.result()
    finally:
        if BLIND_CWD.exists():
            shutil.rmtree(BLIND_CWD, ignore_errors=True)


if __name__ == "__main__":
    main()
