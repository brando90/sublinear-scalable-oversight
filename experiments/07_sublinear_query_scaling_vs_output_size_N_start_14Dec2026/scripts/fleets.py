"""Verify the two frozen corpus views and sample occurrence-indexed fleets."""
import hashlib
import json
import os
import runpy
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "results"
SEED = 20261214
SIZES = (100, 1000, 10000, 100000, 1000000)


def stream(*keys):
    """Stable, independent child streams even when the execution order changes."""
    return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=keys))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def file_hash(paths):
    """Reproduce the ordered Experiment 03 and 04 checksums byte for byte."""
    h = hashlib.sha256()
    for p in paths:
        h.update(p.name.encode())
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def load_inputs():
    paths = {}
    for key, pattern in {
        "judges": "02_*/results/empirical_dt_results.json",
        "corpora": "03_*/results/input_provenance.json",
        "parse": "03_*/scripts/run_exp03_spec_dependency_dt.py",
        "pointer": "04_*/results/exp04_spec_witness_results.json",
        "names": "04_*/scripts/run_exp04_spec_witness_amplification.py",
        "panel": "05_*/results/exp05_correlated_and_dist_results.json",
    }.items():
        paths[key], = HERE.parent.glob(pattern)
    inputs = {str(p.relative_to(HERE.parents[1])): digest(p.read_bytes()) for p in paths.values()}
    old = OUT / "input_provenance.json"
    if old.exists() and json.loads(old.read_text())["sources"] != inputs:
        raise ValueError("An earlier study changed since the recorded run")

    def read(key):
        return json.loads(paths[key].read_text())

    rates = read("judges")["d2_ttj28"]["splits"]["primary_def_le2.5_val_ge4.5"]
    argon = rates["judges_flag_le3"]["gemini-4-argon"]
    panel = read("panel")["part_a_correlated_budget"]
    s, a = [argon[k] for k in ("sensitivity_s", "fpr_alpha")]
    rho = panel["mean_cross_family_rho"]
    if (s["k"], s["n"], a["k"], a["n"], rho) != (27, 41, 1, 96, 0.775121):
        raise ValueError("Unexpected judge parameters")
    if abs(panel["design_effect_M3"] - (1 + 2 * rho)) > 1e-9:
        raise ValueError("Inconsistent triplet variance multiplier")
    parse = runpy.run_path(str(paths["parse"]))["parse_lean_spec_graph"]
    extract = runpy.run_path(str(paths["names"]))["extract_theorem_names"]
    source = read("corpora")
    proto = read("pointer")["prototype_a"]
    root = Path(os.environ.get("VERIBENCH_DATASET", Path(source["agent_root"]).parent))
    prov = {"sources": inputs, "s": s, "alpha": a, "rho": rho,
            "design_effect": panel["design_effect_M3"], "panel_n": panel["n_items"]}
    cones, files, selected = [], [], []
    for kind, subdir, expected in (("gold", "lean_src/veribench", 4532),
                                   ("agent", "generated_agents", 524)):
        group = sorted((root / subdir).rglob("*.lean"))
        sha = file_hash(group)
        if sha != source[kind + "_corpus_sha256"] or len(group) != source[kind + "_n_files"]:
            raise ValueError(f"Wrong {kind} corpus: {len(group)} files, SHA-256 {sha}")
        start = len(cones)
        for p in group:
            specs = parse(p)["theorems"]
            rel = str(p.relative_to(root))
            for ordinal, spec in enumerate(specs):
                files.append([rel, ordinal, spec["theorem"], spec["cone_size"]])
                cones.append(spec["cone_size"])
            if kind == "gold" and len(selected) < 50:
                names = extract(p)
                if len(names) >= 6:
                    selected.append((p, len(names), len(specs)))
        if len(cones) - start != expected or sha != file_hash(group):
            raise ValueError(f"Unstable or unexpected {kind} inputs")
        prov[kind] = dict(root=subdir, files=len(group), sha256=sha, statements=expected,
                          mean_cone=float(np.mean(cones[start:])))
    sizes = [k for _, k, _ in selected]
    if (len(sizes) != 50 or [min(sizes), max(sizes)] !=
            [proto["theorems_per_file_min"], proto["theorems_per_file_max"]] or
            file_hash([p for p, _, _ in selected]) != proto["corpus_sha256"]):
        raise ValueError("Experiment 04 file selection changed")
    prov["prototype_a"] = {"files": len(sizes), "sha256": proto["corpus_sha256"],
                           "prior_q10": next(row["tau_amplified_k4_crosscheck"]
                                             for row in proto["by_q"] if row["q"] == 10)}
    prov["unit_key"] = "relative path, zero-based ordinal, parsed name, local cone size"
    prov["ordered_units_sha256"] = digest(json.dumps(files, separators=(",", ":")).encode())
    return prov, np.array(cones, dtype=np.int32), [
        (str(p.relative_to(root)), k, clean) for p, k, clean in selected]


def fleet(n, cones):
    rng = stream(0, n)
    ids = rng.integers(len(cones), size=n, dtype=np.int32)
    mask = np.zeros(n, dtype=bool)
    mask[rng.choice(n, size=3*n//10, replace=False)] = True
    single = int(rng.integers(n))
    info = dict(N=n, agents=int((ids >= 4532).sum()), distinct_units=len(np.unique(ids)),
                mean_cone=float(cones[ids].mean()), hub=n//4532, defects=int(mask.sum()),
                hidden_slot=single, ids_sha256=digest(ids.astype("<i4").tobytes()),
                mask_sha256=digest(mask.tobytes()))
    return mask, info
