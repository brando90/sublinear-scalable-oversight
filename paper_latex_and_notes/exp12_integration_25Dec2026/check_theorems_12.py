"""Verify all 10 Lean 4.36.0 modules (89 declarations) through SublinearOversight root."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEAN = ROOT / "lean"
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def main() -> None:
    receipts = sorted(ROOT.glob("experiments/[01][0-9]_*/results/lean*.json"))
    receipts.append(LEAN / "receipts/chernoff_and_witness_lean_check.json")
    modules, expected = {}, {}
    for path in receipts:
        record = json.loads(path.read_text())
        if record["outcome"] != "passed" or record["problems"]:
            raise ValueError(f"Failed receipt: {path}")
        source = LEAN / record["file"]
        kinds = "theorem|def" if source.stem in ("RealDefectAudit", "JudgeAwareAudit") else "theorem"
        names = re.findall(rf"^(?:{kinds}) (\w+)", source.read_text(), re.M)
        mapping = {n.split(".")[-1]: n for n in record["declarations"]}
        if sorted(names) != sorted(mapping) or source.stem in modules:
            raise ValueError(f"Inventory mismatch or duplicate module: {source} ({sorted(names)} vs {sorted(mapping)})")
        modules[source.stem] = mapping
        print(f"{source.name}: {len(mapping)} declarations")
        for name in mapping.values():
            axioms = set(record["axioms"][name])
            if name in expected or not axioms <= ALLOWED:
                raise ValueError(f"Duplicate name or unapproved axioms: {name} {axioms}")
            expected[name] = axioms

    if len(modules) != 10 or len(expected) != 89:
        raise ValueError(f"Expected 10 modules and 89 declarations, got {len(modules)} and {len(expected)}")

    query = ["import SublinearOversight"]
    query.extend(f"#print axioms {name}" for name in sorted(expected))
    run = subprocess.run(
        ["lake", "env", "lean", "--stdin"], cwd=LEAN,
        input="\n".join(query) + "\n", text=True, stdout=subprocess.PIPE, check=True,
    )
    found = {n: set() for n in re.findall(r"'([^']+)' does not depend on any axioms", run.stdout)}
    for name, axioms in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", run.stdout):
        found[name] = {a.strip() for a in axioms.split(",")}
    if found != expected:
        wrong = [n for n in found.keys() | expected.keys() if found.get(n) != expected.get(n)]
        raise ValueError(f"Axiom mismatch: {sorted(wrong)}")
    print(f"PASS: All {len(found)} declarations across {len(modules)} modules resolve through SublinearOversight with approved axioms only.")


if __name__ == "__main__":
    main()
