#!/usr/bin/env python3
"""Finite checks for preregistered inspection budgets. No random sampling or floats."""
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path
import argparse
import json


def minimum(h, b, multiplier):
    """Smallest r such that multiplier times the disjoint count is at most M."""
    if not (1 <= b <= h and multiplier in (19, 20)):
        raise ValueError((h, b, multiplier))
    m = comb(h, b)
    return next(r for r in range(h + 1) if multiplier * comb(h - r, b) <= m)


def product_minimum(h, b, multiplier):
    """Survival probability by drawing one previously unseen file at a time."""
    miss = Fraction(1)
    for r in range(1, h + 1):
        previous = miss
        miss *= Fraction(h - b - r + 1, h - r + 1)
        if multiplier * miss <= 1:
            assert multiplier * previous > 1
            return r
    raise AssertionError("Census failed to detect a nonempty defect set")


def compare(h, b, multiplier):
    r = minimum(h, b, multiplier)
    assert 1 <= r <= h
    assert multiplier * comb(h - r + 1, b) > comb(h, b)
    if b == 1:
        assert r == h - h // multiplier
    return r, product_minimum(h, b, multiplier)


def check_subsets(h, b, r):
    """Explicitly test every pair and both margins, including empty rows."""
    files = range(h)
    reviews = list(map(frozenset, combinations(files, r)))
    placements = list(map(frozenset, combinations(files, b)))
    col = [0] * len(placements)
    for review in reviews:
        row = 0
        for j, placement in enumerate(placements):
            if review.isdisjoint(placement):
                row += 1
                col[j] += 1
        assert row == comb(h - r, b), (h, b, r, review)
    assert col == [comb(h - b, r)] * len(placements), (h, b, r)
    return len(reviews) * len(placements)


def grid():
    for h in range(1, 101):
        for b in range(1, h + 1):
            for multiplier in (19, 20):
                yield h, b, multiplier


def verify():
    cells = []
    for h, b, multiplier in grid():
        r, expected = compare(h, b, multiplier)
        assert r == expected, (h, b, multiplier, r, expected)
        cells.append([h, b, multiplier, r])
    matrices = [[h, b, r, check_subsets(h, b, r)] for h in range(1, 9)
                for b in range(1, h + 1) for r in range(h + 1)]
    assert len(cells) == 10100 and len(matrices) == 240
    report = dict(requested=len(cells) + len(matrices), executed=len(cells) + len(matrices),
                  budget_cells=len(cells), matrices=len(matrices), pairs=sum(m[-1] for m in matrices),
                  failed=0, invalid=0, skipped=0, max_abs_error=0, verdict="SUPPORTED")
    return report, cells, matrices


def budget_rows(h):
    return [dict(unsupported=h, hidden=b, allowed_5pct=minimum(h, b, 19),
                 zero_alarms=minimum(h, b, 20)) for b in (1, 5) if b <= h]


def illustrate(ledger):
    """Convert only the observed number of failures, never a predicted defect label."""
    coverage = json.loads(ledger.read_text())["gates"]["H22b"]
    assert coverage["n"] == 100 and 0 <= coverage["count"] <= 100
    return {"conditional": budget_rows(100 - coverage["count"]), "reference": budget_rows(100)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Optional directory for fresh machine-readable files")
    parser.add_argument("--coverage", type=Path, help="Illustrate only, using Experiment 22 summary.json")
    args = parser.parse_args()
    if args.coverage:
        report = illustrate(args.coverage)
        records = {"illustration.json": json.dumps(report, indent=2) + "\n"}
    else:
        report, cells, matrices = verify()
        records = {"summary.json": json.dumps(report, indent=2) + "\n",
                   "budgets.csv": "unsupported,hidden,multiplier,minimum\n" +
                                  "".join(",".join(map(str, row)) + "\n" for row in cells),
                   "incidence.csv": "unsupported,hidden,reviewed,pairs\n" +
                                    "".join(",".join(map(str, row)) + "\n" for row in matrices)}
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        for file, data in records.items():
            with (args.out / file).open("x") as f:
                f.write(data)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
