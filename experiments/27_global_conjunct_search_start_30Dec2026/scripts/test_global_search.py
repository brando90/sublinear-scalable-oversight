import importlib.util
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def test_unlabeled_inputs():
    spec = importlib.util.spec_from_file_location("search27", SCRIPTS/"search.py")
    module = importlib.util.module_from_spec(spec)
    prior = sys.path.copy()
    try:
        sys.path.insert(0, str(SCRIPTS))
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = prior
    records = [{"input": {"x": i}, "expected": -5, "unexpected": [901]} for i in range(4)]
    sig = {"return_type": "Bool"}
    original = module.proposals(sig, module.strip_labels(records))
    assert len(original) == 6 and all(alt in [False, True] for _, _, _, alt in original)
    for r in records:
        del r["expected"], r["unexpected"]
    assert original == module.proposals(sig, module.strip_labels(records))


def test_search_recount():
    subprocess.run([sys.executable, str(SCRIPTS/"verify_search.py")], check=True)
