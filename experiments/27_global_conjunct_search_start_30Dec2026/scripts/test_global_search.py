"""Run checkers as scripts, isolated from other experiments' modules named run."""
from pathlib import Path
import subprocess
import sys

SCRIPTS = Path(__file__).resolve().parent


def test_unlabeled_inputs():
    program = """
from search import proposals, strip_labels

records = [{"input": {"x": i}, "expected": -5, "unexpected": [901]} for i in range(4)]
sig = {"return_type": "Bool"}
original = proposals(sig, strip_labels(records))
assert len(original) == 6 and all(type(alt) is bool for _, _, _, alt in original)
for r in records:
    del r["expected"], r["unexpected"]
assert original == proposals(sig, strip_labels(records))
"""
    subprocess.run([sys.executable, "-c", program], cwd=SCRIPTS, check=True)


def test_search_recount():
    subprocess.run([sys.executable, str(SCRIPTS/"verify_search.py")], check=True)
