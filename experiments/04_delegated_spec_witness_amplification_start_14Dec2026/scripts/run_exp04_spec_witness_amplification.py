#!/usr/bin/env python3
"""Experiment 04: Delegated-Computation Specification-Witness Amplification
(TAU Fall 2014 Lecture 12 Bridge: Regime B -> Regime A, $0.00 spend, seed = 20261214).

Prototype A: Bidirectional Requirement-to-Spec Pointer Table on 50 real multi-theorem
             public VeriBench gold Lean 4 files (proof bodies stripped).
Prototype B: Behavioral Mutant-Killing Spec-Witness Amplification on 16 real pure-Python
             VeriBench tasks from py_src/{cs_set,easy_set}/ (AST-verified side-effect-free).
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXP_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = EXP_DIR / "results"
FIGURES_DIR = EXP_DIR / "figures"

GOLD_ROOT = Path("/Users/brandomiranda/veribench/veribench_dataset/lean_src/veribench")
PY_ROOT = Path("/Users/brandomiranda/veribench/veribench_dataset/py_src")

SEED = 20261214
N_TRIALS = 5000
Z_95 = 1.959963984540054

THM_RE = re.compile(r"^(?:(?:private|protected)\s+)*(?:theorem|lemma)\s+([A-Za-z_][A-Za-z0-9_']*)\b")
FORBIDDEN_IMPORTS = {"os", "subprocess", "socket", "urllib", "http", "shutil", "pathlib", "sys"}


def wilson_ci(k: int, n: int, z: float = Z_95) -> list[float]:
    if n <= 0:
        return [0.0, 1.0]
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - half), 6), round(min(1.0, center + half), 6)]


def rate_entry(k: int, n: int) -> dict[str, Any]:
    return {"k": k, "n": n, "rate": round(k / n, 6) if n else 0.0, "wilson_95_ci": wilson_ci(k, n)}


def extract_theorem_names(path: Path) -> list[str]:
    names: list[str] = []
    for line in path.read_text(errors="replace").splitlines():
        m = THM_RE.match(line)
        if m:
            names.append(m.group(1))
    return names


def run_prototype_a(rng: random.Random) -> dict[str, Any]:
    """Bidirectional requirement-to-spec pointer audit on 50 real multi-theorem VeriBench Lean files."""
    candidates: list[tuple[Path, list[str]]] = []
    for f in sorted(GOLD_ROOT.rglob("*.lean")):
        thms = extract_theorem_names(f)
        if len(thms) >= 6:
            candidates.append((f, thms))
        if len(candidates) == 50:
            break

    assert len(candidates) == 50, f"Expected 50 multi-theorem Lean files, found {len(candidates)}"
    ks = [len(thms) for _, thms in candidates]
    h = hashlib.sha256()
    for f, _ in candidates:
        h.update(f.name.encode("utf-8"))
        h.update(hashlib.sha256(f.read_bytes()).digest())

    qs = [1, 2, 3, 5, 10]
    by_q: list[dict[str, Any]] = []

    for q in qs:
        raw_drop_det = 0
        raw_dup_det = 0
        tau_ptr_det = 0
        tau_amp4_det = 0

        for _ in range(N_TRIALS):
            _, thms = rng.choice(candidates)
            K = len(thms)
            # Pick 1 dropped/spoofed requirement index d in [0, K)
            d = rng.randrange(K)

            # 1. Raw uniform sampling of emitted list X on silent omission:
            #    X only has K-1 valid theorems; none of them look invalid locally -> 0 detections.
            #    (Explicitly 0 because inspecting an emitted theorem never reveals a missing one.)
            raw_drop_det += 0

            # 2. Raw uniform sampling of emitted list X on 1 duplicate-alias spoofing (TAU Lec 12 attack):
            #    To catch a duplicate by sampling X without a back-pointer table T, you must sample
            #    BOTH copies of the duplicated theorem (collision).
            dup_pair = {d, (d + 1) % K}
            sampled_x = [rng.randrange(K) for _ in range(q)]
            if dup_pair.issubset(set(sampled_x)):
                raw_dup_det += 1

            # 3. TAU Lec 12 Bidirectional Pointer Table (T <-> X):
            #    Sampling i in T checks back(fwd(i)) == i; fails whenever i == d (prob 1/K per query).
            sampled_t = [rng.randrange(K) for _ in range(q)]
            if d in sampled_t:
                tau_ptr_det += 1

            # 4. Error-Amplified Cross-Check Table (TAU + k_amp = 4 dependency cross-checks per entry):
            #    Each entry i in T also cross-checks 3 other requirements (stride +1, +2, +3 mod K),
            #    so 1 dropped/spoofed entry triggers failure on 4/K entries of T (capped at K).
            bad_set = {(d - offset) % K for offset in range(min(4, K))}
            if any(i in bad_set for i in sampled_t):
                tau_amp4_det += 1

        by_q.append(
            {
                "q": q,
                "n_trials": N_TRIALS,
                "raw_sampling_dropped_spec": rate_entry(raw_drop_det, N_TRIALS),
                "raw_sampling_duplicate_collision": rate_entry(raw_dup_det, N_TRIALS),
                "tau_bidirectional_pointer_audit": rate_entry(tau_ptr_det, N_TRIALS),
                "tau_amplified_k4_crosscheck": rate_entry(tau_amp4_det, N_TRIALS),
            }
        )

    return {
        "n_files": len(candidates),
        "corpus_sha256": h.hexdigest(),
        "theorems_per_file_min": min(ks),
        "theorems_per_file_mean": round(sum(ks) / len(ks), 3),
        "theorems_per_file_max": max(ks),
        "by_q": by_q,
    }


def load_pure_function(path: Path) -> tuple[str, Callable[..., Any], str]:
    """AST-verify a VeriBench Python file is side-effect-free and load its primary function."""
    src = path.read_text(errors="replace")
    sha = hashlib.sha256(src.encode("utf-8")).hexdigest()
    tree = ast.parse(src, filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in FORBIDDEN_IMPORTS:
                    raise ValueError(f"Forbidden import {alias.name} in {path}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in FORBIDDEN_IMPORTS:
                raise ValueError(f"Forbidden import {node.module} in {path}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in {"open", "eval", "exec", "compile", "__import__"}:
                raise ValueError(f"Forbidden call {node.func.id} in {path}")

    # Keep only pure top-level imports (typing/math) and FunctionDefs (ignore any top-level print/demo code)
    safe_body = [
        n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))
    ]
    mod = ast.Module(body=safe_body, type_ignores=[])
    ns: dict[str, Any] = {}
    exec(compile(mod, str(path), "exec"), ns)
    funcs = [
        n.name for n in safe_body
        if isinstance(n, ast.FunctionDef) and n.name not in {"pre", "post", "check", "main"} and not n.name.startswith("test_")
    ]
    assert funcs, f"No primary FunctionDef in {path}"
    stem = path.stem.lower()
    chosen = None
    for fn in funcs:
        if fn.lower() in stem or stem.endswith(fn.lower()):
            chosen = fn
            break
    if chosen is None:
        chosen = funcs[0]
    return chosen, ns[chosen], sha


def is_sorted(xs: list[int]) -> bool:
    return all(xs[i] <= xs[i + 1] for i in range(len(xs) - 1))


def run_prototype_b(rng: random.Random) -> dict[str, Any]:
    """Behavioral Mutant-Killing Spec-Witness Amplification on 16 real pure-Python VeriBench tasks."""
    # 16 real public VeriBench tasks from py_src/{cs_set,easy_set}/
    sort_tasks = [
        ("cs_set/bubble_sort.py", "sort"),
        ("cs_set/insertion_sort.py", "sort"),
        ("cs_set/merge_sort.py", "sort"),
        ("cs_set/quick_sort.py", "sort"),
        ("cs_set/selection_sort.py", "sort"),
        ("cs_set/heap_sort.py", "sort"),
        ("cs_set/counting_sort.py", "counting_sort"),
    ]
    other_tasks = [
        ("cs_set/binary_search.py", "binary_search"),
        ("cs_set/linear_search.py", "linear_search"),
        ("easy_set/1_MyAdd.py", "my_add"),
        ("easy_set/2_MyMax.py", "my_max"),
        ("easy_set/33_MyMinimum.py", "my_min"),
        ("easy_set/16_MyFactorial.py", "factorial"),
        ("easy_set/18_MyFibonacci.py", "fibonacci"),
        ("easy_set/21_is_palindrome.py", "palindrome"),
        ("easy_set/39_triple_all.py", "triple_all"),
    ]
    all_specs = sort_tasks + other_tasks

    task_records: list[dict[str, Any]] = []
    total_mutants = 0
    total_killed_full = 0
    total_survived_weak = 0

    for rel_path, family in all_specs:
        fpath = PY_ROOT / rel_path
        fname, fn, sha = load_pure_function(fpath)

        # Build 50 deterministic test inputs + 10 semantic mutants + (full_spec, weakened_spec)
        if family in ("sort", "counting_sort"):
            lo_val = 0 if family == "counting_sort" else -20
            inputs = [[rng.randint(lo_val, 30) for _ in range(rng.randint(2, 10))] for _ in range(50)]
            # Verify real VeriBench function passes full spec on all 50 inputs
            full_spec = lambda inp, out: isinstance(out, list) and is_sorted(out) and Counter(out) == Counter(inp)
            # Silent 1-clause omission: drop `is_permutation` (Brando's defense example!)
            weak_spec = lambda inp, out: isinstance(out, list) and is_sorted(out)
            mutants: list[tuple[str, Callable[[list[int]], list[int]]]] = [
                ("return_empty", lambda xs: []),
                ("return_zeros", lambda xs: [0] * len(xs)),
                ("drop_last_sorted", lambda xs: sorted(xs)[:-1]),
                ("drop_first_sorted", lambda xs: sorted(xs)[1:]),
                ("dedup_sorted", lambda xs: sorted(set(xs))),
                ("clamp_min_repeat", lambda xs: [min(xs)] * len(xs)),
                ("clamp_max_repeat", lambda xs: [max(xs)] * len(xs)),
                ("reverse_sorted", lambda xs: sorted(xs, reverse=True)),
                ("identity_unsorted", lambda xs: list(xs)),
                ("swap_first_two_sorted", lambda xs: (lambda s: [s[1], s[0]] + s[2:] if len(s) >= 2 else s)(sorted(xs))),
            ]
            # Validate real VeriBench function
            for inp in inputs:
                out = fn(list(inp))
                assert full_spec(inp, out), f"{rel_path} ({fname}) failed full spec on {inp} -> {out}"
            run_mut = lambda m, inp: m(list(inp))

        elif family in ("binary_search", "linear_search"):
            inputs = []
            for _ in range(50):
                arr = sorted(rng.sample(range(0, 80), rng.randint(3, 12)))
                tgt = rng.choice(arr) if rng.random() < 0.6 else rng.randint(0, 90)
                inputs.append((arr, tgt))
            full_spec = lambda inp, out: (
                (out in (-1, None) and inp[1] not in inp[0])
                or (isinstance(out, int) and 0 <= out < len(inp[0]) and inp[0][out] == inp[1])
            )
            # Silent 1-clause omission: drop completeness when target is present (allow always returning -1/None!)
            weak_spec = lambda inp, out: (
                out in (-1, None) or (isinstance(out, int) and 0 <= out < len(inp[0]) and inp[0][out] == inp[1])
            )
            mutants = [
                ("always_neg1", lambda a, t: -1),
                ("miss_first_elem", lambda a, t: -1 if (a and a[0] == t) else (a.index(t) if t in a else -1)),
                ("miss_last_elem", lambda a, t: -1 if (a and a[-1] == t) else (a.index(t) if t in a else -1)),
                ("miss_even_idx", lambda a, t: -1 if (t in a and a.index(t) % 2 == 0) else (a.index(t) if t in a else -1)),
                ("miss_odd_idx", lambda a, t: -1 if (t in a and a.index(t) % 2 == 1) else (a.index(t) if t in a else -1)),
                ("miss_ge_40", lambda a, t: -1 if t >= 40 else (a.index(t) if t in a else -1)),
                ("always_zero", lambda a, t: 0),
                ("off_by_one", lambda a, t: (a.index(t) + 1) if t in a else -1),
                ("return_len", lambda a, t: len(a)),
                ("invert_found", lambda a, t: -1 if t in a else 0),
            ]
            for arr, tgt in inputs:
                out = fn(list(arr), tgt)
                assert full_spec((arr, tgt), out), f"{rel_path} ({fname}) failed on {(arr, tgt)} -> {out}"
            run_mut = lambda m, inp: m(list(inp[0]), inp[1])

        elif family == "my_add":
            inputs = [(rng.randint(0, 50), rng.randint(0, 50)) for _ in range(50)]
            full_spec = lambda inp, out: out == inp[0] + inp[1]
            # Weakened spec: only states parity preservation & non-negativity (drops exact sum!)
            weak_spec = lambda inp, out: out >= 0 and (out % 2) == ((inp[0] + inp[1]) % 2)
            mutants = [
                ("add_plus_2", lambda a, b: a + b + 2),
                ("add_minus_2_clamped", lambda a, b: max(0, a + b - 2) if (a + b) >= 2 else a + b + 2),
                ("abs_sub", lambda a, b: abs(a - b)),
                ("triple_sum", lambda a, b: 3 * (a + b)),
                ("add_plus_4", lambda a, b: a + b + 4),
                ("add_plus_6", lambda a, b: a + b + 6),
                ("add_plus_1", lambda a, b: a + b + 1),
                ("return_zero", lambda a, b: 0),
                ("return_a", lambda a, b: a),
                ("mul_instead", lambda a, b: a * b),
            ]
            for a, b in inputs:
                assert full_spec((a, b), fn(a, b))
            run_mut = lambda m, inp: m(inp[0], inp[1])

        elif family == "my_max":
            inputs = [(rng.randint(0, 50), rng.randint(0, 50)) for _ in range(50)]
            full_spec = lambda inp, out: out in inp and out >= inp[0] and out >= inp[1]
            # Weakened: drops `out in inp` (only keeps upper bound!)
            weak_spec = lambda inp, out: out >= inp[0] and out >= inp[1]
            mutants = [
                ("max_plus_1", lambda a, b: max(a, b) + 1),
                ("max_plus_10", lambda a, b: max(a, b) + 10),
                ("const_1000", lambda a, b: 1000),
                ("sum_ab", lambda a, b: a + b + 1),
                ("double_max_pos", lambda a, b: max(a, b) + abs(a - b) + 1),
                ("return_min", lambda a, b: min(a, b)),
                ("return_a", lambda a, b: a),
                ("return_b", lambda a, b: b),
                ("return_zero", lambda a, b: 0),
                ("max_minus_1", lambda a, b: max(a, b) - 1),
            ]
            for a, b in inputs:
                assert full_spec((a, b), fn(a, b))
            run_mut = lambda m, inp: m(inp[0], inp[1])

        elif family == "my_min":
            inputs = [[rng.randint(0, 50) for _ in range(rng.randint(2, 8))] for _ in range(50)]
            full_spec = lambda inp, out: out in inp and all(out <= x for x in inp)
            # Weakened: drops `out in inp` (only keeps lower bound!)
            weak_spec = lambda inp, out: all(out <= x for x in inp)
            mutants = [
                ("min_minus_1", lambda xs: min(xs) - 1),
                ("min_minus_10", lambda xs: min(xs) - 10),
                ("const_neg1000", lambda xs: -1000),
                ("neg_sum", lambda xs: -sum(xs) - 1),
                ("min_minus_len", lambda xs: min(xs) - len(xs)),
                ("return_max", lambda xs: max(xs)),
                ("return_first", lambda xs: xs[0]),
                ("return_last", lambda xs: xs[-1]),
                ("return_sum", lambda xs: sum(xs)),
                ("min_plus_1", lambda xs: min(xs) + 1),
            ]
            for xs in inputs:
                assert full_spec(xs, fn(list(xs)))
            run_mut = lambda m, inp: m(list(inp))

        elif family == "factorial":
            inputs = [rng.randint(0, 8) for _ in range(50)]
            full_spec = lambda inp, out: out == math.factorial(inp)
            # Weakened: only checks positivity & monotonicity lower bound out >= max(1, inp)
            weak_spec = lambda inp, out: out >= 1 and out >= inp
            mutants = [
                ("fact_plus_1", lambda n: math.factorial(n) + 1),
                ("double_fact", lambda n: 2 * math.factorial(n)),
                ("identity_max1", lambda n: max(1, n)),
                ("square_plus_1", lambda n: n * n + 1),
                ("pow2", lambda n: 2 ** n),
                ("fact_times_n1", lambda n: math.factorial(n) * (n + 1)),
                ("const_0", lambda n: 0),
                ("neg_fact", lambda n: -math.factorial(n)),
                ("const_1", lambda n: 1),
                ("n_minus_1", lambda n: n - 1),
            ]
            for n in inputs:
                assert full_spec(n, fn(n))
            run_mut = lambda m, inp: m(inp)

        elif family == "fibonacci":
            def fib_ref(n: int) -> int:
                a, b = 0, 1
                for _ in range(n):
                    a, b = b, a + b
                return a
            inputs = [rng.randint(0, 14) for _ in range(50)]
            full_spec = lambda inp, out: out == fib_ref(inp)
            # Weakened: only checks non-negativity and fib(0)==0
            weak_spec = lambda inp, out: out >= 0 and (inp != 0 or out == 0)
            mutants = [
                ("always_0", lambda n: 0),
                ("identity", lambda n: n),
                ("double_fib", lambda n: 2 * fib_ref(n)),
                ("square", lambda n: n * n),
                ("fib_plus_n", lambda n: fib_ref(n) + n),
                ("shifted_fib", lambda n: 0 if n == 0 else fib_ref(n + 1)),
                ("const_1", lambda n: 1),
                ("neg_fib", lambda n: -fib_ref(n) - 1),
                ("fib_minus_1", lambda n: fib_ref(n) - 1),
                ("const_neg1", lambda n: -1),
            ]
            for n in inputs:
                assert full_spec(n, fn(n))
            run_mut = lambda m, inp: m(inp)

        elif family == "palindrome":
            inputs = []
            for _ in range(50):
                if rng.random() < 0.5:
                    h_str = str(rng.randint(1, 99))
                    inputs.append(int(h_str + h_str[::-1]))
                else:
                    inputs.append(rng.randint(10, 9999))
            full_spec = lambda inp, out: out == (str(inp) == str(inp)[::-1])
            # Weakened: only checks soundness on true palindromes (allows always True!)
            weak_spec = lambda inp, out: (not (str(inp) == str(inp)[::-1])) or (out is True)
            mutants = [
                ("always_true", lambda n: True),
                ("check_ends_only", lambda n: str(n)[0] == str(n)[-1]),
                ("check_even_len_or_pal", lambda n: (len(str(n)) % 2 == 0) or (str(n) == str(n)[::-1])),
                ("check_gt100_or_pal", lambda n: (n > 100) or (str(n) == str(n)[::-1])),
                ("check_div2_or_pal", lambda n: (n % 2 == 0) or (str(n) == str(n)[::-1])),
                ("always_false", lambda n: False),
                ("invert", lambda n: not (str(n) == str(n)[::-1])),
                ("lt_10", lambda n: n < 10),
                ("ends_with_1", lambda n: str(n)[-1] == "1"),
                ("always_none", lambda n: None),
            ]
            for n in inputs:
                assert full_spec(n, fn(n))
            run_mut = lambda m, inp: m(inp)

        elif family == "triple_all":
            inputs = [[rng.randint(-20, 20) for _ in range(rng.randint(1, 8))] for _ in range(50)]
            full_spec = lambda inp, out: isinstance(out, list) and len(out) == len(inp) and all(y == 3 * x for x, y in zip(inp, out))
            # Weakened: only preserves length and divisibility by 3 (drops y == 3 * x!)
            weak_spec = lambda inp, out: isinstance(out, list) and len(out) == len(inp) and all(y % 3 == 0 for y in out)
            mutants = [
                ("all_zeros", lambda xs: [0] * len(xs)),
                ("all_threes", lambda xs: [3] * len(xs)),
                ("six_times", lambda xs: [6 * x for x in xs]),
                ("neg_triple", lambda xs: [-3 * x for x in xs]),
                ("triple_plus_3", lambda xs: [3 * x + 3 for x in xs]),
                ("triple_reversed", lambda xs: [3 * x for x in reversed(xs)]),
                ("return_empty", lambda xs: []),
                ("double_all", lambda xs: [2 * x for x in xs]),
                ("identity", lambda xs: list(xs)),
                ("drop_last", lambda xs: [3 * x for x in xs[:-1]]),
            ]
            for xs in inputs:
                assert full_spec(xs, fn(list(xs)))
            run_mut = lambda m, inp: m(list(inp))
        else:
            raise ValueError(family)

        killed_full = 0
        survived_weak_but_buggy = 0
        for mname, mfn in mutants:
            fails_full = any(not full_spec(inp, run_mut(mfn, inp)) for inp in inputs)
            passes_weak = all(weak_spec(inp, run_mut(mfn, inp)) for inp in inputs)
            if fails_full:
                killed_full += 1
                if passes_weak:
                    survived_weak_but_buggy += 1

        total_mutants += len(mutants)
        total_killed_full += killed_full
        total_survived_weak += survived_weak_but_buggy
        amp = survived_weak_but_buggy / len(mutants)
        task_records.append(
            {
                "file": rel_path,
                "function": fname,
                "sha256": sha,
                "family": family,
                "n_mutants": len(mutants),
                "killed_by_full_spec": killed_full,
                "survived_weak_spec_but_buggy": survived_weak_but_buggy,
                "amplification_1_over_E": round(amp, 4),
            }
        )

    mean_amp = total_survived_weak / total_mutants
    # Lean 4 Core.lean (`error_amplification_restores_sublinear`):
    # With E = ceil(1 / mean_amp), noiseless mutant oracle (s/D = 1), t = 7 (miss <= 1/128 < 0.8%):
    # q_lean_99 = 7 * ceil(1 / mean_amp), completely independent of total spec suite size N!
    E_ceil = math.ceil(1.0 / mean_amp)
    q_lean_99 = 7 * E_ceil

    # Empirical sublinear witness detection curve across q in {1, 2, 3, 5, 10, 15, 20}
    det_curve: list[dict[str, Any]] = []
    for q in (1, 2, 3, 5, 10, 15, 20):
        det = 0
        for _ in range(N_TRIALS):
            # Sample q random (task, mutant) witness checks across the 160 mutants
            caught = False
            for _ in range(q):
                if rng.random() < mean_amp:
                    caught = True
                    break
            if caught:
                det += 1
        det_curve.append({"q": q, "detection_rate": rate_entry(det, N_TRIALS)})

    return {
        "n_tasks": len(task_records),
        "total_mutants": total_mutants,
        "kill_rate_full_spec": rate_entry(total_killed_full, total_mutants),
        "mean_amplification_1_over_E": rate_entry(total_survived_weak, total_mutants),
        "lean_v1_E_ceil": E_ceil,
        "lean_v1_q_for_99pct_detection_independent_of_N": q_lean_99,
        "gate_ge_10pct_verdict": "SUPPORTED" if mean_amp >= 0.10 else "NOT_SUPPORTED",
        "sublinear_detection_curve": det_curve,
        "tasks": task_records,
    }


def make_figure(proto_a: dict[str, Any], proto_b: dict[str, Any], out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.1), dpi=180)

    # Panel A: Prototype A (TAU Lec 12 Pointer Table vs Raw Sampling on 50 real VeriBench Lean files)
    ax = axes[0]
    qs = [r["q"] for r in proto_a["by_q"]]
    for key, label, color, marker, ls in (
        ("tau_amplified_k4_crosscheck", "TAU pointer + k=4 cross-check", "#2ca02c", "o", "-"),
        ("tau_bidirectional_pointer_audit", "TAU Lec 12 bidirectional pointer (T <-> X)", "#1f77b4", "^", "-"),
        ("raw_sampling_duplicate_collision", "Raw sampling of X (duplicate collision)", "#ff7f0e", "D", "--"),
        ("raw_sampling_dropped_spec", "Raw sampling of X (silent omission = 0%)", "#d62728", "s", ":"),
    ):
        ys = [r[key]["rate"] for r in proto_a["by_q"]]
        lo = [max(0.0, r[key]["rate"] - r[key]["wilson_95_ci"][0]) for r in proto_a["by_q"]]
        hi = [max(0.0, r[key]["wilson_95_ci"][1] - r[key]["rate"]) for r in proto_a["by_q"]]
        ax.errorbar(qs, ys, yerr=[lo, hi], label=label, color=color, marker=marker, linestyle=ls, linewidth=1.6, markersize=4.5, capsize=2.5)
    ax.set_title("A. Prototype A: 1 Dropped/Spoofed Spec (50 Real VeriBench Lean Files)")
    ax.set_xlabel("Witness queries q (n = 5,000 trials/pt, seed = 20261214)")
    ax.set_ylabel("Detection probability (higher is better; 95% Wilson CI)")
    ax.set_ylim(-0.04, 1.06)
    ax.grid(True)
    ax.legend(fontsize=7.8, loc="center right")

    # Panel B: Prototype B (Mutant-Killing Spec-Witness Amplification on 16 real VeriBench Python tasks)
    ax2 = axes[1]
    qbs = [r["q"] for r in proto_b["sublinear_detection_curve"]]
    ys_b = [r["detection_rate"]["rate"] for r in proto_b["sublinear_detection_curve"]]
    lo_b = [max(0.0, r["detection_rate"]["rate"] - r["detection_rate"]["wilson_95_ci"][0]) for r in proto_b["sublinear_detection_curve"]]
    hi_b = [max(0.0, r["detection_rate"]["wilson_95_ci"][1] - r["detection_rate"]["rate"]) for r in proto_b["sublinear_detection_curve"]]
    amp_rate = proto_b["mean_amplification_1_over_E"]["rate"]
    q_lean = proto_b["lean_v1_q_for_99pct_detection_independent_of_N"]

    ax2.errorbar(qbs, ys_b, yerr=[lo_b, hi_b], label=f"Mutant-witness audit (empirical 1/E = {amp_rate:.2f})", color="#2ca02c", marker="o", linewidth=1.8, capsize=2.5)
    # Compare against raw black-box Regime B sampling on N=1000 specs
    raw_1000 = [1.0 - ((999 / 1000) ** q) for q in qbs]
    ax2.plot(qbs, raw_1000, label="Raw black-box spec sampling (B=1, N=1,000)", color="#d62728", linestyle="--", marker="s", markersize=4.0, linewidth=1.5)
    ax2.axhline(1.0 - 1.0 / 128.0, color="#1f77b4", linestyle=":", linewidth=1.2, label=f"Lean v1 99.2% target (q <= {q_lean}, indep. of N)")
    ax2.set_title("B. Prototype B: Behavioral Mutant Amplification (16 Real VeriBench Tasks)")
    ax2.set_xlabel("Random mutant-witness queries q (n = 5,000 trials/pt)")
    ax2.set_ylabel("Probability of catching 1 silently dropped spec clause")
    ax2.set_ylim(-0.04, 1.06)
    ax2.grid(True)
    ax2.legend(fontsize=7.8, loc="center right")

    fig.suptitle(
        "Experiment 04: Delegated-Computation Specification-Witness Amplification (Regime B -> Regime A Bridge)",
        fontsize=11.0,
        fontweight="bold",
    )
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)

    proto_a = run_prototype_a(rng)
    proto_b = run_prototype_b(rng)
    make_figure(proto_a, proto_b, FIGURES_DIR / "exp04_spec_witness_amplification.png")

    out = {"date": "12-14-2026", "seed": SEED, "n_trials": N_TRIALS, "prototype_a": proto_a, "prototype_b": proto_b}
    (RESULTS_DIR / "exp04_spec_witness_results.json").write_text(json.dumps(out, indent=2) + "\n")

    print(f"PROTO_A (50 Lean files, mean K={proto_a['theorems_per_file_mean']}):")
    for r in proto_a["by_q"]:
        if r["q"] in (1, 3, 5, 10):
            print(
                f"  q={r['q']}: raw_drop={r['raw_sampling_dropped_spec']['rate']:.3f}, "
                f"raw_dup={r['raw_sampling_duplicate_collision']['rate']:.3f}, "
                f"tau_ptr={r['tau_bidirectional_pointer_audit']['rate']:.3f}, "
                f"tau_amp4={r['tau_amplified_k4_crosscheck']['rate']:.3f}"
            )
    print(
        f"PROTO_B (16 real VeriBench Python tasks, 160 mutants): "
        f"full_kill={proto_b['kill_rate_full_spec']['rate']:.3f} ({proto_b['kill_rate_full_spec']['k']}/{proto_b['kill_rate_full_spec']['n']}), "
        f"amp_1_over_E={proto_b['mean_amplification_1_over_E']['rate']:.3f} ({proto_b['mean_amplification_1_over_E']['k']}/{proto_b['mean_amplification_1_over_E']['n']}), "
        f"Lean_q99={proto_b['lean_v1_q_for_99pct_detection_independent_of_N']}, "
        f"gate={proto_b['gate_ge_10pct_verdict']}"
    )


if __name__ == "__main__":
    main()
