"""Recompute all exact arithmetic checks from the preregistered design."""
import csv
import json
from pathlib import Path
import sys

import pytest

EXP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP / "scripts"))
import verify_review as review


def test_every_record():
    report, cells, matrices = review.verify()
    assert report == json.loads((EXP / "results/summary.json").read_text())
    for filename, rows in (("budgets.csv", cells), ("incidence.csv", matrices)):
        with (EXP / "results" / filename).open() as f:
            csv_rows = csv.reader(f)
            next(csv_rows)
            assert [list(map(int, row)) for row in csv_rows] == rows


def test_boundaries():
    assert review.budget_rows(0) == []
    assert review.minimum(19, 1, 19) == 18
    assert review.minimum(19, 1, 20) == 19
    assert review.minimum(20, 1, 20) == 19
    for mult in (19, 20):
        assert review.minimum(100, 100, mult) == 1
        assert review.minimum(1, 1, mult) == 1
    for args in [(0, 0, 19), (10, 0, 20), (3, 4, 20), (3, 2, 18)]:
        with pytest.raises(ValueError):
            review.minimum(*args)


def test_illustration_uses_final_coverage():
    ledger, = EXP.parent.glob("22_*/results/census/summary.json")
    assert review.illustrate(ledger) == json.loads((EXP / "results/illustration.json").read_text())
