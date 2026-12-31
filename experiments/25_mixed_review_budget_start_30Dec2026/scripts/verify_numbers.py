"""Check upper and strict lower certificates by products and independent enumeration."""
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
import json
from math import comb, prod
from pathlib import Path
import time

HERE = Path(__file__).resolve().parents[1]
TARGET = Q(1, 20)


@lru_cache(None)
def avoid(total, bad, take):
    """Draw one at a time, with the empty product equal to one."""
    assert 0 <= bad <= total and 0 <= take <= total
    return prod((Q(max(total-bad-i, 0), total-i) for i in range(take)), start=Q(1))


def explicit():
    cells = 0
    comparisons = 0
    for n in range(1, 8):
        for h in range(n+1):
            # Group by quota and omission split using all subsets, including the empty inspection.
            def group(bits):
                return ((bits >> h).bit_count(), (bits & ((1 << h)-1)).bit_count())
            sets = {}
            for mask in range(2**n):
                sets.setdefault(group(mask), []).append(mask)
            for ((s, r), audits), ((a, b), defects) in product(sets.items(), repeat=2):
                if not a+b:
                    continue
                exact = avoid(n-h, a, s)*avoid(h, b, r)
                by_count = Q(comb(n-h-s, a)*comb(h-r, b), len(defects))
                assert exact == by_count
                for audit in audits:
                    assert sum(not (audit & d) for d in defects) == exact*len(defects)
                for defect in defects:
                    assert sum(not (defect & i) for i in audits) == exact*len(audits)
                cells += 1
                comparisons += len(defects)*len(audits)
    return cells, comparisons


def verify(row):
    h, k, c, B, fixed = [row[key] for key in ("H", "K", "c", "mixed", "fixed")]
    assert 0 < B <= fixed <= 50-h+c*h
    U = [(s, r, Q(w)) for s, r, w in row["quotas"]]
    L = [(b, Q(w)) for b, w in row["adversary"]]
    attacks = [b for b in range(h+1) if 0 <= k-b <= 50-h]
    assert all(0 <= s <= 50-h and 0 <= r <= h and s+c*r <= B and w > 0 for s, r, w in U)
    assert all(b in attacks and w > 0 for b, w in L)
    assert sum(w for _, _, w in U) == sum(w for _, w in L) == 1

    def loss(s, r, b):
        return avoid(50-h, k-b, s)*avoid(h, b, r)

    high = max(sum(w*loss(s, r, b) for s, r, w in U) for b in attacks)
    assert high <= TARGET
    # Check even dominated pairs at B-1. Independently verify pure optimum
    # by testing each affordable pair at or below the purported fixed budget.
    low = Q(1)
    best = None
    for s, r in product(range(51-h), range(h+1)):
        cost = s+c*r
        if cost < B:
            v = sum(w*loss(s, r, b) for b, w in L)
            assert v > TARGET
            low = min(low, v)
        if cost <= fixed and all(loss(s, r, b) <= TARGET for b in attacks):
            best = cost if best is None else min(cost, best)
    assert low > TARGET and best == fixed
    if c == 1:
        assert avoid(50, k, B) <= TARGET < avoid(50, k, B-1)
    assert (max(loss(50-h, 0, b) for b in attacks) == 0) == (k > h)
    return high, low


def summarize(data):
    census, = HERE.parent.glob("24_*/results/summary.json")
    panel = json.loads(census.read_text())
    scenarios = sorted({8, 50-panel["counts"]["certified"]})
    expected = list(product(scenarios, [1, 5, 10], range(1, 51)))
    assert [(r["H"], r["c"], r["K"]) for r in data] == expected
    cells, comparisons = explicit()
    groups = []
    for h, c in product(scenarios, [1, 5, 10]):
        rows = [r for r in data if r["H"] == h and r["c"] == c]
        savings = [r["fixed"]-r["mixed"] for r in rows]
        selected = []
        for r in rows:
            upper, lower = verify(r)
            if c == 10 and r["K"] in {1, 5, 10, savings.index(max(savings))+1}:
                selected.append(dict(**r, upper_miss=str(upper), lower_miss=str(lower)))
        groups.append(dict(H=h, c=c, automatic_first=h+1 if h < 50 else None,
                           improved=sum(x > 0 for x in savings), maximum=max(savings),
                           first_k=savings.index(max(savings))+1, examples=selected))
    return dict(budgets=len(data), small_cells=cells, subset_pairs=comparisons,
                arithmetic="PASS", H25b="SUPPORTED" if all(
                    g["improved"] for g in groups if g["c"] == 10) else "NOT_SUPPORTED", groups=groups)


if __name__ == "__main__":
    import sys
    start = time.monotonic()
    folder = HERE/"results"
    summary = summarize([json.loads(r) for r in (folder/"certificates.jsonl").read_text().splitlines()])
    dest = folder/"summary.json"
    if "--write" in sys.argv:
        dest.write_text(json.dumps(summary, indent=2)+"\n")
    else:
        assert summary == json.loads(dest.read_text())
    print(summary["budgets"], "budgets,", summary["small_cells"], "cells,", summary["subset_pairs"],
          "subset pairs,", summary["H25b"], round(time.monotonic()-start, 3), "seconds")
