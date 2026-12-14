"""One deterministic CPU replay. All writes go under this experiment."""
import argparse
import csv
import json
import platform
from pathlib import Path

import numpy as np
import scipy

import certify08 as c
import composition08
import power08
import witness08
from inputs08 import HERE, ROOT, audit, release, verify

TRIALS = 5000
SEED = 20261214
RULES = ("rectangle", "coupled", "sequence")


def save_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.10g}" if isinstance(v, float) else v for k, v in row.items()})


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def simulate(model, groups, ranks, design, seed, trials):
    rng = np.random.default_rng(seed)
    looks = np.array([q for q in c.LOOKS if design != "quartiles" or q % 4 == 0])
    batches = []
    for start in range(0, trials, 100):
        indices = c.orders(rng, min(100, trials - start), design, ranks)
        panel = groups[np.arange(4), indices]
        batches.append(c.decisions(model, panel, looks, design != "independent"))
    return looks, {k: np.concatenate([b[k] for b in batches]) for k in batches[0]}


def counts(picks, full):
    n = len(picks)
    good, abstain = int((picks == full).sum()), int((picks == -1).sum())
    issued = n - abstain
    wrong = issued - good
    lower, left, right = audit.interval(good, n)
    safe, a, b = audit.interval(n - wrong, n)
    return dict(n=n, correct=good, wrong=wrong, abstain=abstain, correct_lo95=left,
                correct_hi95=right, wrong_lo95=1-b, wrong_hi95=1-a,
                wrong_per_panel=wrong/n, wrong_per_issued=wrong/issued if issued else None,
                lower_correct=lower, upper_wrong=1-safe, meets_rates=lower >= .95 and 1-safe <= .05)


def first(picks):
    release.require((picks[:, -1] >= 0).all(), "undecided census")
    idx = (picks >= 0).argmax(axis=1)
    return idx, picks[np.arange(len(idx)), idx]


def summarize(looks, data, full, meta):
    curves, costs, gaps = [], [], []
    n = len(data["tokens"])
    total = data["tokens"][:, -1]
    half = list(looks).index(128)
    for rule in RULES:
        picks = data[rule]
        if rule != "sequence":
            release.require(np.all((picks == -1) | (picks == full)), "invalid robust certificate")
        idx, label = first(picks)
        rows = []
        for j, q in enumerate(looks):
            stats = counts(np.where(idx <= j, label, -1), full)
            rows.append(dict(**meta, rule=rule, q=int(q), **stats))
        curves.extend(rows)
        cost = data["tokens"][np.arange(n), idx]/total
        costs.append(dict(**meta, rule=rule, first_passing_q=next(
            (r["q"] for r in rows if r["meets_rates"]), None),
            half_pass=rows[half]["meets_rates"], correct_half=rows[half]["correct"],
            wrong_half=rows[half]["wrong"], wrong_ever=int((label != full).sum()),
            mean_q=float(looks[idx].mean()), sd_q=float(looks[idx].std(ddof=1)),
            token_share=float(cost.mean()), p025=float(np.quantile(cost, .025)),
            p975=float(np.quantile(cost, .975)), at_census=int((idx == len(looks)-1).sum()),
            cs_violations=int(data["outside"].sum()) if rule == "sequence" else None))
    for rule, picks in (("delta", data["delta"]), ("plugin", data["plugin"][:, half])):
        curves.append(dict(**meta, rule=rule, q=128, **counts(picks, full)))
    for k, (i, j) in enumerate(zip(c.I, c.J)):
        observed = data["gaps"][:, k]
        valid = np.isfinite(observed)
        gaps.append(dict(**meta, left=release.CELLS[i], right=release.CELLS[j],
                         n=int(valid.sum()), gap_sd=float(observed[valid].std(ddof=1)),
                         rms_se=float(np.sqrt(np.mean(data["se"][valid, k]**2)))))
    return curves, costs, gaps


def replay(root, out):
    out.mkdir(exist_ok=True, parents=True)
    model, groups, ranks, provenance = verify(root)
    base = root / release.MATH
    provenance.update(seed=SEED, panels_per_stream=TRIALS, python=platform.python_version(),
                      numpy=np.__version__, scipy=scipy.__version__, cpu=platform.machine())
    save_json(out / "inputs.json", provenance)
    for name, rows in composition08.run(base).items():
        save_csv(out / (name + ".csv"), rows)
    evidence = release.read(base / "results/independent_candidate/audit.json")
    save_json(out / "power.json", power08.plan(evidence))
    print("Verified replay, composition and planning tables saved", flush=True)
    curves, costs, gaps, raw = [], [], [], {}
    streams = np.random.SeedSequence(SEED).spawn(14)
    for i, design in enumerate(c.DESIGNS):
        for j, split in enumerate(("validation", "test")):
            child = 8 + 2*i + j
            looks, data = simulate(model, groups, ranks, design, streams[child], TRIALS)
            meta = dict(design=design, split=split, child=child)
            result = summarize(looks, data, release.CELLS.index(provenance["winner"]), meta)
            for target, rows in zip((curves, costs, gaps), result):
                target.extend(rows)
            print(split, design, "correct by half, first passing, mean q",
                  [(r["rule"], r["correct_half"], r["first_passing_q"], r["mean_q"])
                   for r in result[1]], flush=True)
            # Compact per-panel evidence. No prompts or textual response data.
            for name, arr in dict(data, looks=looks).items():
                if name == "tokens":
                    arr = arr.astype(np.int32)
                elif arr.dtype.kind == "i":
                    arr = arr.astype(np.int16)
                raw[f"{design}_{split}_{name}"] = arr
    for r in costs:
        same = [s for s in costs if r["design"] == s["design"] and r["rule"] == s["rule"]]
        r["both_pass"] = all(s["half_pass"] for s in same)
    save_csv(out / "certification.csv", curves)
    save_csv(out / "stopping.csv", costs)
    save_csv(out / "gap_variation.csv", gaps)
    np.savez_compressed(out / "panels.npz", **raw)
    save_json(out / "obstruction.json", witness08.obstruction(base, groups))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    release.require(args.out.resolve().is_relative_to(HERE)
                    and not args.out.resolve().is_relative_to(args.root.resolve()), "invalid output")
    replay(args.root.resolve(), args.out.resolve())
