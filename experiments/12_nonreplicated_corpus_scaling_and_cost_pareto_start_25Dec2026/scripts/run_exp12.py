"""Experiment 12: Non-replicated multi-scale real Lean 4 corpus dependency scaling
and finite-fleet hypergeometric asymmetric cost-model Pareto frontier.

Zero paid API spend ($0.00). Local CPU only. Fixed seed 20261225.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import time
from collections import deque
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42
import numpy as np
from scipy.stats import binom, hypergeom

SEED = 20261225
GOLD_ROOT = Path("/Users/brandomiranda/veribench/veribench_dataset/lean_src/veribench")
AGENT_ROOT = Path("/Users/brandomiranda/veribench/veribench_dataset/generated_agents")
EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"
FIG_DIR = EXP_DIR / "figures"
RES_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

DECL_RE = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)*(?:private\s+|protected\s+|noncomputable\s+|partial\s+|unsafe\s+)*"
    r"(theorem|lemma|def|abbrev|structure|inductive|class|axiom)\s+([A-Za-z_][A-Za-z0-9_'.]*)",
    re.M,
)
IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_']*\b")


def strip_lean_comments(text: str) -> str:
    """Depth-tracking Lean 4 comment stripper handling nested /- ... -/ and -- line comments."""
    out: list[str] = []
    i, n, depth = 0, len(text), 0
    while i < n:
        if depth == 0 and text[i:i + 2] == "--":
            while i < n and text[i] != "\n":
                i += 1
        elif text[i:i + 2] == "/-":
            depth += 1
            i += 2
        elif depth > 0 and text[i:i + 2] == "-/":
            depth -= 1
            i += 2
        else:
            if depth == 0:
                out.append(text[i])
            i += 1
    return "".join(out)


def split_top_level_assign(body: str) -> str:
    """Split theorem/lemma body at first top-level ':=' outside (), [], {} binders."""
    depth = 0
    i, n = 0, len(body)
    while i < n:
        c = body[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth = max(0, depth - 1)
        elif depth == 0 and body[i:i + 2] == ":=":
            return body[:i]
        i += 1
    return body


def parse_lean_file_specs(path: Path) -> dict[str, Any]:
    """Extract proof-stripped theorem statements and local def dependency cones."""
    raw = path.read_text(errors="replace")
    clean = strip_lean_comments(raw)
    matches = list(DECL_RE.finditer(clean))
    decls: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        kind = m.group(1)
        name = m.group(2)
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(clean)
        body = clean[start:end]
        # Strip proof body after top-level ':=' for theorem/lemma so only the spec statement is audited
        if kind in ("theorem", "lemma"):
            stmt = split_top_level_assign(body)
        else:
            stmt = body
        lines = max(1, stmt.count("\n") + 1)
        tokens = max(1, len(stmt.split()))
        decls.append({
            "kind": kind, "name": name, "text": stmt,
            "lines": lines, "tokens": tokens,
        })

    def_names = {d["name"] for d in decls if d["kind"] not in ("theorem", "lemma")}
    # Build intra-file lexical dependency graph among declarations
    adj: dict[str, set[str]] = {}
    for d in decls:
        refs = (set(IDENT_RE.findall(d["text"])) & def_names) - {d["name"]}
        adj[d["name"]] = refs

    decl_by_name = {d["name"]: d for d in decls}
    stmts = [d for d in decls if d["kind"] in ("theorem", "lemma")]
    cones = []
    max_out_deg = 0
    for st in stmts:
        # BFS over local definitions reachable from st
        visited = {st["name"]}
        q = deque(adj[st["name"]])
        max_out_deg = max(max_out_deg, len(adj[st["name"]]))
        while q:
            u = q.popleft()
            if u in visited:
                continue
            visited.add(u)
            max_out_deg = max(max_out_deg, len(adj.get(u, set())))
            for v in adj.get(u, set()):
                if v not in visited:
                    q.append(v)
        cone_decls = len(visited)
        cone_lines = sum(decl_by_name[u]["lines"] for u in visited if u in decl_by_name)
        cone_tokens = sum(decl_by_name[u]["tokens"] for u in visited if u in decl_by_name)
        cones.append({
            "name": st["name"],
            "cone_decls": cone_decls,
            "cone_lines": cone_lines,
            "cone_tokens": cone_tokens,
            "cone_set": visited,
        })

    return {
        "file": str(path.name),
        "n_decls": len(decls),
        "n_defs": len(def_names),
        "n_stmts": len(stmts),
        "total_lines": sum(d["lines"] for d in decls) or 1,
        "total_tokens": sum(d["tokens"] for d in decls) or 1,
        "max_out_deg": max_out_deg,
        "cones": cones,
    }


def corpus_hash(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.name.encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()


def run_part_a(rng: np.random.Generator) -> tuple[list[dict], dict[str, Any]]:
    gold_files = sorted(GOLD_ROOT.rglob("*.lean"))
    agent_files = sorted(AGENT_ROOT.rglob("*.lean"))

    t0 = time.perf_counter()
    gold_parsed = [parse_lean_file_specs(p) for p in gold_files]
    t_gold_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    agent_parsed = [parse_lean_file_specs(p) for p in agent_files]
    t_agent_ms = (time.perf_counter() - t1) * 1000.0

    # Non-replicated multi-scale nested corpora over distinct gold files
    scales = [16, 32, 64, 128, 256, 512, len(gold_parsed)]
    n_perms = 50
    q_audit = 30  # witness-certified 1-strike budget at eps=10%, s_lo=0.9632 (Exp 11)
    scale_rows: list[dict[str, Any]] = []

    for M in scales:
        n_decls_l, n_stmts_l, mean_b_l, mean_lines_l, mean_toks_l = [], [], [], [], []
        frac_read_l, uncached_l, cached_l, mod_audit_l, idx_audit_l, census_l = [], [], [], [], [], []
        max_deg_l = []
        n_rep = n_perms  # Always average 50 audit draws even at M = 896 (fixes single-draw noise)
        for _ in range(n_rep):
            if M == len(gold_parsed):
                sub = gold_parsed
            else:
                idx = rng.choice(len(gold_parsed), size=M, replace=False)
                sub = [gold_parsed[i] for i in idx]
            tot_decls = sum(f["n_decls"] for f in sub)
            all_cones = [(fi, c) for fi, f in enumerate(sub) for c in f["cones"]]
            tot_stmts = len(all_cones)
            if tot_stmts == 0 or tot_decls == 0:
                continue
            mean_b = float(np.mean([c["cone_decls"] for _, c in all_cones]))
            mean_lines = float(np.mean([c["cone_lines"] for _, c in all_cones]))
            mean_toks = float(np.mean([c["cone_tokens"] for _, c in all_cones]))
            max_deg = max(f["max_out_deg"] for f in sub)
            frac_read = mean_b / tot_decls

            # Compare 5 audit cost models at q_audit = 30 (capped at tot_stmts / M without replacement)
            q_eff = min(q_audit, tot_stmts)
            draw_idx = rng.choice(tot_stmts, size=q_eff, replace=False)
            uncached_reads = sum(all_cones[i][1]["cone_decls"] for i in draw_idx)
            # Cached: deduplicate (file_idx, decl_name) across the q_eff draws
            cached_set = {(all_cones[i][0], u) for i in draw_idx for u in all_cones[i][1]["cone_set"]}
            cached_reads = len(cached_set)
            # Hierarchical module-level audit without replacement (q_mod = min(q_audit, M))
            q_mod = min(q_audit, M)
            mod_idx = rng.choice(M, size=q_mod, replace=False)
            mod_reads = sum(sub[i]["n_decls"] for i in mod_idx)
            # Indexed audit charging full index build + auth cost C_idx = tot_decls + cached_reads
            idx_reads = tot_decls + cached_reads

            n_decls_l.append(tot_decls)
            n_stmts_l.append(tot_stmts)
            mean_b_l.append(mean_b)
            mean_lines_l.append(mean_lines)
            mean_toks_l.append(mean_toks)
            max_deg_l.append(max_deg)
            frac_read_l.append(frac_read)
            uncached_l.append(uncached_reads)
            cached_l.append(cached_reads)
            mod_audit_l.append(mod_reads)
            idx_audit_l.append(idx_reads)
            census_l.append(tot_decls)

        scale_rows.append({
            "M_files": M,
            "mean_N_decls": round(float(np.mean(n_decls_l)), 1),
            "mean_S_stmts": round(float(np.mean(n_stmts_l)), 1),
            "mean_cone_decls": round(float(np.mean(mean_b_l)), 2),
            "mean_cone_lines": round(float(np.mean(mean_lines_l)), 1),
            "mean_cone_tokens": round(float(np.mean(mean_toks_l)), 1),
            "max_out_deg_med": int(np.median(max_deg_l)),
            "per_query_corpus_frac": round(float(np.mean(frac_read_l)), 6),
            "per_query_frac_ci_lo": round(float(np.percentile(frac_read_l, 2.5)), 6),
            "per_query_frac_ci_hi": round(float(np.percentile(frac_read_l, 97.5)), 6),
            "reads_uncached_q30": round(float(np.mean(uncached_l)), 1),
            "reads_cached_q30": round(float(np.mean(cached_l)), 1),
            "reads_module_q30": round(float(np.mean(mod_audit_l)), 1),
            "reads_indexed_with_build": round(float(np.mean(idx_audit_l)), 1),
            "reads_full_census": round(float(np.mean(census_l)), 1),
        })

    # Log-log slope of per_query_corpus_frac vs M_files
    xs = np.log([r["M_files"] for r in scale_rows])
    ys = np.log([r["per_query_corpus_frac"] for r in scale_rows])
    slope = float(np.polyfit(xs, ys, 1)[0])

    agent_stmts = sum(f["n_stmts"] for f in agent_parsed)
    agent_decls = sum(f["n_decls"] for f in agent_parsed)
    agent_mean_b = float(np.mean([c["cone_decls"] for f in agent_parsed for c in f["cones"]])) if agent_stmts else 0.0

    meta = {
        "gold_files": len(gold_files),
        "gold_corpus_sha256": corpus_hash(gold_files),
        "gold_parse_ms": round(t_gold_ms, 1),
        "gold_total_decls": sum(f["n_decls"] for f in gold_parsed),
        "gold_total_stmts": sum(f["n_stmts"] for f in gold_parsed),
        "agent_files": len(agent_files),
        "agent_corpus_sha256": corpus_hash(agent_files),
        "agent_parse_ms": round(t_agent_ms, 1),
        "agent_total_decls": agent_decls,
        "agent_total_stmts": agent_stmts,
        "agent_mean_cone_decls": round(agent_mean_b, 2),
        "per_query_frac_loglog_slope": round(slope, 4),
    }
    return scale_rows, meta


def q_1strike_hypergeom(N: int, eps: float, s: float, target_d: float = 0.95) -> int | None:
    """Exact minimum without-replacement draws q <= N for 1-strike detection >= target_d, else None if infeasible."""
    B = max(1, int(math.floor(eps * N)))
    if s >= 1.0 - 1e-12:
        lo, hi = 1, N
        while lo < hi:
            mid = (lo + hi) // 2
            miss = float(hypergeom.pmf(0, N, B, mid))
            if 1.0 - miss >= target_d:
                hi = mid
            else:
                lo = mid + 1
        return lo
    # Check if even full census q=N reaches target_d; return None (infeasible) if not!
    if 1.0 - ((1.0 - s) ** B) < target_d:
        return None
    lo, hi = 1, N
    while lo < hi:
        mid = (lo + hi) // 2
        j_max = min(mid, B)
        js = np.arange(0, j_max + 1)
        pmfs = hypergeom.pmf(js, N, B, mid)
        miss = float(np.sum(pmfs * ((1.0 - s) ** js)))
        if 1.0 - miss >= target_d:
            hi = mid
        else:
            lo = mid + 1
    return lo


def q_1strike_binom(eps: float, s: float, target_d: float = 0.95) -> int:
    return math.ceil(math.log(1.0 - target_d) / math.log(1.0 - eps * s))


def noisy_1pass_detection(N: int, eps: float, s: float, a0: float, target_f: float = 0.05) -> tuple[bool, float, float]:
    """Exact 1-pass noisy scalar scan over all N items: Bin(B, s) + Bin(N-B, a0)."""
    B = max(1, int(math.floor(eps * N)))
    C = N - B
    k = int(binom.isf(target_f, N, a0)) + 1
    while k > 1 and float(binom.sf(k - 1, N, a0)) <= target_f:
        k -= 1
    while k <= N + 1 and float(binom.sf(k - 1, N, a0)) > target_f:
        k += 1
    F = float(binom.sf(k - 1, N, a0))
    # Exact discrete convolution of Bin(B, s) and Bin(C, a0)
    pb = binom.pmf(np.arange(0, B + 1), B, s)
    # Only need tail j_c >= k - j_b for each j_b in 0..B
    D = float(sum(pb[jb] * float(binom.sf(max(0, k - jb) - 1, C, a0)) if k - jb > 0 else pb[jb] for jb in range(B + 1)))
    return (D >= 0.95 and F <= target_f), D, F


def q_twosided_binom(a0: float, s: float, eps: float, target_d: float = 0.95, target_f: float = 0.05) -> int:
    """Exact global minimum q clearing D>=target_d and F<=target_f (handles binomial sawtooth)."""
    p_mix = eps * s + (1.0 - eps) * a0
    z = 1.6448536269514722
    gap = p_mix - a0
    q_norm = ((z * math.sqrt(a0 * (1.0 - a0)) + z * math.sqrt(p_mix * (1.0 - p_mix))) / gap) ** 2
    start_q = max(1, int(0.75 * q_norm) - 25)
    for q in range(start_q, 50001):
        k = int(binom.isf(target_f, q, a0)) + 1
        while k > 1 and float(binom.sf(k - 1, q, a0)) <= target_f:
            k -= 1
        while k <= q + 1 and float(binom.sf(k - 1, q, a0)) > target_f:
            k += 1
        if k <= q and float(binom.sf(k - 1, q, p_mix)) >= target_d:
            return q
    return 50000


def run_part_b() -> tuple[list[dict], list[dict]]:
    Ns = [25, 50, 100, 250, 500, 1000, 5000, 10000, 100000]
    eps_list = [0.01, 0.05, 0.10, 0.30]
    # Real profiles from Exp 11:
    # - witness_struct: TTJ81 Opus CP95 s_lo = 0.9632, alpha = 0
    # - witness_wild: TTJ86 Opus s = 0.15, alpha = 0
    # - noisy_scalar: alpha = 0.05, s = 0.80 (representative hard noisy scalar)
    # - selective_fallback: p_abs = 14/90 = 0.1556 (Exp 11 cross-class abstention rate)
    s_wit = 0.9632458022200177
    s_wild = 0.15
    a_noisy, s_noisy = 0.05, 0.80
    p_abs = 14.0 / 90.0

    hyper_rows: list[dict[str, Any]] = []
    for eps in eps_list:
        q_w_bin = q_1strike_binom(eps, s_wit)
        q_wild_bin = q_1strike_binom(eps, s_wild)
        q_n_bin = q_twosided_binom(a_noisy, s_noisy, eps)
        for N in Ns:
            q_w_hyp = q_1strike_hypergeom(N, eps, s_wit)
            q_wild_hyp = q_1strike_hypergeom(N, eps, s_wild)
            feas_1pass, d_1pass, f_1pass = noisy_1pass_detection(N, eps, s_noisy, a_noisy)
            noisy_valid_q = q_n_bin if q_n_bin <= N else (N if feas_1pass else None)
            hyper_rows.append({
                "N": N, "eps": eps,
                "q_wit_hypergeom": q_w_hyp,
                "q_wit_with_repl": q_w_bin,
                "wit_savings_vs_census": round(1.0 - q_w_hyp / N, 4) if q_w_hyp is not None else None,
                "q_wild_hypergeom": q_wild_hyp,
                "q_wild_with_repl": q_wild_bin,
                "q_noisy_binom": q_n_bin,
                "noisy_1pass_D": round(d_1pass, 4),
                "noisy_1pass_feasible": feas_1pass,
                "q_noisy_valid": noisy_valid_q,
            })

    # Asymmetric cost Pareto frontier over (N, eps, w, h) — ONLY valid 95%/5% auditors compete!
    pareto_rows: list[dict[str, Any]] = []
    for eps in eps_list:
        q_n_bin = q_twosided_binom(a_noisy, s_noisy, eps)
        for N in Ns:
            q_w_hyp = q_1strike_hypergeom(N, eps, s_wit)
            feas_1pass, d_1pass, _ = noisy_1pass_detection(N, eps, s_noisy, a_noisy)
            noisy_valid_q = q_n_bin if q_n_bin <= N else (N if feas_1pass else None)
            for w in [1, 2, 5, 10]:
                for h in [1, 10, 100, 1000]:
                    c_wit = float(w * q_w_hyp) if q_w_hyp is not None else None
                    c_noisy = float(noisy_valid_q) if noisy_valid_q is not None else None
                    c_sel = (1.0 - p_abs) * c_noisy + p_abs * (h * N) if c_noisy is not None else None
                    c_hum_census = float(h * N)
                    c_wit_census = float(w * N) if q_w_hyp is not None else None
                    cands: dict[str, float] = {"human_census": c_hum_census}
                    if c_wit is not None:
                        cands["witness_sublinear"] = c_wit
                    if c_wit_census is not None:
                        cands["witness_census"] = c_wit_census
                    if c_noisy is not None:
                        cands["noisy_scalar"] = c_noisy
                    if c_sel is not None:
                        cands["selective_human_fallback"] = c_sel
                    winner_cost = min(cands, key=cands.get)
                    pareto_rows.append({
                        "N": N, "eps": eps, "w_ratio": w, "h_ratio": h,
                        "cost_witness_sublinear": round(c_wit, 1) if c_wit is not None else None,
                        "cost_noisy_scalar": round(c_noisy, 1) if c_noisy is not None else None,
                        "cost_selective_fallback": round(c_sel, 1) if c_sel is not None else None,
                        "cost_human_census": round(c_hum_census, 1),
                        "cost_witness_census": round(c_wit_census, 1) if c_wit_census is not None else None,
                        "noisy_1pass_feasible": feas_1pass,
                        "noisy_1pass_D": round(d_1pass, 4),
                        "cheapest_auditor": winner_cost,
                        "witness_beats_noisy": (c_wit is not None) and ((c_noisy is None) or (c_wit < c_noisy)),
                        "witness_beats_human_census": (c_wit is not None) and (c_wit < c_hum_census),
                    })

    return hyper_rows, pareto_rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    scale_rows, meta_a = run_part_a(rng)
    hyper_rows, pareto_rows = run_part_b()

    write_csv(RES_DIR / "nonreplicated_scaling.csv", scale_rows)
    write_csv(RES_DIR / "hypergeometric_finite_fleet.csv", hyper_rows)
    write_csv(RES_DIR / "asymmetric_cost_pareto.csv", pareto_rows)

    # Break-even fleet size N* where witness_sublinear beats noisy_scalar and human_census
    summary = {
        "seed": SEED,
        "part_a": meta_a,
        "gate_12a_slope_le_neg090": meta_a["per_query_frac_loglog_slope"] <= -0.90,
        "gate_12a_cached_beats_census_at_M64": next(
            r["reads_cached_q30"] < r["reads_full_census"] for r in scale_rows if r["M_files"] == 64
        ),
        "gate_12a_full_M896_reads": next(r for r in scale_rows if r["M_files"] == 896),
        "gate_12b_witness_beats_noisy_frac_at_eps001_w5": round(
            float(np.mean([r["witness_beats_noisy"] for r in pareto_rows if r["eps"] == 0.01 and r["w_ratio"] == 5 and r["N"] >= 1000])), 4
        ),
        "gate_12b_hypergeom_vs_repl_N100_eps010": next(
            r for r in hyper_rows if r["N"] == 100 and r["eps"] == 0.10
        ),
        "gate_12b_hypergeom_vs_repl_N1000_eps001": next(
            r for r in hyper_rows if r["N"] == 1000 and r["eps"] == 0.01
        ),
    }
    (RES_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # --- 3-panel publication figure ---
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))

    # Panel A: Non-replicated corpus read cost vs M distinct real Lean files
    ax = axes[0]
    Ms = [r["M_files"] for r in scale_rows]
    ax.loglog(Ms, [r["reads_full_census"] for r in scale_rows], "k--", linewidth=1.8, label="Full census (all decls)")
    ax.loglog(Ms, [r["reads_indexed_with_build"] for r in scale_rows], "s:", color="#805ad5", linewidth=1.6, label="Indexed (incl. build C_idx)")
    ax.loglog(Ms, [r["reads_module_q30"] for r in scale_rows], "^-", color="#dd6b20", linewidth=1.8, label="Module audit (q=30)")
    ax.loglog(Ms, [r["reads_cached_q30"] for r in scale_rows], "o-", color="#2f855a", linewidth=2.0, label="Cached stmt audit (q=30)")
    ax.set_xlabel("Distinct real Lean 4 files M")
    ax.set_ylabel("Total declarations read")
    ax.set_title("(A) Non-Replicated Corpus Scaling")
    ax.grid(True, which="both", alpha=0.35)
    ax.legend(fontsize=7.0, loc="upper left")

    # Panel B: Without-replacement hypergeometric vs with-replacement at eps=10%
    ax = axes[1]
    sub_b = [r for r in hyper_rows if r["eps"] == 0.10]
    Ns_b = [r["N"] for r in sub_b]
    ax.loglog(Ns_b, Ns_b, "k--", linewidth=1.5, label="Full census (N)")
    noisy_pts = [(r["N"], r["q_noisy_valid"]) for r in sub_b if r["q_noisy_valid"] is not None]
    if noisy_pts:
        ax.loglog([p[0] for p in noisy_pts], [p[1] for p in noisy_pts], "^:", color="#c53030", linewidth=1.8, label="Noisy scalar (valid 95%/5%)")
    ax.loglog(Ns_b, [r["q_wit_with_repl"] for r in sub_b], "s--", color="#2b6cb0", linewidth=1.6, label="Witness (with replacement)")
    ax.loglog(Ns_b, [r["q_wit_hypergeom"] for r in sub_b], "o-", color="#2f855a", linewidth=2.0, label="Witness (hypergeom, w/o repl.)")
    ax.set_xlabel("Fleet size N (specifications)")
    ax.set_ylabel("Required queries q (95%/5%, ε=10%)")
    ax.set_title("(B) Finite-Fleet Hypergeometric Savings")
    ax.grid(True, which="both", alpha=0.35)
    ax.legend(fontsize=7.0, loc="upper left")

    # Panel C: Asymmetric cost Pareto (N=10,000, h=100, w=5) across eps
    ax = axes[2]
    sub_c = [r for r in pareto_rows if r["N"] == 10000 and r["w_ratio"] == 5 and r["h_ratio"] == 100]
    eps_c = [r["eps"] * 100.0 for r in sub_c]
    ax.loglog(eps_c, [r["cost_selective_fallback"] for r in sub_c], "d:", color="#805ad5", linewidth=1.8, label="Selective + human (h=100)")
    ax.loglog(eps_c, [r["cost_noisy_scalar"] for r in sub_c], "^--", color="#c53030", linewidth=1.8, label="Noisy scalar (α=0.05, s=0.80)")
    ax.loglog(eps_c, [r["cost_witness_sublinear"] for r in sub_c], "o-", color="#2f855a", linewidth=2.0, label="Witness-certified (w=5×)")
    ax.set_xlabel("Defect prevalence ε (%)")
    ax.set_ylabel("Expected cost (scalar-judge units)")
    ax.set_title("(C) Cost Pareto (N=10k, w=5, h=100)", fontsize=10.5)
    ax.grid(True, which="both", alpha=0.35)
    ax.legend(fontsize=7.0, loc="center right")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "exp12_nonreplicated_and_pareto.pdf")
    fig.savefig(FIG_DIR / "exp12_nonreplicated_and_pareto.png", dpi=200)
    plt.close(fig)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
