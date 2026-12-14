#!/usr/bin/env python3
"""Experiment 03: Parnas-Ron Specification & Definition Dependency-Radius Audit (DT of A1)
on 1,264 public VeriBench Lean 4 files (896 gold + 368 agent-authored; read-only, $0.00 spend).

Strictly parses ONLY theorem/lemma signatures (stripping proof bodies after `:=`) plus
definitions/structures/inductives/abbrevs/classes, because Lean verifies proofs mechanically.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import deque
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXP_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = EXP_DIR / "results"
FIGURES_DIR = EXP_DIR / "figures"

GOLD_ROOT = Path("/Users/brandomiranda/veribench/veribench_dataset/lean_src/veribench")
AGENT_ROOT = Path("/Users/brandomiranda/veribench/veribench_dataset/generated_agents")

DECL_START_RE = re.compile(
    r"^(?:(?:private|protected|noncomputable|partial|unsafe)\s+)*"
    r"(def|abbrev|structure|inductive|class|opaque|theorem|lemma)\s+([A-Za-z_][A-Za-z0-9_']*)\b"
)
IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_']*\b")


def strip_lean_comments(src: str) -> str:
    """Remove Lean nested block comments /- ... -/ and line comments -- ..."""
    out: list[str] = []
    i = 0
    n = len(src)
    depth = 0
    in_str = False
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if depth == 0 and ch == '"' and (i == 0 or src[i - 1] != "\\"):
            in_str = not in_str
            out.append(ch)
            i += 1
            continue
        if in_str:
            out.append(ch)
            i += 1
            continue
        if ch == "/" and nxt == "-":
            depth += 1
            i += 2
            continue
        if depth > 0:
            if ch == "-" and nxt == "/":
                depth -= 1
                i += 2
            else:
                if ch == "\n":
                    out.append("\n")
                i += 1
            continue
        if ch == "-" and nxt == "-":
            while i < n and src[i] != "\n":
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def split_theorem_signature(block: str) -> tuple[str, str]:
    """Split a theorem/lemma declaration block into (signature_only, proof_body) at top-level `:=`."""
    paren = 0
    bracket = 0
    brace = 0
    i = 0
    n = len(block)
    while i < n - 1:
        c = block[i]
        if c == "(":
            paren += 1
        elif c == ")" and paren > 0:
            paren -= 1
        elif c == "[":
            bracket += 1
        elif c == "]" and bracket > 0:
            bracket -= 1
        elif c == "{":
            brace += 1
        elif c == "}" and brace > 0:
            brace -= 1
        elif paren == 0 and bracket == 0 and brace == 0:
            if block[i : i + 2] == ":=":
                return block[:i], block[i:]
        i += 1
    return block, ""


def parse_lean_spec_graph(path: Path) -> dict[str, Any]:
    raw = path.read_text(errors="replace")
    clean = strip_lean_comments(raw)
    lines = clean.splitlines()

    decls: list[tuple[str, str, list[str]]] = []
    cur_kind: str | None = None
    cur_name: str | None = None
    cur_lines: list[str] = []

    for line in lines:
        m = DECL_START_RE.match(line)
        if m:
            if cur_kind is not None and cur_name is not None:
                decls.append((cur_kind, cur_name, cur_lines))
            cur_kind = m.group(1)
            cur_name = m.group(2)
            cur_lines = [line]
        elif cur_kind is not None:
            if re.match(r"^(?:namespace|end|section|example|#eval|#check|open|variable|attribute|instance)\b", line):
                decls.append((cur_kind, cur_name, cur_lines))
                cur_kind = None
                cur_name = None
                cur_lines = []
            else:
                cur_lines.append(line)

    if cur_kind is not None and cur_name is not None:
        decls.append((cur_kind, cur_name, cur_lines))

    def_texts: dict[str, str] = {}
    spec_sigs: list[tuple[str, str]] = []
    spec_chars = 0
    proof_chars = 0
    spec_lines = 0
    proof_lines = 0

    for kind, name, blk_lines in decls:
        blk = "\n".join(blk_lines)
        if kind in ("theorem", "lemma"):
            sig, proof = split_theorem_signature(blk)
            spec_sigs.append((name, sig))
            spec_chars += len(sig.strip())
            proof_chars += len(proof.strip())
            spec_lines += len([l for l in sig.splitlines() if l.strip()])
            proof_lines += len([l for l in proof.splitlines() if l.strip()])
        else:
            def_texts[name] = (def_texts.get(name, "") + "\n" + blk).strip()
            spec_chars += len(blk.strip())
            spec_lines += len([l for l in blk.splitlines() if l.strip()])

    def_names = set(def_texts.keys())
    def_adj: dict[str, set[str]] = {}
    for dname, dtxt in def_texts.items():
        toks = set(IDENT_RE.findall(dtxt))
        def_adj[dname] = (toks & def_names) - {dname}

    thm_metrics: list[dict[str, Any]] = []
    def_fan_in: dict[str, int] = {d: 0 for d in def_names}

    for tname, sig in spec_sigs:
        direct = set(IDENT_RE.findall(sig)) & def_names
        dist: dict[str, int] = {}
        q_bfs: deque[str] = deque()
        for d in direct:
            dist[d] = 1
            q_bfs.append(d)
        while q_bfs:
            u = q_bfs.popleft()
            for w in def_adj.get(u, ()):
                if w not in dist:
                    dist[w] = dist[u] + 1
                    q_bfs.append(w)
        cone_size = len(dist)
        depth = max(dist.values()) if dist else 0
        for d in dist:
            def_fan_in[d] += 1
        thm_metrics.append(
            {
                "theorem": tname,
                "out_degree": len(direct),
                "cone_size": cone_size,
                "depth": depth,
                "file_def_fraction": (cone_size / len(def_names)) if def_names else 0.0,
            }
        )

    max_hub_fan_in = max(def_fan_in.values()) if def_fan_in else 0
    return {
        "n_defs": len(def_names),
        "n_theorems": len(spec_sigs),
        "spec_chars": spec_chars,
        "proof_chars": proof_chars,
        "spec_lines": spec_lines,
        "proof_lines": proof_lines,
        "max_hub_fan_in": max_hub_fan_in,
        "theorems": thm_metrics,
    }


def quantile(vals: list[float], q: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.floor(q * (len(s) - 1)))))
    return round(float(s[idx]), 6)


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n <= 0:
        return [0.0, 1.0]
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - half), 6), round(min(1.0, center + half), 6)]


def summarize_corpus(name: str, files: list[Path]) -> dict[str, Any]:
    h = hashlib.sha256()
    parsed = 0
    total_defs = 0
    total_thms = 0
    total_spec_chars = 0
    total_proof_chars = 0
    total_spec_lines = 0
    total_proof_lines = 0

    all_out_deg: list[float] = []
    all_cone: list[float] = []
    all_depth: list[float] = []
    all_file_frac: list[float] = []
    all_hub_fan_in: list[float] = []
    file_def_counts: list[float] = []
    file_thm_counts: list[float] = []

    for f in files:
        data = f.read_bytes()
        h.update(f.name.encode("utf-8"))
        h.update(hashlib.sha256(data).digest())
        rec = parse_lean_spec_graph(f)
        if rec["n_defs"] + rec["n_theorems"] > 0:
            parsed += 1
        total_defs += rec["n_defs"]
        total_thms += rec["n_theorems"]
        total_spec_chars += rec["spec_chars"]
        total_proof_chars += rec["proof_chars"]
        total_spec_lines += rec["spec_lines"]
        total_proof_lines += rec["proof_lines"]
        file_def_counts.append(float(rec["n_defs"]))
        file_thm_counts.append(float(rec["n_theorems"]))
        if rec["n_theorems"] > 0:
            all_hub_fan_in.append(float(rec["max_hub_fan_in"]))
        for tm in rec["theorems"]:
            if rec["n_defs"] > 0:
                all_out_deg.append(float(tm["out_degree"]))
                all_cone.append(float(tm["cone_size"]))
                all_depth.append(float(tm["depth"]))
                all_file_frac.append(float(tm["file_def_fraction"]))

    n_eval_thms = len(all_file_frac)
    gt_10pct = sum(1 for x in all_file_frac if x > 0.10)
    gt_25pct = sum(1 for x in all_file_frac if x > 0.25)
    gt_50pct = sum(1 for x in all_file_frac if x > 0.50)

    total_corpus_decls = total_defs + total_thms
    corpus_fracs = [(1.0 + c) / total_corpus_decls for c in all_cone] if total_corpus_decls > 0 else []
    lt_1pct_corpus = sum(1 for x in corpus_fracs if x < 0.01)

    total_chars = total_spec_chars + total_proof_chars
    total_lines = total_spec_lines + total_proof_lines

    return {
        "corpus": name,
        "n_files": len(files),
        "n_files_with_decls": parsed,
        "corpus_digest_sha256": h.hexdigest(),
        "total_defs": total_defs,
        "total_theorems": total_thms,
        "n_theorems_in_files_with_defs": n_eval_thms,
        "spec_surface_char_share": round(total_spec_chars / total_chars, 6) if total_chars else 0.0,
        "proof_body_char_share": round(total_proof_chars / total_chars, 6) if total_chars else 0.0,
        "spec_surface_line_share": round(total_spec_lines / total_lines, 6) if total_lines else 0.0,
        "proof_body_line_share": round(total_proof_lines / total_lines, 6) if total_lines else 0.0,
        "defs_per_file": {"mean": round(sum(file_def_counts) / len(file_def_counts), 3), "median": quantile(file_def_counts, 0.5), "p95": quantile(file_def_counts, 0.95), "max": max(file_def_counts, default=0)},
        "theorems_per_file": {"mean": round(sum(file_thm_counts) / len(file_thm_counts), 3), "median": quantile(file_thm_counts, 0.5), "p95": quantile(file_thm_counts, 0.95), "max": max(file_thm_counts, default=0)},
        "out_degree": {"mean": round(sum(all_out_deg) / n_eval_thms, 3) if n_eval_thms else 0.0, "median": quantile(all_out_deg, 0.5), "p95": quantile(all_out_deg, 0.95), "max": max(all_out_deg, default=0)},
        "read_cone_size": {"mean": round(sum(all_cone) / n_eval_thms, 3) if n_eval_thms else 0.0, "median": quantile(all_cone, 0.5), "p95": quantile(all_cone, 0.95), "max": max(all_cone, default=0)},
        "causal_depth_r": {"mean": round(sum(all_depth) / n_eval_thms, 3) if n_eval_thms else 0.0, "median": quantile(all_depth, 0.5), "p95": quantile(all_depth, 0.95), "max": max(all_depth, default=0)},
        "hub_fan_in_per_file": {"mean": round(sum(all_hub_fan_in) / len(all_hub_fan_in), 3) if all_hub_fan_in else 0.0, "median": quantile(all_hub_fan_in, 0.5), "p95": quantile(all_hub_fan_in, 0.95), "max": max(all_hub_fan_in, default=0)},
        "within_file_cone_fraction": {
            "mean": round(sum(all_file_frac) / n_eval_thms, 6) if n_eval_thms else 0.0,
            "median": quantile(all_file_frac, 0.5),
            "p95": quantile(all_file_frac, 0.95),
            "frac_gt_10pct": {"k": gt_10pct, "n": n_eval_thms, "rate": round(gt_10pct / n_eval_thms, 6) if n_eval_thms else 0.0, "wilson_95_ci": wilson_ci(gt_10pct, n_eval_thms)},
            "frac_gt_25pct": {"k": gt_25pct, "n": n_eval_thms, "rate": round(gt_25pct / n_eval_thms, 6) if n_eval_thms else 0.0, "wilson_95_ci": wilson_ci(gt_25pct, n_eval_thms)},
            "frac_gt_50pct": {"k": gt_50pct, "n": n_eval_thms, "rate": round(gt_50pct / n_eval_thms, 6) if n_eval_thms else 0.0, "wilson_95_ci": wilson_ci(gt_50pct, n_eval_thms)},
        },
        "corpus_level_cone_fraction": {
            "mean": round(sum(corpus_fracs) / len(corpus_fracs), 6) if corpus_fracs else 0.0,
            "median": quantile(corpus_fracs, 0.5),
            "p95": quantile(corpus_fracs, 0.95),
            "max": round(max(corpus_fracs, default=0.0), 6),
            "frac_lt_1pct": {"k": lt_1pct_corpus, "n": len(corpus_fracs), "rate": round(lt_1pct_corpus / len(corpus_fracs), 6) if corpus_fracs else 0.0},
        },
        "dt_a1_within_file_verdict": "FALSIFIED" if (n_eval_thms > 0 and gt_10pct / n_eval_thms >= 0.20) else "NOT_FALSIFIED",
        "dt_a1_hierarchical_corpus_verdict": "SUPPORTED" if (corpus_fracs and quantile(corpus_fracs, 0.95) < 0.01) else "NOT_SUPPORTED",
        "_raw_file_fracs": all_file_frac,
        "_raw_depths": all_depth,
    }


def make_figure(gold: dict[str, Any], agent: dict[str, Any], out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.0), dpi=180)

    ax = axes[0]
    bins = [i / 10.0 for i in range(11)]
    ax.hist(gold["_raw_file_fracs"], bins=bins, alpha=0.65, density=True, label=f"Gold specs (n={gold['n_theorems_in_files_with_defs']:,} thms / 896 files)", color="#1f77b4", edgecolor="white")
    ax.hist(agent["_raw_file_fracs"], bins=bins, alpha=0.55, density=True, label=f"Agent specs (n={agent['n_theorems_in_files_with_defs']:,} thms / 368 files)", color="#ff7f0e", edgecolor="white")
    ax.axvline(0.10, color="#d62728", linestyle="--", linewidth=1.4, label="DT-A1 threshold (10% of file defs)")
    ax.set_title("A. Within-File Definition Read-Cone per Theorem Statement")
    ax.set_xlabel("Fraction of file definitions needed to read 1 theorem statement |B(v)| / N_def")
    ax.set_ylabel("Density")
    ax.grid(True)
    ax.legend(fontsize=8.0, loc="upper left")

    ax2 = axes[1]
    labels = [
        "Within-file\n>10% defs\n(A1 break)",
        "Within-file\n>50% defs\n(hub cone)",
        "Corpus-level\n<1% decls\n(hierarchical)",
        "Proof chars\nremoved by\nLean kernel",
    ]
    g_vals = [
        gold["within_file_cone_fraction"]["frac_gt_10pct"]["rate"],
        gold["within_file_cone_fraction"]["frac_gt_50pct"]["rate"],
        gold["corpus_level_cone_fraction"]["frac_lt_1pct"]["rate"],
        gold["proof_body_char_share"],
    ]
    a_vals = [
        agent["within_file_cone_fraction"]["frac_gt_10pct"]["rate"],
        agent["within_file_cone_fraction"]["frac_gt_50pct"]["rate"],
        agent["corpus_level_cone_fraction"]["frac_lt_1pct"]["rate"],
        agent["proof_body_char_share"],
    ]
    x = list(range(len(labels)))
    w = 0.36
    ax2.bar([i - w / 2 for i in x], g_vals, width=w, label="Gold (896 files)", color="#1f77b4", alpha=0.9)
    ax2.bar([i + w / 2 for i in x], a_vals, width=w, label="Agent (368 files)", color="#ff7f0e", alpha=0.9)
    for i, (gv, av) in enumerate(zip(g_vals, a_vals)):
        ax2.text(i - w / 2, gv + 0.02, f"{gv:.2f}", ha="center", va="bottom", fontsize=8.0)
        ax2.text(i + w / 2, av + 0.02, f"{av:.2f}", ha="center", va="bottom", fontsize=8.0)
    ax2.set_title("B. Within-File Hub Failure vs. Cross-File Sublinearity")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.5)
    ax2.set_ylabel("Proportion (range [0, 1])")
    ax2.set_ylim(0.0, 1.12)
    ax2.grid(True)
    ax2.legend(fontsize=8.5, loc="upper right")

    fig.suptitle(
        "Experiment 03: Parnas-Ron Specification & Definition Dependency Audit (1,264 Real Lean 4 Files, Proof Bodies Stripped)",
        fontsize=10.8,
        fontweight="bold",
    )
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    gold_files = sorted(GOLD_ROOT.rglob("*.lean"))
    agent_files = sorted(AGENT_ROOT.rglob("*.lean"))
    gold = summarize_corpus("veribench_gold_896", gold_files)
    agent = summarize_corpus("veribench_generated_agents_368", agent_files)

    make_figure(gold, agent, FIGURES_DIR / "exp03_spec_dependency_radius.png")

    gold_clean = {k: v for k, v in gold.items() if not k.startswith("_raw_")}
    agent_clean = {k: v for k, v in agent.items() if not k.startswith("_raw_")}

    prov = {
        "date": "12-14-2026",
        "gold_root": str(GOLD_ROOT),
        "gold_n_files": len(gold_files),
        "gold_corpus_sha256": gold_clean["corpus_digest_sha256"],
        "agent_root": str(AGENT_ROOT),
        "agent_n_files": len(agent_files),
        "agent_corpus_sha256": agent_clean["corpus_digest_sha256"],
    }
    (RESULTS_DIR / "input_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    (RESULTS_DIR / "exp03_spec_dependency_results.json").write_text(
        json.dumps({"date": "12-14-2026", "gold": gold_clean, "agent": agent_clean}, indent=2) + "\n"
    )

    for label, d in (("GOLD", gold_clean), ("AGENT", agent_clean)):
        wf = d["within_file_cone_fraction"]
        cf = d["corpus_level_cone_fraction"]
        print(
            f"{label}: files={d['n_files']}, defs={d['total_defs']}, thms={d['total_theorems']}, "
            f"mean_cone={d['read_cone_size']['mean']}, p95_depth={d['causal_depth_r']['p95']}, "
            f"within_file>10%={wf['frac_gt_10pct']['rate']:.3f} ({wf['frac_gt_10pct']['k']}/{wf['frac_gt_10pct']['n']}), "
            f"within_file>50%={wf['frac_gt_50pct']['rate']:.3f}, "
            f"corpus_p95={cf['p95']:.5f} (<1%={cf['frac_lt_1pct']['rate']:.4f}), "
            f"proof_char_share={d['proof_body_char_share']:.3f}, "
            f"A1_file={d['dt_a1_within_file_verdict']}, A1_hier={d['dt_a1_hierarchical_corpus_verdict']}"
        )


if __name__ == "__main__":
    main()
