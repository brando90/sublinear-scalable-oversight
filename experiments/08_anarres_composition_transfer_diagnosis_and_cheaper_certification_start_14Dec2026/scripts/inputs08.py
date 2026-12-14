"""Validate the math release before replay. Never write into the source checkout."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
PRIOR = HERE.parent / "06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026"
sys.path.insert(0, str(PRIOR / "scripts"))
import audit
import release

ROOT = Path.home() / "anarres-readonly"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root):
    base = root / release.MATH
    revision = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
    release.require(revision == release.REV, "wrong Anarres revision")
    manifest = base / "MANIFEST.sha256"
    previous = release.read(PRIOR / "results/input_provenance.json")["anarres_sha256"]
    release.require(sha(manifest) == previous[str(release.MATH / manifest.name)], "manifest drift")
    entries = [line.split("  ", 1) for line in manifest.read_text().splitlines()]
    for digest, name in entries:
        release.require(sha(base / name) == digest, f"upstream drift in {name}")
    report = json.loads(subprocess.check_output(
        [sys.executable, "-B", base / "scripts/inspect_release.py", "--json"], text=True))
    groups, split = release.load_groups(base)
    frozen = release.load_forecast(base)
    scores, replay = audit.check_replay(frozen, groups, report)
    release.require(np.count_nonzero(scores == scores.max()) == 1, "no unique full winner")
    ranks, composition = check_inputs(base, groups)
    provenance = dict(revision=revision, manifest_sha256=sha(manifest), files_verified=len(entries),
                      experiment06={f: sha(PRIOR / "scripts" / f) for f in ("audit.py", "release.py")},
                      protocol_sha256=sha(HERE / "PROTOCOL.md"), splits=split,
                      uniform=composition, replay=replay, ranking=scores.tolist(),
                      winner=release.CELLS[scores.argmax()])
    return frozen, groups, ranks, provenance


def check_inputs(base, groups):
    """Form difficulty ranks using ONLY earlier screening features plus ID tie breaks."""
    folder = base / "results/independent_candidate"
    selected = release.read(folder / "14b_uniform_v4_256_manifest.json")["selected"]
    release.require(len({r["example_id"] for r in selected}) == len(selected) == 256,
                    "bad composition roster")
    orders, counts, subset = [], {}, []
    for c, name, panel in zip(release.CELLS, release.NAMES, groups):
        source = base / "data/training_cells" / f"14b_{name}_v4_256.jsonl"
        rows = sorted(map(json.loads, source.read_text().splitlines()), key=lambda r: r["example_id"])
        ids = [r["example_id"] for r in rows]
        prior = [r["v4_abc_selection"] for r in rows]
        release.require(all(p["example_id"] == key and 0 <= p["p_success_abc"] <= 1
                            and 0 <= p["mean_tokens_abc"] <= 12288
                            for key, p in zip(ids, prior)), "invalid screening feature")
        orders.append(sorted(range(len(ids)), key=lambda i: (
            prior[i]["p_success_abc"], prior[i]["mean_tokens_abc"], ids[i])))
        keys = {r["example_id"] for r in selected if r["source_cell"] == c}
        release.require(len(keys) == 64 and keys <= set(ids), "blend membership mismatch")
        counts[c] = len(keys)
        subset.extend(panel[i] for i, key in enumerate(ids) if key in keys)
    mass, tokens = np.asarray(subset).T
    rho, coverage = audit.coordinates(mass.sum(), (mass**2).sum(), tokens.sum(), 256)
    measured = release.read(folder / "uniform_prerl_measurement.json")
    release.require(np.allclose([rho, coverage], [measured["usable_advantage_mass_per_1m_generated_tokens"],
                    measured["admitted_advantage_neff_fraction"]], rtol=0, atol=1e-9), "blend drift")
    return np.array(orders), dict(counts=counts, rho=rho, coverage=coverage)
