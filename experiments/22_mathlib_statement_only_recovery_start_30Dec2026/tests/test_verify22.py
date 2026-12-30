"""Regression tests for the standalone receipt audit."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_numbers as verify


def test_task_draws_preserve_multiplicity():
    rows = [dict(task="a", status="pass"), dict(task="a", status="timeout"),
            dict(task="b", status="pass"), dict(task="c", status="pass")]
    report = verify.decide(rows, verify.accepted, 3)
    assert report == dict(verify.base.interval(rows, verify.accepted), minimum=3, verdict="SUPPORTED")
    assert report["count"] == report["tasks"] == 3
    assert verify.decide(rows, verify.accepted, 4)["verdict"] == "NOT_SUPPORTED"


def test_type_ledgers_cannot_silently_drop_or_duplicate_a_family():
    rows = [dict(module="x", status="pass")]
    attempts = [dict(module="x", model=m, rc=0, status="type_mismatch",
                     compatible=False, candidate_type="Nat") for m in verify.base.MODELS]
    assert set(verify.check_types(rows, attempts)["x"]) == set(verify.base.MODELS)
    with pytest.raises(AssertionError):
        verify.check_types(rows, attempts[:-1])
    with pytest.raises(AssertionError):
        verify.check_types(rows, attempts[:-1] + attempts[:1])
    with pytest.raises(AssertionError):
        verify.check_types([dict(module="x", status="timeout")], attempts)


def test_no_unlinked_contracts_or_extra_axioms():
    r = dict(seconds=1, rc=0, error_count=0, status="pass", target="f", target_type="Nat → Nat",
             n=1, linked=["correct"], direct=[], inventory=["correct"], axioms=["propext"])
    verify.check_contract(r)
    for update in [dict(linked=[]), dict(direct=["another"]), dict(axioms=["sorryAx"])]:
        with pytest.raises(AssertionError):
            verify.check_contract({**r, **update})
