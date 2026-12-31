"""Use fresh modules for each study to avoid collisions with older experiment scripts."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parents[1]
FOLLOW, = HERE.parent.glob("26_*")
MIXED, = HERE.parent.glob("25_*")


def native_checker():
    script = HERE/"scripts"/"verify_numbers.py"
    spec = importlib.util.spec_from_file_location("checker24", script)
    module = importlib.util.module_from_spec(spec)
    original = sys.path.copy()
    try:
        sys.path.insert(0, str(script.parent))
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = original
    return module


@pytest.mark.parametrize("script", [HERE/"scripts/verify_numbers.py",
                                    MIXED/"scripts/verify_numbers.py",
                                    FOLLOW/"scripts/verify_replay.py"])
def test_all_receipts(script):
    subprocess.run([sys.executable, str(script)], check=True)


def test_distinct_legal_return_is_not_enough():
    verifier = native_checker()
    point = {"domain", "expected", "different"}
    assert not verifier.classify({"retain"}, point)["certified"]
    point.add("violation")
    assert verifier.classify({"retain"}, point)["certified"]
    assert not verifier.classify({"preserve"}, point)["certified"]
    assert verifier.classify({"intact"}, point)["flag"]  # flags are counted, never hard-coded


def test_disallowed_axiom_even_in_clean_exit():
    checker = native_checker()
    half = json.loads((HERE/"results/controls.json").read_text())["point"]
    assert checker.audited(half)
    half["replay"]["log"] += "\n'w24extra' depends on axioms: [Bad.assumption]"
    with pytest.raises(AssertionError):
        checker.audited(half)


def test_endpoint_intervals():
    interval = native_checker().interval
    assert interval(0, 50) == pytest.approx([0, 1-.025**(1/50)])
    assert interval(50, 50) == pytest.approx([.025**(1/50), 1])
