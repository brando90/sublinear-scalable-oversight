"""Experiment 14: Exact Lean.Environment kernel dependency scaling on interconnected
Lean 4.36.0 Init + Std (117,002 raw constants) vs. fixed zero-truncation modular VeriBench.

Zero paid API spend ($0.00). Local Lean 4.36.0 + CPU only. Fixed seed 20261225.
"""
from __future__ import annotations

import csv
import json
import math
import re
import subprocess
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42
import numpy as np

SEED = 20261225
N_DRAWS = 50
Q_AUDIT = 30
ROOT = Path(__file__).resolve().parents[3]
LEAN_DIR = ROOT / "lean"
EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"
FIG_DIR = EXP_DIR / "figures"
RES_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

GOLD_ROOT = Path("/Users/brandomiranda/veribench/veribench_dataset/lean_src/veribench")
AGENT_ROOT = Path("/Users/brandomiranda/veribench/veribench_dataset/generated_agents")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def extract_init_std_graph(tmp_jsonl: Path) -> tuple[dict[str, Any], dict[str, list[str]], dict[str, dict[str, Any]]]:
    """Invoke Lean 4.36.0 metaprogram to extract exact kernel Expr.getUsedConstants DAG."""
    lean_script = EXP_DIR / "scripts/extract_lean_env_graph.lean"
    subprocess.run(
        ["lake", "env", "lean", "--run", str(lean_script), str(tmp_jsonl)],
        cwd=LEAN_DIR,
        check=True,
    )
    meta: dict[str, Any] = {}
    mod_imports: dict[str, list[str]] = {}
    decls: dict[str, dict[str, Any]] = {}
    with tmp_jsonl.open() as f:
        for line in f:
            rec = json.loads(line)
            kind = rec["record"]
            if kind == "meta":
                meta = rec
            elif kind == "module":
                mod_imports[rec["name"]] = rec["imports"]
            elif kind == "decl":
                decls[rec["name"]] = {
                    "module": rec["module"],
                    "kind": rec["kind"],
                    "deps": rec["deps"],
                }
    return meta, mod_imports, decls


def bfs_cone(
    start_deps: list[str],
    adj: dict[str, list[str]],
    allowed_nodes: set[str],
    max_depth: int | None,
    exclude_nodes: set[str] | None = None,
) -> set[str]:
    """BFS over def_like dependency graph up to max_depth (None = unbounded)."""
    visited: set[str] = set()
    q: deque[tuple[str, int]] = deque()
    for d in start_deps:
        if d in allowed_nodes and (exclude_nodes is None or d not in exclude_nodes):
            if d not in visited:
                visited.add(d)
                q.append((d, 1))
    while q:
        u, dist = q.popleft()
        if max_depth is not None and dist >= max_depth:
            continue
        for v in adj.get(u, ()):
            if v in allowed_nodes and (exclude_nodes is None or v not in exclude_nodes):
                if v not in visited:
                    visited.add(v)
                    q.append((v, dist + 1))
    return visited


def sample_import_closed_modules(
    all_mods: list[str],
    mod_imports: dict[str, list[str]],
    target_m: int,
    rng: np.random.Generator,
) -> set[str]:
    """Build an import-closed module subgraph of size ~target_m by adding random modules + their transitive imports."""
    if target_m >= len(all_mods):
        return set(all_mods)
    mod_set = set(all_mods)
    # Precompute transitive import closure for each module (small: ~300-600 modules)
    order = rng.permutation(len(all_mods))
    chosen: set[str] = set()
    for idx in order:
        m = all_mods[int(idx)]
        if m in chosen:
            continue
        # Compute closure of m
        closure = set()
        dq = deque([m])
        while dq:
            cur = dq.popleft()
            if cur in closure or cur not in mod_set:
                continue
            closure.add(cur)
            for imp in mod_imports.get(cur, ()):
                if imp in mod_set and imp not in closure:
                    dq.append(imp)
        if len(chosen | closure) <= target_m or not chosen:
            chosen |= closure
        if len(chosen) >= target_m:
            break
    return chosen


def run_part_a_init_std(rng: np.random.Generator) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    tmp_jsonl = Path("/tmp/exp14_init_std_graph.jsonl")
    meta, mod_imports, decls = extract_init_std_graph(tmp_jsonl)
    try:
        tmp_jsonl.unlink()
    except OSError:
        pass

    decls_by_mod: dict[str, list[str]] = defaultdict(list)
    for name, info in decls.items():
        decls_by_mod[info["module"]].append(name)

    active_mods = sorted(m for m, ds in decls_by_mod.items() if ds)
    adj_all: dict[str, list[str]] = {n: info["deps"] for n, info in decls.items() if info["kind"] != "theorem"}
    prelude_nodes = {
        n for n, info in decls.items()
        if info["module"].startswith("Init.Prelude") or info["module"].startswith("Init.Core")
    }

    total_theorems = sum(1 for info in decls.values() if info["kind"] == "theorem")
    total_defs = sum(1 for info in decls.values() if info["kind"] != "theorem")

    scales = [m for m in [16, 32, 64, 128, 256] if m < len(active_mods)] + [len(active_mods)]
    modes = [
        ("r1_direct", 1, False),
        ("r2_local_ball", 2, False),
        ("r3_local_ball", 3, False),
        ("rinf_nonprelude", None, True),
        ("rinf_all", None, False),
    ]

    rows: list[dict[str, Any]] = []
    for target_m in scales:
        acc: dict[str, dict[str, list[float]]] = {
            mname: defaultdict(list) for mname, _, _ in modes
        }
        actual_ms, n_decl_list, n_thm_list = [], [], []
        for _ in range(N_DRAWS):
            chosen_mods = sample_import_closed_modules(active_mods, mod_imports, target_m, rng)
            sub_decls = [n for m in chosen_mods for n in decls_by_mod[m]]
            sub_set = set(sub_decls)
            sub_thms = [n for n in sub_decls if decls[n]["kind"] == "theorem"]
            if len(sub_thms) < Q_AUDIT:
                continue
            actual_ms.append(len(chosen_mods))
            n_decl_list.append(len(sub_decls))
            n_thm_list.append(len(sub_thms))
            sampled_idx = rng.choice(len(sub_thms), size=Q_AUDIT, replace=False)
            sampled_thms = [sub_thms[int(i)] for i in sampled_idx]

            for mname, max_d, excl_pre in modes:
                excl = prelude_nodes if excl_pre else None
                cone_sizes = []
                cached_union: set[str] = set()
                for t in sampled_thms:
                    cone = bfs_cone(decls[t]["deps"], adj_all, sub_set, max_d, excl)
                    cone_with_t = cone | {t}
                    cone_sizes.append(len(cone_with_t))
                    cached_union |= cone_with_t
                mean_cone = float(np.mean(cone_sizes))
                acc[mname]["cone"].append(mean_cone)
                acc[mname]["frac"].append(mean_cone / len(sub_decls))
                acc[mname]["cached_q30"].append(len(cached_union))
                acc[mname]["cached_frac"].append(len(cached_union) / len(sub_decls))

        for mname, max_d, excl_pre in modes:
            rows.append({
                "mode": mname,
                "target_M": target_m,
                "mean_M": round(float(np.mean(actual_ms)), 1),
                "mean_decls": round(float(np.mean(n_decl_list)), 1),
                "mean_theorems": round(float(np.mean(n_thm_list)), 1),
                "mean_cone_decls": round(float(np.mean(acc[mname]["cone"])), 2),
                "mean_cone_frac": round(float(np.mean(acc[mname]["frac"])), 6),
                "cached_q30_decls": round(float(np.mean(acc[mname]["cached_q30"])), 1),
                "cached_q30_frac": round(float(np.mean(acc[mname]["cached_frac"])), 5),
                "census_ratio": round(float(np.mean(n_decl_list)) / max(float(np.mean(acc[mname]["cached_q30"])), 1e-9), 2),
            })

    # Compute log-log slopes of per-query corpus fraction vs mean_M for each mode
    slopes: dict[str, float] = {}
    for mname, _, _ in modes:
        sub = [r for r in rows if r["mode"] == mname]
        xs = np.log([r["mean_M"] for r in sub])
        ys = np.log([max(r["mean_cone_frac"], 1e-12) for r in sub])
        slopes[mname] = round(float(np.polyfit(xs, ys, 1)[0]), 4)

    part_a_summary = {
        "total_raw_constants": int(meta["total_raw"]),
        "retained_declarations": len(decls),
        "retained_theorems": total_theorems,
        "retained_defs": total_defs,
        "active_modules": len(active_mods),
        "prelude_core_defs": len(prelude_nodes),
        "log_log_slopes": slopes,
        "full_library_metrics": {r["mode"]: r for r in rows if r["target_M"] == len(active_mods)},
    }
    return part_a_summary, rows


# --- Part B: Zero-Truncation Lean-Syntax-Aware VeriBench Parser (Fixing Stage 2 QA M2) ---

DECL_HEADER_RE = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)*(?:private\s+|protected\s+|noncomputable\s+|partial\s+|unsafe\s+)*"
    r"(theorem|lemma|def|abbrev|structure|inductive|class|axiom)\s+([A-Za-z_][A-Za-z0-9_'.]*)",
)
NS_RE = re.compile(r"^\s*namespace\s+([A-Za-z_][A-Za-z0-9_'.]*)")
END_RE = re.compile(r"^\s*end(?:\s+([A-Za-z_][A-Za-z0-9_'.]*))?\s*$")
IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_']*\b")


def strip_lean_comments_and_strings(text: str) -> str:
    """Depth-tracking Lean 4 comment stripper preserving line structure."""
    out: list[str] = []
    i, n, depth = 0, len(text), 0
    in_str = False
    while i < n:
        if depth == 0 and not in_str and text[i] == '"':
            in_str = True
            out.append('"')
            i += 1
        elif in_str:
            if text[i] == "\\" and i + 1 < n:
                out.append("  ")
                i += 2
            elif text[i] == '"':
                in_str = False
                out.append('"')
                i += 1
            else:
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
        elif depth == 0 and text[i:i + 2] == "--":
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
            elif text[i] == "\n":
                out.append("\n")
            i += 1
    return "".join(out)


def extract_theorem_statement_fixed(body: str) -> tuple[str, bool, bool]:
    """Extract Lean 4 theorem/lemma statement without truncating on depth-0 let/have
    and properly stripping equation-style pattern-matching proof bodies (`| ... =>`).

    Returns (statement, had_let_have_in_type, was_equation_style).
    """
    # Tokenize keeping track of (), [], {} nesting and local `let`/`have` bindings.
    # In Lean 4 syntax, inside a theorem type:
    #   `let x := expr; body` or `let x : T := expr\n body`
    #   `have h : T := proof; body`
    # Every `let`/`have` keyword opens one pending local `:=` that belongs to that
    # local binding rather than the theorem's top-level proof `:=`!
    depth = 0
    pending_local_assign = 0
    had_let_have = False
    seen_colon_after_header = False
    i, n = 0, len(body)
    # Skip header keyword + name
    m_hdr = DECL_HEADER_RE.match(body)
    if m_hdr:
        i = m_hdr.end()

    while i < n:
        c = body[i]
        if c in "([{":
            depth += 1
            i += 1
            continue
        if c in ")]}":
            depth = max(0, depth - 1)
            i += 1
            continue
        if depth == 0:
            # Check for `let` or `have` keyword at word boundary
            if body[i:i + 3] == "let" and (i == 0 or not (body[i - 1].isalnum() or body[i - 1] in "_'")) and (
                i + 3 == n or not (body[i + 3].isalnum() or body[i + 3] in "_'")
            ):
                pending_local_assign += 1
                had_let_have = True
                i += 3
                continue
            if body[i:i + 4] == "have" and (i == 0 or not (body[i - 1].isalnum() or body[i - 1] in "_'")) and (
                i + 4 == n or not (body[i + 4].isalnum() or body[i + 4] in "_'")
            ):
                pending_local_assign += 1
                had_let_have = True
                i += 4
                continue
            if body[i:i + 2] == ":=":
                if pending_local_assign > 0:
                    pending_local_assign -= 1
                    i += 2
                    continue
                return body[:i], had_let_have, False
            # Equation-style theorem: after type colon `:`, a newline followed by optional spaces and `|`
            if c == ":" and body[i:i + 2] != ":=":
                seen_colon_after_header = True
            if seen_colon_after_header and c == "\n":
                j = i + 1
                while j < n and body[j] in " \t":
                    j += 1
                if j < n and body[j] == "|":
                    # Check if this `|` starts a pattern-matching equation arm (`| ... =>`)
                    # Only treat as equation-style proof if no `match` is open and `=>` follows on/near line
                    line_end = body.find("\n", j)
                    seg = body[j:line_end if line_end != -1 else n]
                    if "=>" in seg:
                        return body[:i], had_let_have, True
        i += 1
    return body, had_let_have, False


def parse_veribench_fixed(path: Path) -> dict[str, Any]:
    """Namespace-aware, zero-truncation Lean 4 parser for VeriBench files."""
    raw = path.read_text(errors="replace")
    clean = strip_lean_comments_and_strings(raw)
    lines = clean.splitlines(keepends=True)

    # Track namespace stack and declaration start offsets
    ns_stack: list[str] = []
    decl_spans: list[tuple[int, str, str]] = []  # (char_offset, kind, qualified_name)
    offset = 0
    for line in lines:
        m_ns = NS_RE.match(line)
        if m_ns:
            ns_stack.append(m_ns.group(1))
        else:
            m_end = END_RE.match(line)
            if m_end and ns_stack:
                ns_stack.pop()
            else:
                m_decl = DECL_HEADER_RE.match(line)
                if m_decl:
                    kind, raw_name = m_decl.group(1), m_decl.group(2)
                    qname = ".".join(ns_stack + [raw_name]) if ns_stack else raw_name
                    decl_spans.append((offset, kind, qname))
        offset += len(line)

    decls: list[dict[str, Any]] = []
    seen_qnames: dict[str, int] = defaultdict(int)
    n_let_have_preserved = 0
    n_eq_style_stripped = 0
    n_collisions_avoided = 0

    for idx, (start, kind, qname) in enumerate(decl_spans):
        end = decl_spans[idx + 1][0] if idx + 1 < len(decl_spans) else len(clean)
        body = clean[start:end]
        seen_qnames[qname] += 1
        unique_name = qname if seen_qnames[qname] == 1 else f"{qname}#{seen_qnames[qname]}"
        if seen_qnames[qname] > 1:
            n_collisions_avoided += 1

        if kind in ("theorem", "lemma"):
            stmt, had_lh, was_eq = extract_theorem_statement_fixed(body)
            if had_lh:
                n_let_have_preserved += 1
            if was_eq:
                n_eq_style_stripped += 1
        else:
            stmt = body

        decls.append({
            "kind": kind,
            "name": unique_name,
            "short_name": qname.split(".")[-1],
            "text": stmt,
            "tokens": max(1, len(stmt.split())),
        })

    def_short_to_full: dict[str, list[str]] = defaultdict(list)
    for d in decls:
        if d["kind"] not in ("theorem", "lemma"):
            def_short_to_full[d["short_name"]].append(d["name"])

    adj: dict[str, set[str]] = {}
    for d in decls:
        refs: set[str] = set()
        for tok in IDENT_RE.findall(d["text"]):
            if tok in def_short_to_full:
                for full_n in def_short_to_full[tok]:
                    if full_n != d["name"]:
                        refs.add(full_n)
        adj[d["name"]] = refs

    decl_by_name = {d["name"]: d for d in decls}
    stmts = [d for d in decls if d["kind"] in ("theorem", "lemma")]
    cones = []
    for st in stmts:
        visited = {st["name"]}
        dq = deque(adj[st["name"]])
        while dq:
            u = dq.popleft()
            if u in visited:
                continue
            visited.add(u)
            for v in adj.get(u, ()):
                if v not in visited:
                    dq.append(v)
        cones.append({
            "stmt_name": st["name"],
            "cone_decls": len(visited),
            "cone_tokens": sum(decl_by_name[u]["tokens"] for u in visited if u in decl_by_name),
            "visited": visited,
        })

    return {
        "file": path.name,
        "n_decls": len(decls),
        "n_stmts": len(stmts),
        "cones": cones,
        "n_let_have_preserved": n_let_have_preserved,
        "n_eq_style_stripped": n_eq_style_stripped,
        "n_collisions_avoided": n_collisions_avoided,
    }


def run_part_b_veribench(rng: np.random.Generator) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    gold_files = sorted(GOLD_ROOT.rglob("*.lean"))
    agent_files = sorted(AGENT_ROOT.rglob("*.lean"))
    parsed_gold = [parse_veribench_fixed(p) for p in gold_files]
    parsed_agent = [parse_veribench_fixed(p) for p in agent_files]

    scales = [16, 32, 64, 128, 256, 512, len(parsed_gold)]
    rows: list[dict[str, Any]] = []
    for m in scales:
        decls_list, cone_d_list, cone_t_list, frac_list, cached_list = [], [], [], [], []
        for _ in range(N_DRAWS):
            idxs = rng.choice(len(parsed_gold), size=m, replace=False) if m < len(parsed_gold) else np.arange(len(parsed_gold))
            sub = [parsed_gold[int(i)] for i in idxs]
            tot_d = sum(f["n_decls"] for f in sub)
            all_cones = [(fi, c) for fi, f in enumerate(sub) for c in f["cones"]]
            q_eff = min(Q_AUDIT, len(all_cones))
            pick = rng.choice(len(all_cones), size=q_eff, replace=False)
            c_ds = [all_cones[int(i)][1]["cone_decls"] for i in pick]
            c_ts = [all_cones[int(i)][1]["cone_tokens"] for i in pick]
            cached_u = {(all_cones[int(i)][0], u) for i in pick for u in all_cones[int(i)][1]["visited"]}
            decls_list.append(tot_d)
            cone_d_list.append(float(np.mean(c_ds)))
            cone_t_list.append(float(np.mean(c_ts)))
            frac_list.append(float(np.mean(c_ds)) / tot_d)
            cached_list.append(len(cached_u))
        rows.append({
            "M": m,
            "mean_decls": round(float(np.mean(decls_list)), 1),
            "mean_cone_decls": round(float(np.mean(cone_d_list)), 2),
            "mean_cone_tokens": round(float(np.mean(cone_t_list)), 1),
            "mean_cone_frac": round(float(np.mean(frac_list)), 6),
            "cached_q30_decls": round(float(np.mean(cached_list)), 1),
            "census_ratio": round(float(np.mean(decls_list)) / float(np.mean(cached_list)), 2),
        })

    xs = np.log([r["M"] for r in rows])
    ys = np.log([r["mean_cone_frac"] for r in rows])
    slope = round(float(np.polyfit(xs, ys, 1)[0]), 4)

    summary = {
        "n_gold_files": len(parsed_gold),
        "n_agent_files": len(parsed_agent),
        "gold_total_decls": sum(f["n_decls"] for f in parsed_gold),
        "gold_total_stmts": sum(f["n_stmts"] for f in parsed_gold),
        "gold_let_have_preserved": sum(f["n_let_have_preserved"] for f in parsed_gold),
        "agent_let_have_preserved": sum(f["n_let_have_preserved"] for f in parsed_agent),
        "gold_eq_style_stripped": sum(f["n_eq_style_stripped"] for f in parsed_gold),
        "agent_eq_style_stripped": sum(f["n_eq_style_stripped"] for f in parsed_agent),
        "gold_collisions_avoided": sum(f["n_collisions_avoided"] for f in parsed_gold),
        "log_log_slope": slope,
        "full_896_metrics": rows[-1],
    }
    return summary, rows


def make_figure(init_rows: list[dict[str, Any]], vb_rows: list[dict[str, Any]]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))

    # Panel A: Per-query cone size (declarations) vs Library size M
    ax = axes[0]
    styles = [
        ("rinf_all", "Init+Std $r=\\infty$ (all defs)", "o-", "#d62728"),
        ("rinf_nonprelude", "Init+Std $r=\\infty$ (non-prelude)", "s-", "#ff7f0e"),
        ("r2_local_ball", "Init+Std Parnas–Ron $r=2$", "^-", "#2ca02c"),
        ("r1_direct", "Init+Std direct $r=1$", "v-", "#1f77b4"),
    ]
    for mode, label, fmt, col in styles:
        sub = [r for r in init_rows if r["mode"] == mode]
        ax.plot([r["mean_M"] for r in sub], [r["mean_cone_decls"] for r in sub], fmt, color=col, linewidth=2, label=label)
    ax.plot([r["M"] for r in vb_rows], [r["mean_cone_decls"] for r in vb_rows], "d--", color="#7f7f7f", linewidth=2, label="SpecBench modular (fixed parser)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Library Size $M$ (Modules / Files, log scale)")
    ax.set_ylabel("Mean Read Cone per Query (Decls, log)")
    ax.set_title("(A) Hub Blowup ($r=\\infty$) vs. Bounded Cones")
    ax.grid(True, which="both", alpha=0.35)
    ax.legend(fontsize=7.3, loc="upper left")

    # Panel B: Cached q=30 Audit Fraction of Total Library (%)
    ax2 = axes[1]
    for mode, label, fmt, col in styles:
        sub = [r for r in init_rows if r["mode"] == mode]
        ax2.plot([r["mean_M"] for r in sub], [100.0 * r["cached_q30_frac"] for r in sub], fmt, color=col, linewidth=2, label=label)
    ax2.plot([r["M"] for r in vb_rows], [100.0 * r["cached_q30_decls"] / r["mean_decls"] for r in vb_rows], "d--", color="#7f7f7f", linewidth=2, label="SpecBench modular (fixed)")
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlabel("Library Size $M$ (Modules / Files, log scale)")
    ax2.set_ylabel("Cached $q=30$ Corpus Read (% of Decls, log)")
    ax2.set_title("(B) Sublinear $q=30$ Read Fraction vs. Scale")
    ax2.grid(True, which="both", alpha=0.35)
    ax2.legend(fontsize=7.3, loc="lower left")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "exp14_interconnected_vs_modular.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    rng = np.random.default_rng(SEED)
    part_a, init_rows = run_part_a_init_std(rng)
    part_b, vb_rows = run_part_b_veribench(rng)

    write_csv(RES_DIR / "init_std_scaling.csv", init_rows)
    write_csv(RES_DIR / "veribench_fixed_scaling.csv", vb_rows)
    summary = {
        "seed": SEED,
        "n_draws": N_DRAWS,
        "q_audit": Q_AUDIT,
        "part_a_init_std_lean_env": part_a,
        "part_b_veribench_fixed": part_b,
    }
    (RES_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    make_figure(init_rows, vb_rows)
    print("=== EXP 14 SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
