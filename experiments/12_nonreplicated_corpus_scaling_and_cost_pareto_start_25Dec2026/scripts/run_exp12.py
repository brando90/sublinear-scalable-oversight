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
    text = re.sub(r"/-.*?-/", "", text, flags=re.S)
    text = re.sub(r"--[^\n]*", "", text)
    return text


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
        # Strip proof body after ':=' for theorem/lemma so only the spec statement is audited
        if kind in ("theorem", "lemma"):
            stmt = body.split(":=", 1)[0]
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
        n_rep = 1 if M == len(gold_parsed) else n_perms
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


def q_1strike_hypergeom(N: int, eps: float, s: float, target_d: float = 0.95) -> int:
    """Exact minimum without-replacement draws q <= N for 1-strike detection >= target_d.

    For defective items B = max(1, floor(eps * N)), each defective item is caught independently
    with probability s; expected detectable defects B_eff = max(1, floor(eps * s * N)) gives a
    conservative finite-fleet hypergeometric bound (and exact for s = 1).
    """
    B = max(1, int(math.floor(eps * N)))
    # Exact probability of missing all defects when drawing q without replacement and detecting each with prob s:
    # P(miss) = sum_{j=0}^{min(q, B)} P(Hypergeom(N, B, q) = j) * (1 - s)^j
    if s >= 1.0 - 1e-12:
        # Closed-form hypergeometric miss at j=0
        lo, hi = 1, N
        while lo < hi:
            mid = (lo + hi) // 2
            miss = float(hypergeom.pmf(0, N, B, mid))
            if 1.0 - miss >= target_d:
                hi = mid
            else:
                lo = mid + 1
        return lo
    # Binary search on q in [1, N] using exact hypergeom pmf
    lo, hi = 1, N
    # Check if even q=N reaches target_d
    if 1.0 - ((1.0 - s) ** B) < target_d:
        return N  # even full census cannot hit target_d with single-pass imperfect recall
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


def q_twosided_binom(a0: float, s: float, eps: float, target_d: float = 0.95, target_f: float = 0.05) -> int:
    p_mix = eps * s + (1.0 - eps) * a0
    lo, hi = 1, 50000
    while lo < hi:
        mid = (lo + hi) // 2
        k = int(binom.isf(target_f, mid, a0)) + 1
        while k > 1 and float(binom.sf(k - 1, mid, a0)) <= target_f:
            k -= 1
        while k <= mid + 1 and float(binom.sf(k - 1, mid, a0)) > target_f:
            k += 1
        if k <= mid and float(binom.sf(k - 1, mid, p_mix)) >= target_d:
            hi = mid
        else:
            lo = mid + 1
    return lo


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
            q_n_cap = min(N, q_n_bin)
            hyper_rows.append({
                "N": N, "eps": eps,
                "q_wit_hypergeom": q_w_hyp,
                "q_wit_with_repl": q_w_bin,
                "wit_savings_vs_census": round(1.0 - q_w_hyp / N, 4),
                "q_wild_hypergeom": q_wild_hyp,
                "q_wild_with_repl": q_wild_bin,
                "q_noisy_binom": q_n_bin,
                "q_noisy_capped_N": q_n_cap,
            })

    # Asymmetric cost Pareto frontier over (N, eps, w, h)
    # Costs in units of 1 scalar LLM judge call:
    #   - full_human_census = h * N
    #   - full_witness_census = w * N
    #   - sublinear_witness_struct = w * q_w_hyp
    #   - sublinear_noisy_scalar = q_n_cap (valid only if q_n_bin < N, else census)
    #   - selective_scalar_plus_human = (1 - p_abs) * q_n_cap + p_abs * (h * N)
    pareto_rows: list[dict[str, Any]] = []
    for eps in eps_list:
        q_n_bin = q_twosided_binom(a_noisy, s_noisy, eps)
        for N in Ns:
            q_w_hyp = q_1strike_hypergeom(N, eps, s_wit)
            q_n_cap = min(N, q_n_bin)
            for w in [1, 2, 5, 10]:
                for h in [1, 10, 100, 1000]:
                    c_wit = w * q_w_hyp
                    c_noisy = q_n_cap
                    c_sel = (1.0 - p_abs) * q_n_cap + p_abs * (h * N)
                    c_hum_census = h * N
                    c_wit_census = w * N
                    cands = {
                        "witness_sublinear": c_wit,
                        "noisy_scalar": c_noisy,
                        "selective_human_fallback": c_sel,
                        "human_census": c_hum_census,
                    }
                    # Note: witness_sublinear ALSO has exact alpha=0 shift invariance
                    winner_cost = min(cands, key=cands.get)
                    pareto_rows.append({
                        "N": N, "eps": eps, "w_ratio": w, "h_ratio": h,
                        "cost_witness_sublinear": round(c_wit, 1),
                        "cost_noisy_scalar": round(c_noisy, 1),
                        "cost_selective_fallback": round(c_sel, 1),
                        "cost_human_census": round(c_hum_census, 1),
                        "cost_witness_census": round(c_wit_census, 1),
                        "cheapest_auditor": winner_cost,
                        "witness_beats_noisy": c_wit < c_noisy,
                        "witness_beats_human_census": c_wit < c_hum_census,
                    })

    return hyper_rows, pareto_rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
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
    ax.set_xlabel("Distinct real VeriBench Lean files M")
    ax.set_ylabel("Total declarations read")
    ax.set_title("(A) Non-Replicated Corpus Scaling")
    ax.grid(True, which="both", alpha=0.35)
    ax.legend(fontsize=7.0, loc="upper left")

    # Panel B: Without-replacement hypergeometric vs with-replacement at eps=10%
    ax = axes[1]
    sub_b = [r for r in hyper_rows if r["eps"] == 0.10]
    Ns_b = [r["N"] for r in sub_b]
    ax.loglog(Ns_b, Ns_b, "k--", linewidth=1.5, label="Full census (N)")
    ax.loglog(Ns_b, [r["q_noisy_capped_N"] for r in sub_b], "^:", color="#c53030", linewidth=1.8, label="Noisy scalar (α=0.05, s=0.80)")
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
