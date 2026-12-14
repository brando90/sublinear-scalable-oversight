"""Verify frozen inputs and reconstruct Stage-D groups without writing upstream."""
import csv
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[1]
REV = "67e10457d40edca9efaaf5673f31fb3a83523ce0"
MATH = Path("experiments/mathematics/environment-utility")
VERO = Path("data/formal-verification/vero")
ANALYSIS = VERO / "measurement-analysis.codex-sol-v1.json"
MEASUREMENT = VERO / "results/repeated-measurement.codex-sol-v2/measurement.json"
CELLS = ("HH", "HL", "LH", "LL")
NAMES = ("high_mixed_high_adm", "high_mixed_low_adm", "low_mixed_high_adm", "low_mixed_low_adm")
BUDGETS = (8000000, 16000000, 24000000)
N, G = 256, 8


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def table(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def local_receipt(number):
    return next((REPO / "experiments").glob(f"{number:02d}_*/results/" + {
        2: "empirical_dt_results.json", 3: "exp03_spec_dependency_results.json",
        5: "exp05_correlated_and_dist_results.json"}[number]))


def manifest(root):
    """Pin inspector dependencies, analysis data and study context, including prior results."""
    base = root / MATH
    ledger = read(base / "results/evidence_ledger.json")
    paths = {Path("README.md"), VERO / "README.md", MEASUREMENT, ANALYSIS,
             VERO / "aggregate_codex_sol_measurements.py",
             Path("experiments/cyber/formal-verification/README.md"),
             Path("experiments/cyber/formal-verification/public-evidence/results/summary.json")}
    for claim in ledger["claims"]:
        paths.update(MATH / f for f in claim["artifacts"])
    for pattern in ("MANIFEST.sha256", "README.md", "results/evidence_ledger.json",
                    "scripts/*.py", "results/prospective/*.json", "results/prospective/README.md",
                    "data/prerl_measurements/14b/*.json", "results/mechanism/prerl_rho_h.csv",
                    "data/training_cells/*.jsonl", "data/heldout_eval/*.jsonl",
                    "results/sensitivity/sensitivity_summary.json",
                    "results/sensitivity/near_duplicate_eval_sensitivity.json",
                    "results/sensitivity/near_duplicate_endpoint_summary.json"):
        paths.update(p.relative_to(root) for p in base.glob(pattern))
    local = [local_receipt(i) for i in (2, 3, 5)]
    local += list((REPO / "experiments").glob("0[1-5]_*/results.md"))
    local += [REPO / "experiments/ideas/roadmap_exp02_to_exp05.md", HERE / "PROTOCOL.md"]
    digests = {str(p): hashlib.sha256((root / p).read_bytes()).hexdigest() for p in sorted(paths)}
    for line in (base / "MANIFEST.sha256").read_text().splitlines():
        digest, rel = line.split("  ", 1)
        key = str(MATH / rel)
        if key in digests:
            require(digest == digests[key], f"Anarres manifest mismatch: {rel}")
    return {"anarres_commit": REV, "anarres_sha256": digests,
            "oversight_sha256": {str(p.relative_to(REPO)): hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in sorted(local)}}


def verify(root):
    revision = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
    require(revision == REV, f"expected Anarres {REV}, got {revision}")
    require(manifest(root) == read(HERE / "results/input_provenance.json"), "input hash drift")
    report = subprocess.check_output([sys.executable, "-B", root / MATH / "scripts/inspect_release.py",
                                      "--json"], text=True)
    return json.loads(report)


def group(rows):
    """Use integers throughout: seven times the leave-one-out mass, plus all tokens."""
    require(sorted(r["sample_index"] for r in rows) == list(range(G)), "broken group")
    require(all(type(r["math_correct"]) is bool and type(r["truncated"]) is bool
                and 0 <= r["num_tokens"] <= 12288 for r in rows), "invalid response")
    successes = sum(r["math_correct"] for r in rows)
    mass7 = sum(abs(G * r["math_correct"] - successes) for r in rows if not r["truncated"])
    tokens = sum(r["num_tokens"] for r in rows)
    require(tokens > 0 and 0 <= mass7 <= 32, "group outside contract")
    return mass7, tokens


def prompts(path):
    return [json.loads(line)["example_id"] for line in path.read_text().splitlines()]


def load_groups(base):
    evaluation = [key for p in sorted((base / "data/heldout_eval").glob("*.jsonl"))
                  for key in prompts(p)]
    require(len(set(evaluation)) == len(evaluation) == 1000, "evaluation panel drift")
    training = sorted((base / "data/training_cells").glob("*.jsonl"))
    require(len(training) == 16, "missing training cell")
    ids = {p.stem: prompts(p) for p in training}
    for keys in ids.values():
        require(len(set(keys)) == len(keys) == N and set(keys).isdisjoint(evaluation),
                "training/evaluation overlap or duplicate")
    panels, seen = [], set()
    for name in NAMES:
        rows = read(base / "data/prerl_measurements/14b" / (name + ".json"))["detail"]
        by_id = defaultdict(list)
        for row in rows:
            by_id[row["example_id"]].append(row)
        require(set(by_id) == set(ids[f"14b_{name}_v4_256"]) and seen.isdisjoint(by_id),
                "probe/training mismatch or within-scale overlap")
        seen.update(by_id)
        panels.append([group(by_id[key]) for key in sorted(by_id)])
    groups = np.array(panels, dtype=np.int64)
    return groups, split_checks(base, ids, evaluation)


def split_checks(base, ids, evaluation):
    """Post-review diagnostics only. These counts never filter or score a panel."""
    scales = {s: {key: c for c, name in zip(CELLS, NAMES)
                  for key in ids[f"{s}_{name}_v4_256"]} for s in ("1p7", "4b", "8b", "14b")}
    require(all(len(x) == N * 4 for x in scales.values()), "overlapping cells within scale")
    pool = set().union(*scales.values())
    train = set().union(scales["1p7"], scales["4b"], scales["8b"])
    shared = scales["8b"].keys() & scales["14b"].keys()
    reused = {c: sum(scales["14b"][key] == c for key in shared) for c in CELLS}
    sensitivity = base / "results/sensitivity"
    near = read(sensitivity / "sensitivity_summary.json")["near_duplicate_audit"]
    require(len(pool) == near["unique_training_prompts_across_scales"], "training size drift")
    restricted = read(sensitivity / "near_duplicate_eval_sensitivity.json")
    flagged = {r["prompt_id"] for r in near["flagged_prompt_ids_at_or_above_0.7"]}
    require(flagged == set(restricted["excluded_prompt_ids"]) and flagged <= set(evaluation)
            and len(flagged) == near["counts_at_or_above"]["0.7"], "screen mismatch")
    changes = [r["delta_pp"] for r in restricted["policies"] if r["policy"].startswith("14b_")]
    endpoint = next(r for r in read(sensitivity / "near_duplicate_endpoint_summary.json")
                    if r["scale"] == "14b")
    return {"unique_training_ids": len(pool), "training_slots": sum(map(len, ids.values())),
            "evaluation_ids": len(evaluation), "exact_overlap": len(pool.intersection(evaluation)),
            "8b_14b_shared": len(shared), "reuse_by_14b_cell": reused,
            "8b_14b_same_label": sum(scales["8b"][i] == scales["14b"][i] for i in shared),
            "train_scales_14b_shared": len(train.intersection(scales["14b"])),
            "near_duplicates": near["counts_at_or_above"], "metric": near["metric"],
            "restricted_14b_policies": len(changes), "max_abs_pass1_delta_pp": max(map(abs, changes)),
            "restricted_14b_endpoint_best": endpoint["best"]}


def load_forecast(base):
    f = read(base / "results/prospective/14b_final_frozen_forecast.json")
    require(f["uses_14b_rl_or_heldout_evaluation"] is False and
            f["model"] == "joint_signal_density_coverage", "wrong freeze")
    return f


def observed(base):
    rows = table(base / "results/sensitivity/14b_decision_margin_audit.csv")
    require(tuple(int(r["budget_tokens"]) for r in rows) == BUDGETS, "budget mismatch")
    utilities = np.array([[float(r[f"utility_{c}_pp"]) for c in CELLS] for r in rows])
    scored = read(base / "results/prospective/14b_final_frozen_forecast_score.json")
    for r in scored["forecast_vs_observed"]:
        i = BUDGETS.index(r["generated_action_tokens"])
        j = CELLS.index(r["cell"])
        require(abs(utilities[i, j] - r["observed_utility_pp"]) < 1e-6, "utility mismatch")
    return utilities
