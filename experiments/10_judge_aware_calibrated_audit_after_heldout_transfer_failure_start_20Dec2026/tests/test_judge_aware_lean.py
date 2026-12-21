"""Exact integer checks for the conditional claims in JudgeAwareAudit.lean."""
import hashlib
import itertools
import json
from math import comb
from pathlib import Path
import random
import re
import runpy

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261220


def tail(p, d, q, k):
    """Direct binomial weights, independent of Lean's first-draw recurrence."""
    return sum(comb(q, i) * p**i * (d-p)**(q-i) for i in range(max(0, k), q+1))


def reversal(case):
    s, a, d, m, r, q, k = case
    mixed = tail(m*s + (r-m)*a, r*d, q, k)
    clean = tail(r*a, r*d, q, k)
    assert not (19 * (r*d)**q <= 20 * mixed and 20 * clean <= (r*d)**q)
    return mixed, clean


def draw_case(rng):
    d = rng.randint(1, 30)
    a = rng.randint(0, d)
    r = rng.randint(1, 10)
    q = rng.randint(1, 100)
    return rng.randint(0, a), a, d, rng.randint(0, r), r, q, rng.randint(0, q+1)


def test_exact_binomial_reversal():
    assert reversal((0, 1, 29, 3, 10, 2, 1)) == (4011, 5700)
    for d in range(1, 5):
        for a in range(d+1):
            for s, m, q in itertools.product(range(a+1), range(4), range(7)):
                for k in range(-1, q+2):
                    lo, hi = reversal((s, a, d, m, 3, q, k))
                    assert lo <= hi
                    if s == a or m == 0:
                        assert lo == hi
                    elif 1 <= k <= q:
                        assert lo < hi
    rng = random.Random(SEED)
    for _ in range(1000):
        lo, hi = reversal(draw_case(rng))
        assert lo <= hi


def test_selective_soundness_by_enumeration():
    # Each outcome is abstention or (positive gap, correct decision).
    outcomes = [None, *itertools.product([False, True], repeat=2)]
    for worlds in itertools.product(outcomes, repeat=5):
        selected = [x for x in worlds if x is not None]
        if not selected:  # Outside the theorem's nonempty-decision hypothesis.
            continue
        n = len(selected)
        good = sum(gap for gap, _ in selected)
        missed = sum(gap and not ok for gap, ok in selected)
        correct = sum(ok for _, ok in selected)
        # Fix candidate budgets independently of observed counts. Check the
        # implication for every pair satisfying the two error hypotheses.
        d = 10
        for delta, epsilon in itertools.product(range(d+1), repeat=2):
            if d*(n-good) <= delta*n and d*missed <= epsilon*good:
                assert max(0, d-delta-epsilon)*n <= d*correct


def test_all_declarations_checked_on_this_source():
    receipt = json.loads((ROOT / "results/lean_check.json").read_text())
    src = ROOT.parents[1] / "lean/SublinearOversight/JudgeAwareAudit.lean"
    assert hashlib.sha256(src.read_bytes()).hexdigest() in (ROOT / "logs/builds.txt").read_text()
    names = re.findall(r"^(?:def|theorem) (\w+)", src.read_text(), re.M)
    expected = {"SublinearOversight.JudgeAwareAudit." + name for name in names}
    assert expected and expected == set(receipt["axioms"])
    assert receipt["outcome"] == "passed" and receipt["toolchain_pin"] == "leanprover/lean4:v4.36.0"
    for axioms in receipt["axioms"].values():
        assert set(axioms) <= {"propext", "Classical.choice", "Quot.sound"}


if __name__ == "__main__":
    # Optional independent reporting harness, with no rounding tolerance.
    tool = Path.home() / "agents-config/skills/proof-lean-numeric/scripts/numeric_check.py"
    report = runpy.run_path(str(tool))["check"](reversal, draw_case, 1000, SEED, 0, relation="le")
    print(json.dumps(report, sort_keys=True))
    assert report["outcome"] == "passed"
