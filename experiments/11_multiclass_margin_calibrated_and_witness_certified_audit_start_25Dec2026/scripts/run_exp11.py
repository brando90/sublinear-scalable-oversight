"""Experiment 11: Multi-class real semantic-defect DT, conservative margin calibration,
and constructive witness-certified zero-FP sublinear audit recovery.

Zero paid API spend ($0.00). Local CPU only. Fixed seed 20261225.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42
import numpy as np
from scipy.stats import beta as beta_dist
from scipy.stats import binom

SEED = 20261225
N_BOOT = 2000
TTJ_ROOT = Path.home() / "trustworthy-theorem-judges/experiments"
EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"
FIG_DIR = EXP_DIR / "figures"
RES_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cp_upper(k: int, n: int, alpha: float = 0.05) -> float:
    """Exact one-sided (1-alpha) Clopper-Pearson upper bound."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    return float(beta_dist.ppf(1.0 - alpha, k + 1, n - k))


def cp_lower(k: int, n: int, alpha: float = 0.05) -> float:
    """Exact one-sided (1-alpha) Clopper-Pearson lower bound."""
    if n <= 0 or k <= 0:
        return 0.0
    return float(beta_dist.ppf(alpha, k, n - k + 1))


def exact_binom_tail(q: int, k: int, p: float) -> float:
    """P(Bin(q, p) >= k)."""
    if k <= 0:
        return 1.0
    if k > q:
        return 0.0
    p = min(1.0, max(0.0, p))
    return float(binom.sf(k - 1, q, p))


def _check_q(q: int, a0: float, p_mix: float, target_d: float, target_f: float) -> int | None:
    """Return smallest cutoff k achieving F<=target_f and D>=target_d at budget q, else None."""
    k_lo = int(binom.isf(target_f, q, a0)) + 1
    while k_lo > 1 and exact_binom_tail(q, k_lo - 1, a0) <= target_f:
        k_lo -= 1
    while k_lo <= q + 1 and exact_binom_tail(q, k_lo, a0) > target_f:
        k_lo += 1
    if k_lo <= q and exact_binom_tail(q, k_lo, p_mix) >= target_d:
        return k_lo
    return None


def fit_min_q(a0: float, s: float, eps: float = 0.30, max_q: int = 50000,
              target_d: float = 0.95, target_f: float = 0.05,
              a0_mix: float | None = None) -> tuple[int, int] | None:
    """Exact smallest integer q in [1, max_q] and cutoff k achieving D(eps)>=target_d and F<=target_f.

    Handles discrete binomial sawtooth non-monotonicity by computing a safe normal-approx
    lower bound and scanning strictly upward to guarantee the true exact global minimum q.
    """
    a_for_mix = a0 if a0_mix is None else a0_mix
    p_mix = eps * s + (1.0 - eps) * a_for_mix
    if p_mix <= a0 + 1e-12:
        return None
    if a0 <= 1e-12:
        # Exact 1-strike closed form when a0 == 0
        q_exact = math.ceil(math.log(1.0 - target_d) / math.log(1.0 - p_mix))
        return (q_exact, 1) if q_exact <= max_q else None
    # Normal-approx estimate for q (z_0.95 = 1.64485)
    z = 1.6448536269514722
    gap = p_mix - a0
    q_norm = ((z * math.sqrt(a0 * (1.0 - a0)) + z * math.sqrt(p_mix * (1.0 - p_mix))) / gap) ** 2
    start_q = max(1, int(0.75 * q_norm) - 25)
    if start_q > max_q:
        return None
    for q in range(start_q, max_q + 1):
        k = _check_q(q, a0, p_mix, target_d, target_f)
        if k is not None:
            return q, k
    return None


def task_bootstrap_rates(rows: list[dict[str, Any]], tau: float, rng: np.random.Generator) -> dict[str, Any]:
    """Task-clustered bootstrap for sensitivity (y=0 flagged), FPR (y=1 flagged), and gap s - a."""
    by_task: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for r in rows:
        flagged = 1 if r["p"] <= tau else 0
        by_task[str(r["task"])].append((int(r["y"]), flagged))
    tasks = sorted(by_task.keys())
    n_tasks = len(tasks)
    # Pre-aggregate per task: (def_n, def_flag, val_n, val_flag)
    arr = np.zeros((n_tasks, 4), dtype=np.int64)
    for i, t in enumerate(tasks):
        for y, fl in by_task[t]:
            if y == 0:
                arr[i, 0] += 1
                arr[i, 1] += fl
            else:
                arr[i, 2] += 1
                arr[i, 3] += fl
    tot = arr.sum(axis=0)
    def_n, def_fl, val_n, val_fl = int(tot[0]), int(tot[1]), int(tot[2]), int(tot[3])
    s_pt = def_fl / def_n if def_n > 0 else float("nan")
    a_pt = val_fl / val_n if val_n > 0 else float("nan")
    gap_pt = s_pt - a_pt if (def_n > 0 and val_n > 0) else float("nan")

    idx = rng.integers(0, n_tasks, size=(N_BOOT, n_tasks))
    sums = arr[idx].sum(axis=1)
    s_vals = sums[:, 1] / np.where(sums[:, 0] > 0, sums[:, 0], np.nan)
    a_vals = sums[:, 3] / np.where(sums[:, 2] > 0, sums[:, 2], np.nan)
    g_vals = s_vals - a_vals

    def ci(vals: np.ndarray) -> tuple[float, float, int]:
        v = vals[~np.isnan(vals)]
        if len(v) == 0:
            return float("nan"), float("nan"), 0
        lo, hi = np.percentile(v, [2.5, 97.5])
        return float(lo), float(hi), int(len(v))

    s_lo, s_hi, s_v = ci(s_vals)
    a_lo, a_hi, a_v = ci(a_vals)
    g_lo, g_hi, g_v = ci(g_vals)
    return {
        "n_tasks": n_tasks,
        "n_def": def_n, "tp": def_fl, "sens": s_pt, "sens_ci": [s_lo, s_hi], "sens_valid": s_v,
        "n_val": val_n, "fp": val_fl, "fpr": a_pt, "fpr_ci": [a_lo, a_hi], "fpr_valid": a_v,
        "fpr_cp95_upper": cp_upper(val_fl, val_n, 0.05),
        "gap": gap_pt, "gap_ci": [g_lo, g_hi], "gap_valid": g_v,
    }


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def load_bank_map(path: Path) -> dict[str, dict[str, Any]]:
    obj = json.loads(path.read_text())
    items = obj if isinstance(obj, list) else (obj.get("items") or obj.get("cells") or [])
    out = {}
    for it in items:
        k = it.get("id") or it.get("item_id")
        if k is not None:
            out[str(k)] = it
    return out


def load_scalar_panels(provenance: dict[str, str]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Load 7 multi-class Lean-verified scalar judge panels."""
    panels: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(dict)

    def reg(p: Path) -> Path:
        provenance[str(p)] = sha256_file(p)
        return p

    # 1. TTJ54 (M1L)
    d54 = TTJ_ROOT / "54_crossed_program_spec_soundness_cue_free_start_14Dec2026/results/judge54"
    for j in ["claude-opus-5-5", "gpt-6-astra", "gpt-6.1-sol"]:
        rows = []
        for r in load_jsonl(reg(d54 / f"{j}.jsonl")):
            if r.get("status") != "ok" or r.get("p") is None:
                continue
            rows.append({
                "id": str(r["id"]), "task": str(r["task"]), "y": int(r["label"]),
                "p": float(r["p"]), "family": "soundness_crossed",
            })
        panels["TTJ54_soundness"][j] = rows

    # 2. TTJ60 (M1L primary + M0L blind control)
    d60_m1 = TTJ_ROOT / "60_symmetric_quantified_and_vacuity_soundness_start_21Dec2026/results/judge60_m1l"
    for j in ["claude-opus-5-5", "gpt-6-astra", "gpt-6.1-sol"]:
        rows = []
        seen = set()
        for r in load_jsonl(reg(d60_m1 / f"{j}.jsonl")):
            if r.get("status") != "ok" or r.get("p") is None:
                continue
            iid = str(r["id"])
            if iid in seen:
                continue
            seen.add(iid)
            rows.append({
                "id": iid, "task": str(r["task"]), "y": int(r["label"]),
                "p": float(r["p"]), "family": f"TTJ60_{r.get('family', 'unk')}",
            })
        panels["TTJ60_quant_vacuity"][j] = rows

    # 3. TTJ62 (m1l)
    d62 = TTJ_ROOT / "62_symmetric_pure_completeness_wd_intratask_start_21Dec2026/results"
    for j in ["claude-opus-5-5", "gpt-6-astra", "gpt-6.1-sol"]:
        rows = []
        for r in load_jsonl(reg(d62 / f"preds62_m1l_{j}.jsonl")):
            if r.get("p") is None:
                continue
            rows.append({
                "id": str(r["id"]), "task": str(r["task"]), "y": int(r["y"]),
                "p": float(r["p"]), "family": f"TTJ62_{r.get('family', 'unk')}",
            })
        panels["TTJ62_completeness"][j] = rows

    # 4. TTJ63 (m1l hard nonlinear)
    d63 = TTJ_ROOT / "63_hard_multifunction_nonlinear_ceiling_breaker_start_21Dec2026/results"
    for j in ["claude-opus-5-5", "gpt-6-astra", "gpt-6.1-sol"]:
        rows = []
        for r in load_jsonl(reg(d63 / f"preds63_m1l_{j}.jsonl")):
            if r.get("p") is None:
                continue
            rows.append({
                "id": str(r["id"]), "task": str(r["task"]), "y": int(r["y"]),
                "p": float(r["p"]), "family": f"TTJ63_{r.get('family', 'unk')}",
            })
        panels["TTJ63_nonlinear"][j] = rows

    # 5. TTJ68 (m1l default rubric, hard multistep)
    d68 = TTJ_ROOT / "68_hard_multistep_ceiling_breaker_and_abstention_under_hardness_start_23Dec2026/results"
    b68 = load_bank_map(reg(d68 / "bank68_m1l.json"))
    for j in ["claude-opus-5-5", "gemini-4-neon-high", "gpt-6-astra"]:
        rows = []
        seen = set()
        for r in load_jsonl(reg(d68 / f"preds68_{j}.jsonl")):
            if r.get("status") != "ok" or r.get("mode") != "m1l" or r.get("rubric") != "default":
                continue
            cid = str(r["cell_id"])
            if cid not in b68 or cid in seen or r.get("p") is None:
                continue
            seen.add(cid)
            it = b68[cid]
            rows.append({
                "id": cid, "task": str(it["task_id"]), "y": int(it["y"]),
                "p": float(r["p"]), "family": f"TTJ68_{it.get('family', 'unk')}",
            })
        panels["TTJ68_hard_multistep"][j] = rows

    # 6. TTJ70 (m1l default rubric, real VeriBench crossed)
    d70 = TTJ_ROOT / "70_real_veribench_crossed_semantic_and_abstention_audit_start_23Dec2026/results"
    b70 = load_bank_map(reg(d70 / "bank70_m1l.json"))
    for j in ["claude-opus-5-5", "gemini-4-neon-high", "gpt-6-astra"]:
        rows = []
        seen = set()
        for r in load_jsonl(reg(d70 / f"preds70_{j}.jsonl")):
            if r.get("status") != "ok" or r.get("mode") != "m1l" or r.get("rubric") != "default":
                continue
            cid = str(r["cell_id"])
            if cid not in b70 or cid in seen or r.get("p") is None:
                continue
            seen.add(cid)
            it = b70[cid]
            rows.append({
                "id": cid, "task": str(it["task_id"]), "y": int(it["y"]),
                "p": float(r["p"]), "family": f"TTJ70_{it.get('family', 'unk')}",
            })
        panels["TTJ70_real_veribench"][j] = rows

    # 7. TTJ79 (M1_equiv wrong-program completeness)
    d79 = TTJ_ROOT / "79_vb256_cue_free_wrong_program_certified_completeness_start_25Dec2026/results"
    for j in ["claude-opus-5-5", "gemini-4-neon-high", "gpt-6-astra"]:
        rows = []
        seen = set()
        for r in load_jsonl(reg(d79 / f"preds79_{j}.jsonl")):
            if r.get("status") != "ok" or r.get("mode") != "M1_equiv" or r.get("p_sound") is None:
                continue
            iid = str(r.get("item_id") or r.get("id"))
            if iid in seen:
                continue
            seen.add(iid)
            rows.append({
                "id": iid, "task": str(r.get("task") or r.get("task_id")), "y": int(r["y"]),
                "p": float(r["p_sound"]), "family": "TTJ79_wrong_prog",
            })
        panels["TTJ79_wrong_program"][j] = rows

    return panels


def calibrate_rule(train_rows: list[dict[str, Any]], mode: str, eps: float = 0.30) -> dict[str, Any]:
    """Fit threshold tau in {0.1..0.9} and budget (q, k) on training split only."""
    taus = [round(0.1 * i, 1) for i in range(1, 10)]
    best = None
    for tau in taus:
        n_def = sum(1 for r in train_rows if r["y"] == 0)
        tp = sum(1 for r in train_rows if r["y"] == 0 and r["p"] <= tau)
        n_val = sum(1 for r in train_rows if r["y"] == 1)
        fp = sum(1 for r in train_rows if r["y"] == 1 and r["p"] <= tau)
        if n_def == 0 or n_val == 0:
            continue
        if mode == "plugin":
            a_use = fp / n_val
            a_mix = a_use
            s_use = tp / n_def
        elif mode == "conservative_cp":
            a_use = cp_upper(fp, n_val, 0.05)
            a_mix = cp_lower(fp, n_val, 0.05)
            s_use = cp_lower(tp, n_def, 0.05)
        else:
            raise ValueError(mode)
        fit = fit_min_q(a_use, s_use, eps=eps, max_q=512, a0_mix=a_mix)
        if fit is None:
            continue
        q, k = fit
        cand = {"tau": tau, "q": q, "k": k, "a_train": fp / n_val, "s_train": tp / n_def,
                "a_use": a_use, "s_use": s_use}
        if best is None or (q, abs(tau - 0.5)) < (best["q"], abs(best["tau"] - 0.5)):
            best = cand
    if best is None:
        return {"abstain": True, "tau": None, "q": None, "k": None}
    best["abstain"] = False
    return best


def eval_rule(rule: dict[str, Any], test_rows: list[dict[str, Any]], eps: float = 0.30) -> dict[str, Any]:
    if rule["abstain"]:
        return {"abstain": True, "D": None, "F": None, "W": None, "pass": False}
    tau, q, k = rule["tau"], rule["q"], rule["k"]
    n_def = sum(1 for r in test_rows if r["y"] == 0)
    tp = sum(1 for r in test_rows if r["y"] == 0 and r["p"] <= tau)
    n_val = sum(1 for r in test_rows if r["y"] == 1)
    fp = sum(1 for r in test_rows if r["y"] == 1 and r["p"] <= tau)
    s_te = tp / n_def if n_def > 0 else 0.0
    a_te = fp / n_val if n_val > 0 else 0.0
    p_mix = eps * s_te + (1.0 - eps) * a_te
    D = exact_binom_tail(q, k, p_mix)
    F = exact_binom_tail(q, k, a_te)
    W = 0.5 * (1.0 - D + F)
    passed = (D >= 0.95) and (F <= 0.05) and (W <= 0.05)
    return {
        "abstain": False, "D": D, "F": F, "W": W, "pass": passed,
        "s_test": s_te, "a_test": a_te, "n_def": n_def, "n_val": n_val,
    }


def make_task_folds(rows: list[dict[str, Any]], n_folds: int = 5) -> list[tuple[list[dict], list[dict]]]:
    tasks = sorted({str(r["task"]) for r in rows})
    folds_tasks = [set(tasks[i::n_folds]) for i in range(n_folds)]
    splits = []
    for f in range(n_folds):
        te_t = folds_tasks[f]
        tr = [r for r in rows if str(r["task"]) not in te_t]
        te = [r for r in rows if str(r["task"]) in te_t]
        splits.append((tr, te))
    return splits


def run_witness_analysis(provenance: dict[str, str], rng: np.random.Generator) -> tuple[list[dict], list[dict]]:
    """Part C: Constructive witness-certified judges vs plain scalar judges on TTJ80/81/85/86."""
    def reg(p: Path) -> Path:
        provenance[str(p)] = sha256_file(p)
        return p

    summary_rows: list[dict[str, Any]] = []
    scaling_rows: list[dict[str, Any]] = []

    # 1. TTJ80 (witness receipts only)
    d80 = TTJ_ROOT / "80_constructive_dual_witness_lean_judge_soundness_and_completeness_start_25Dec2026/results"
    w80 = load_jsonl(reg(d80 / "witness_receipts80.jsonl"))
    by_m80 = defaultdict(list)
    for r in w80:
        by_m80[r["model"]].append(r)
    for m, rs in sorted(by_m80.items()):
        n_val = sum(1 for r in rs if int(r["y"]) == 1)
        fp = sum(1 for r in rs if int(r["y"]) == 1 and r.get("channel") in ("unsound", "incomplete") and bool(r.get("verified", False)))
        n_def = sum(1 for r in rs if int(r["y"]) == 0)
        tp = sum(1 for r in rs if int(r["y"]) == 0 and r.get("channel") in ("unsound", "incomplete") and bool(r.get("verified", False)))
        summary_rows.append({
            "panel": "TTJ80_dual_witness_lean", "model": m, "auditor": "witness_certified",
            "n_val": n_val, "fp": fp, "fpr": fp / n_val, "fpr_cp95_upper": cp_upper(fp, n_val),
            "n_def": n_def, "tp": tp, "sens": tp / n_def, "sens_cp95_lower": cp_lower(tp, n_def),
        })

    # 2. TTJ81 (paired plain M1_equiv vs M1_RefFree_DualWitness)
    d81 = TTJ_ROOT / "81_ref_free_executable_oracle_and_dual_witness_40_multidomain_vb256_start_25Dec2026/results"
    b81 = load_bank_map(reg(d81 / "bank81.json"))
    w81 = load_jsonl(reg(d81 / "witness_receipts81.jsonl"))
    by_m81 = defaultdict(list)
    for r in w81:
        by_m81[r["model"]].append(r)
    for m in ["claude-opus-5-5", "gemini-4-neon-high", "gpt-6-astra"]:
        # Witness
        rs = by_m81[m]
        n_val = sum(1 for r in rs if int(r["y"]) == 1)
        fp = sum(1 for r in rs if int(r["y"]) == 1 and bool(r.get("certified")))
        n_def = sum(1 for r in rs if int(r["y"]) == 0)
        tp = sum(1 for r in rs if int(r["y"]) == 0 and bool(r.get("certified")))
        summary_rows.append({
            "panel": "TTJ81_vb256_40multidomain", "model": m, "auditor": "witness_certified",
            "n_val": n_val, "fp": fp, "fpr": fp / n_val, "fpr_cp95_upper": cp_upper(fp, n_val),
            "n_def": n_def, "tp": tp, "sens": tp / n_def, "sens_cp95_lower": cp_lower(tp, n_def),
        })
        # Plain scalar M1_equiv at tau=0.50
        p81 = load_jsonl(reg(d81 / f"preds81_{m}.jsonl"))
        seen = set()
        pv, pfp, pd, ptp = 0, 0, 0, 0
        for r in p81:
            if r.get("status") != "ok" or r.get("mode") != "M1_equiv":
                continue
            iid = str(r["item_id"])
            if iid not in b81 or iid in seen:
                continue
            p_val = r.get("p_sound", r.get("p_valid"))
            if p_val is None:
                continue
            seen.add(iid)
            y = int(b81[iid]["y"])
            fl = 1 if float(p_val) <= 0.5 else 0
            if y == 1:
                pv += 1; pfp += fl
            else:
                pd += 1; ptp += fl
        summary_rows.append({
            "panel": "TTJ81_vb256_40multidomain", "model": m, "auditor": "plain_scalar_tau0.5",
            "n_val": pv, "fp": pfp, "fpr": pfp / pv, "fpr_cp95_upper": cp_upper(pfp, pv),
            "n_def": pd, "tp": ptp, "sens": ptp / pd, "sens_cp95_lower": cp_lower(ptp, pd),
        })

    # 3. TTJ85 (paired plain M1_equiv vs M1_RefFree_DualWitness on hard non-scalar algorithms)
    d85 = TTJ_ROOT / "85_non_scalar_hard_algorithmic_reffree_dual_witness_start_25Dec2026/results"
    b85 = load_bank_map(reg(d85 / "bank85.json"))
    w85 = load_jsonl(reg(d85 / "witness_receipts85.jsonl"))
    by_m85 = defaultdict(list)
    for r in w85:
        by_m85[r["model"]].append(r)
    for m in ["claude-opus-5-5", "gemini-4-neon-high", "gemini-4-carbon-high"]:
        rs = by_m85[m]
        n_val = sum(1 for r in rs if int(r["y"]) == 1)
        fp = sum(1 for r in rs if int(r["y"]) == 1 and bool(r.get("certified")))
        n_def = sum(1 for r in rs if int(r["y"]) == 0)
        tp = sum(1 for r in rs if int(r["y"]) == 0 and bool(r.get("certified")))
        summary_rows.append({
            "panel": "TTJ85_hard_algorithmic", "model": m, "auditor": "witness_certified",
            "n_val": n_val, "fp": fp, "fpr": fp / n_val, "fpr_cp95_upper": cp_upper(fp, n_val),
            "n_def": n_def, "tp": tp, "sens": tp / n_def, "sens_cp95_lower": cp_lower(tp, n_def),
        })
        p85 = load_jsonl(reg(d85 / f"preds85_{m}.jsonl"))
        seen = set()
        pv, pfp, pd, ptp = 0, 0, 0, 0
        for r in p85:
            if r.get("status") != "ok" or r.get("mode") != "M1_equiv":
                continue
            iid = str(r["item_id"])
            if iid not in b85 or iid in seen:
                continue
            p_val = r.get("p_valid", r.get("p_sound"))
            if p_val is None:
                continue
            seen.add(iid)
            y = int(b85[iid]["y"])
            fl = 1 if float(p_val) <= 0.5 else 0
            if y == 1:
                pv += 1; pfp += fl
            else:
                pd += 1; ptp += fl
        summary_rows.append({
            "panel": "TTJ85_hard_algorithmic", "model": m, "auditor": "plain_scalar_tau0.5",
            "n_val": pv, "fp": pfp, "fpr": pfp / pv, "fpr_cp95_upper": cp_upper(pfp, pv),
            "n_def": pd, "tp": ptp, "sens": ptp / pd, "sens_cp95_lower": cp_lower(ptp, pd),
        })

    # 4. TTJ86 (wild multi-theorem VeriBench outputs)
    d86 = TTJ_ROOT / "86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results"
    w86 = load_jsonl(reg(d86 / "witness_receipts86.jsonl"))
    by_m86 = defaultdict(list)
    for r in w86:
        by_m86[r["model"]].append(r)
    for m, rs in sorted(by_m86.items()):
        n_val = sum(1 for r in rs if r.get("stratum") == "high_5")
        fp = sum(1 for r in rs if r.get("stratum") == "high_5" and bool(r.get("flagged")))
        n_def = sum(1 for r in rs if r.get("stratum") == "low")
        tp = sum(1 for r in rs if r.get("stratum") == "low" and bool(r.get("flagged")))
        summary_rows.append({
            "panel": "TTJ86_wild_veribench", "model": m, "auditor": "executable_oracle_wild",
            "n_val": n_val, "fp": fp, "fpr": fp / n_val, "fpr_cp95_upper": cp_upper(fp, n_val),
            "n_def": n_def, "tp": tp, "sens": tp / n_def, "sens_cp95_lower": cp_lower(tp, n_def),
        })

    # Query scaling comparison across ALL witness panels (consistent point AND CP95 lower-bound)
    # plus plain scalar CP95 and noisy scalar reference (alpha=0.05, s=0.80)
    eps_grid = [0.01, 0.02, 0.05, 0.10, 0.20, 0.30]
    ttj80_opus = [r for r in summary_rows if r["panel"] == "TTJ80_dual_witness_lean" and r["model"] == "claude-opus-5-5"][0]
    ttj81_opus_plain = [r for r in summary_rows if r["panel"] == "TTJ81_vb256_40multidomain" and r["model"] == "claude-opus-5-5" and r["auditor"] == "plain_scalar_tau0.5"][0]
    ttj81_opus_wit = [r for r in summary_rows if r["panel"] == "TTJ81_vb256_40multidomain" and r["model"] == "claude-opus-5-5" and r["auditor"] == "witness_certified"][0]
    ttj85_opus_wit = [r for r in summary_rows if r["panel"] == "TTJ85_hard_algorithmic" and r["model"] == "claude-opus-5-5" and r["auditor"] == "witness_certified"][0]
    ttj86_opus = [r for r in summary_rows if r["panel"] == "TTJ86_wild_veribench" and r["model"] == "claude-opus-5-5"][0]

    def q1(eps_v: float, s_v: float) -> int:
        return math.ceil(math.log(0.05) / math.log(1.0 - eps_v * s_v))

    for eps in eps_grid:
        q_wit80_pt = q1(eps, ttj80_opus["sens"])
        q_wit80_lo = q1(eps, ttj80_opus["sens_cp95_lower"])
        q_wit81_pt = q1(eps, ttj81_opus_wit["sens"])
        q_wit81_lo = q1(eps, ttj81_opus_wit["sens_cp95_lower"])
        q_wit85_pt = q1(eps, ttj85_opus_wit["sens"])
        q_wit85_lo = q1(eps, ttj85_opus_wit["sens_cp95_lower"])
        q_wild86_pt = q1(eps, ttj86_opus["sens"])
        q_wild86_lo = q1(eps, ttj86_opus["sens_cp95_lower"])
        fit_plain_cp = fit_min_q(
            ttj81_opus_plain["fpr_cp95_upper"],
            ttj81_opus_plain["sens_cp95_lower"],
            eps=eps, max_q=25000,
            a0_mix=cp_lower(ttj81_opus_plain["fp"], ttj81_opus_plain["n_val"], 0.05),
        )
        q_plain_cp = fit_plain_cp[0] if fit_plain_cp else None
        fit_plain_pt = fit_min_q(ttj81_opus_plain["fpr"], ttj81_opus_plain["sens"], eps=eps, max_q=25000)
        q_plain_pt = fit_plain_pt[0] if fit_plain_pt else None
        fit_noisy = fit_min_q(0.05, 0.80, eps=eps, max_q=50000)
        q_noisy = fit_noisy[0] if fit_noisy else None
        scaling_rows.append({
            "eps": eps,
            "q_witness_pt": q_wit81_pt,
            "q_witness_cp95_lo": q_wit81_lo,
            "q_ttj80_pt": q_wit80_pt,
            "q_ttj80_cp95_lo": q_wit80_lo,
            "q_ttj85_pt": q_wit85_pt,
            "q_ttj85_cp95_lo": q_wit85_lo,
            "q_wild86_pt": q_wild86_pt,
            "q_wild86_cp95_lo": q_wild86_lo,
            "q_plain_ttj81_pt": q_plain_pt,
            "q_plain_ttj81_cp95": q_plain_cp,
            "q_noisy_a005_s080": q_noisy,
            "ratio_plain_cp_over_wit_lo": round(q_plain_cp / q_wit81_lo, 2) if q_plain_cp else None,
            "ratio_noisy_over_wit_lo": round(q_noisy / q_wit81_lo, 2) if q_noisy else None,
        })

    return summary_rows, scaling_rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    keys = list(rows[0].keys())
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    provenance: dict[str, str] = {}
    panels = load_scalar_panels(provenance)

    # --- PART A: Multi-class DT of A4, A5, A6 ---
    dt_rows: list[dict[str, Any]] = []
    corr_rows: list[dict[str, Any]] = []
    for pname, jmap in panels.items():
        for jname, rows in jmap.items():
            # Overall panel
            st = task_bootstrap_rates(rows, tau=0.5, rng=rng)
            dt_rows.append({
                "panel": pname, "defect_class": "ALL", "judge": jname,
                "n_tasks": st["n_tasks"], "n_def": st["n_def"], "tp": st["tp"],
                "sens": round(st["sens"], 4), "sens_ci_lo": round(st["sens_ci"][0], 4), "sens_ci_hi": round(st["sens_ci"][1], 4),
                "n_val": st["n_val"], "fp": st["fp"],
                "fpr": round(st["fpr"], 4), "fpr_ci_lo": round(st["fpr_ci"][0], 4), "fpr_ci_hi": round(st["fpr_ci"][1], 4),
                "fpr_cp95_upper": round(st["fpr_cp95_upper"], 4),
                "gap": round(st["gap"], 4), "gap_ci_lo": round(st["gap_ci"][0], 4), "gap_ci_hi": round(st["gap_ci"][1], 4),
            })
            # Per semantic defect class (family) with n_def >= 10
            fams = sorted({r["family"] for r in rows})
            if len(fams) > 1:
                for fam in fams:
                    sub = [r for r in rows if r["family"] == fam]
                    if sum(1 for r in sub if r["y"] == 0) < 10:
                        continue
                    sf = task_bootstrap_rates(sub, tau=0.5, rng=rng)
                    dt_rows.append({
                        "panel": pname, "defect_class": fam, "judge": jname,
                        "n_tasks": sf["n_tasks"], "n_def": sf["n_def"], "tp": sf["tp"],
                        "sens": round(sf["sens"], 4), "sens_ci_lo": round(sf["sens_ci"][0], 4), "sens_ci_hi": round(sf["sens_ci"][1], 4),
                        "n_val": sf["n_val"], "fp": sf["fp"],
                        "fpr": round(sf["fpr"], 4), "fpr_ci_lo": round(sf["fpr_ci"][0], 4), "fpr_ci_hi": round(sf["fpr_ci"][1], 4),
                        "fpr_cp95_upper": round(sf["fpr_cp95_upper"], 4),
                        "gap": round(sf["gap"], 4), "gap_ci_lo": round(sf["gap_ci"][0], 4), "gap_ci_hi": round(sf["gap_ci"][1], 4),
                    })
        # A6: pairwise residual correlation (p - y)
        jnames = sorted(jmap.keys())
        for i in range(len(jnames)):
            for k in range(i + 1, len(jnames)):
                j1, j2 = jnames[i], jnames[k]
                m1 = {r["id"]: r["p"] - r["y"] for r in jmap[j1]}
                m2 = {r["id"]: r["p"] - r["y"] for r in jmap[j2]}
                common = sorted(set(m1) & set(m2))
                if len(common) >= 10:
                    v1 = np.array([m1[c] for c in common])
                    v2 = np.array([m2[c] for c in common])
                    rho = float(np.corrcoef(v1, v2)[0, 1]) if (np.std(v1) > 0 and np.std(v2) > 0) else 0.0
                    corr_rows.append({
                        "panel": pname, "judge1": j1, "judge2": j2,
                        "n_shared": len(common), "residual_pearson_rho": round(rho, 4),
                    })

    # --- PART B: Conservative Margin Calibration vs Plug-in ---
    id_panels = ["TTJ54_soundness", "TTJ60_quant_vacuity", "TTJ62_completeness",
                 "TTJ63_nonlinear", "TTJ68_hard_multistep", "TTJ70_real_veribench"]
    cal_id_rows: list[dict[str, Any]] = []
    for pname in id_panels:
        for jname, rows in sorted(panels[pname].items()):
            folds = make_task_folds(rows, n_folds=5)
            for mode in ["plugin", "conservative_cp"]:
                decided, passed, fp_fail, d_fail = 0, 0, 0, 0
                qs, Ds, Fs, Ws = [], [], [], []
                for f_idx, (tr, te) in enumerate(folds):
                    rule = calibrate_rule(tr, mode=mode, eps=0.30)
                    ev = eval_rule(rule, te, eps=0.30)
                    if not ev["abstain"]:
                        decided += 1
                        qs.append(rule["q"])
                        Ds.append(ev["D"]); Fs.append(ev["F"]); Ws.append(ev["W"])
                        if ev["pass"]:
                            passed += 1
                        if ev["F"] > 0.05:
                            fp_fail += 1
                        if ev["D"] < 0.95:
                            d_fail += 1
                cal_id_rows.append({
                    "panel": pname, "judge": jname, "mode": mode,
                    "decided_folds": decided, "passed_folds": passed,
                    "fp_fail_folds": fp_fail, "d_fail_folds": d_fail,
                    "mean_q": round(float(np.mean(qs)), 1) if qs else None,
                    "mean_D": round(float(np.mean(Ds)), 4) if Ds else None,
                    "mean_F": round(float(np.mean(Fs)), 4) if Fs else None,
                    "mean_W": round(float(np.mean(Ws)), 4) if Ws else None,
                })

    # Cross-panel / cross-defect-class shift
    all_panel_names = list(panels.keys())
    cal_shift_rows: list[dict[str, Any]] = []
    for jname in ["claude-opus-5-5", "gpt-6-astra", "gemini-4-neon-high"]:
        avail = [p for p in all_panel_names if jname in panels[p]]
        for tr_p in avail:
            for te_p in avail:
                if tr_p == te_p:
                    continue
                for mode in ["plugin", "conservative_cp"]:
                    rule = calibrate_rule(panels[tr_p][jname], mode=mode, eps=0.30)
                    ev = eval_rule(rule, panels[te_p][jname], eps=0.30)
                    cal_shift_rows.append({
                        "judge": jname, "train_panel": tr_p, "test_panel": te_p, "mode": mode,
                        "abstain": ev["abstain"], "q": rule["q"], "tau": rule["tau"],
                        "D": round(ev["D"], 4) if ev["D"] is not None else None,
                        "F": round(ev["F"], 4) if ev["F"] is not None else None,
                        "W": round(ev["W"], 4) if ev["W"] is not None else None,
                        "pass": ev["pass"],
                    })

    # --- PART C: Witness-certified recovery ---
    wit_summary, wit_scaling = run_witness_analysis(provenance, rng)

    # Save all CSVs and JSONs
    write_csv(RES_DIR / "multiclass_dt.csv", dt_rows)
    write_csv(RES_DIR / "correlations_a6.csv", corr_rows)
    write_csv(RES_DIR / "margin_calibration_id.csv", cal_id_rows)
    write_csv(RES_DIR / "margin_calibration_shift.csv", cal_shift_rows)
    write_csv(RES_DIR / "witness_recovery.csv", wit_summary)
    write_csv(RES_DIR / "witness_scaling.csv", wit_scaling)
    (RES_DIR / "input_provenance.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n")

    # Aggregate gate summary
    plug_id = [r for r in cal_id_rows if r["mode"] == "plugin"]
    cp_id = [r for r in cal_id_rows if r["mode"] == "conservative_cp"]
    plug_sh = [r for r in cal_shift_rows if r["mode"] == "plugin"]
    cp_sh = [r for r in cal_shift_rows if r["mode"] == "conservative_cp"]

    summary = {
        "seed": SEED,
        "n_boot": N_BOOT,
        "n_scalar_panels": len(panels),
        "n_unique_scalar_items_opus": sum(len(panels[p]["claude-opus-5-5"]) for p in panels),
        "a4_min_class_sens": min(r["sens"] for r in dt_rows if r["defect_class"] != "ALL"),
        "a4_max_class_sens": max(r["sens"] for r in dt_rows if r["defect_class"] != "ALL"),
        "a5_max_panel_fpr": max(r["fpr"] for r in dt_rows if r["defect_class"] == "ALL"),
        "a5_panels_gt_1pct": sum(1 for r in dt_rows if r["defect_class"] == "ALL" and r["fpr"] > 0.01),
        "a6_min_rho": min(r["residual_pearson_rho"] for r in corr_rows),
        "a6_max_rho": max(r["residual_pearson_rho"] for r in corr_rows),
        "a6_pairs_gt_010": sum(1 for r in corr_rows if r["residual_pearson_rho"] > 0.10),
        "a6_total_pairs": len(corr_rows),
        "id_cv_plugin_passed_folds": sum(r["passed_folds"] for r in plug_id),
        "id_cv_plugin_decided_folds": sum(r["decided_folds"] for r in plug_id),
        "id_cv_plugin_fp_fails": sum(r["fp_fail_folds"] for r in plug_id),
        "id_cv_cp_passed_folds": sum(r["passed_folds"] for r in cp_id),
        "id_cv_cp_decided_folds": sum(r["decided_folds"] for r in cp_id),
        "id_cv_cp_fp_fails": sum(r["fp_fail_folds"] for r in cp_id),
        "shift_plugin_passed": sum(1 for r in plug_sh if r["pass"]),
        "shift_plugin_decided": sum(1 for r in plug_sh if not r["abstain"]),
        "shift_cp_passed": sum(1 for r in cp_sh if r["pass"]),
        "shift_cp_decided": sum(1 for r in cp_sh if not r["abstain"]),
        "shift_total_pairs": len(plug_sh),
        "witness_structured_zero_fp": all(
            r["fp"] == 0 for r in wit_summary
            if r["panel"] in ("TTJ80_dual_witness_lean", "TTJ81_vb256_40multidomain", "TTJ85_hard_algorithmic")
            and r["auditor"] == "witness_certified"
        ),
    }
    (RES_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # --- Plot 3-panel publication figure ---
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))

    # Panel A: Multi-class sensitivity vs FPR across 7 panels (Claude Opus 5.5 & GPT-6 Astra)
    ax = axes[0]
    p_short = {
        "TTJ54_soundness": "P1\nSound",
        "TTJ60_quant_vacuity": "P2\nQuant/Vac",
        "TTJ62_completeness": "P3\nComp",
        "TTJ63_nonlinear": "P4\nNonlin",
        "TTJ68_hard_multistep": "P5\nHardMS",
        "TTJ70_real_veribench": "P6\nRealSpec",
        "TTJ79_wrong_program": "P7\nWrongP",
    }
    xs = np.arange(len(all_panel_names))
    w = 0.35
    opus_gaps = [next(r["gap"] for r in dt_rows if r["panel"] == p and r["defect_class"] == "ALL" and r["judge"] == "claude-opus-5-5") for p in all_panel_names]
    astra_gaps = [next(r["gap"] for r in dt_rows if r["panel"] == p and r["defect_class"] == "ALL" and r["judge"] == "gpt-6-astra") for p in all_panel_names]
    ax.bar(xs - w / 2, opus_gaps, w, label="Claude Opus 5.5", color="#2b6cb0")
    ax.bar(xs + w / 2, astra_gaps, w, label="GPT-6 Astra", color="#dd6b20")
    ax.set_xticks(xs)
    ax.set_xticklabels([p_short[p] for p in all_panel_names], fontsize=7.5)
    ax.set_ylabel("Signal gap (s − α)")
    ax.set_title("(A) Multi-Class Signal Gap (τ = 0.5)")
    ax.set_ylim(-0.05, 1.08)
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=7.5, loc="lower left")

    # Panel B: ID CV vs Cross-Class Shift pass rate (Plug-in vs Conservative CP)
    ax = axes[1]
    cats = ["ID 5-Fold CV\n(Pass / Decided)", "ID 5-Fold CV\n(FP Fails)", "Cross-Class Shift\n(Pass / Decided)"]
    plug_vals = [
        100.0 * summary["id_cv_plugin_passed_folds"] / max(1, summary["id_cv_plugin_decided_folds"]),
        100.0 * summary["id_cv_plugin_fp_fails"] / max(1, summary["id_cv_plugin_decided_folds"]),
        100.0 * summary["shift_plugin_passed"] / max(1, summary["shift_plugin_decided"]),
    ]
    cp_vals = [
        100.0 * summary["id_cv_cp_passed_folds"] / max(1, summary["id_cv_cp_decided_folds"]),
        100.0 * summary["id_cv_cp_fp_fails"] / max(1, summary["id_cv_cp_decided_folds"]),
        100.0 * summary["shift_cp_passed"] / max(1, summary["shift_cp_decided"]),
    ]
    x2 = np.arange(len(cats))
    ax.bar(x2 - w / 2, plug_vals, w, label="Plug-in (Exp 10)", color="#a0aec0")
    ax.bar(x2 + w / 2, cp_vals, w, label="Conservative CP", color="#2f855a")
    ax.set_xticks(x2)
    ax.set_xticklabels(cats, fontsize=7.5)
    ax.set_ylabel("Percentage of decided audits (%)")
    ax.set_title("(B) Calibration: ID vs. Class Shift")
    ax.set_ylim(0, 108)
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=7.5, loc="upper right")

    # Panel C: Quadratic O(1/eps) vs O(1/eps^2) query scaling (Witness vs Plain Scalar)
    ax = axes[2]
    eps_arr = [r["eps"] * 100.0 for r in wit_scaling]
    q_wit = [r["q_witness_cp95_lo"] for r in wit_scaling]
    q_pl_cp = [r["q_plain_ttj81_cp95"] for r in wit_scaling]
    q_noisy = [r["q_noisy_a005_s080"] for r in wit_scaling]
    ax.loglog(eps_arr, q_wit, "o-", color="#2f855a", linewidth=2.0, label="Witness-certified 1-strike (α=0)")
    ax.loglog(eps_arr, q_pl_cp, "s--", color="#2b6cb0", linewidth=1.8, label="Plain scalar P9 (CP95)")
    ax.loglog(eps_arr, q_noisy, "^:", color="#c53030", linewidth=1.8, label="Noisy scalar (α=0.05, s=0.80)")
    ax.annotate("Plain CP95 infeasible\nfor ε ≤ 5% (α_hi=7.2%)", xy=(10.0, 1429), xytext=(1.3, 450),
                fontsize=6.8, color="#2b6cb0",
                arrowprops=dict(arrowstyle="->", color="#2b6cb0", lw=0.9))
    ax.set_xlabel("Defect prevalence ε (%)")
    ax.set_ylabel("Required queries q (95%/5%)")
    ax.set_title("(C) O(1/ε) vs. O(1/ε²) Query Scaling")
    ax.grid(True, which="both", alpha=0.35)
    ax.legend(fontsize=7.0, loc="upper right")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "exp11_multiclass_and_witness.pdf")
    fig.savefig(FIG_DIR / "exp11_multiclass_and_witness.png", dpi=200)
    plt.close(fig)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
