"""After (cd lean && lake build), check the 01–09 report against Lean and its receipts."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEAN = ROOT / "lean"
REPORT = ROOT / "paper_latex_and_notes/mega_tech_report"
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def inventory():
    """Receipts cover public theorems and, in RealDefectAudit, two definitions."""
    modules, expected = {}, {}
    for path in sorted(ROOT.glob("experiments/0[1-9]_*/results/lean*.json")):
        record = json.loads(path.read_text())
        if record["outcome"] != "passed" or record["problems"]:
            raise ValueError(f"Failed receipt: {path}")
        source = LEAN / record["file"]
        kinds = "theorem|def" if source.stem == "RealDefectAudit" else "theorem"
        names = re.findall(rf"^(?:{kinds}) (\w+)", source.read_text(), re.M)
        mapping = {n.split(".")[-1]: n for n in record["declarations"]}
        if sorted(names) != sorted(mapping) or source.stem in modules:
            raise ValueError(f"Inventory mismatch or duplicate module: {source}")
        modules[source.stem] = mapping
        print(source.name, len(mapping), "declarations")
        for name in mapping.values():
            axioms = set(record["axioms"][name])
            if name in expected or not axioms <= ALLOWED:
                raise ValueError(f"Duplicate name or unapproved axioms: {name} {axioms}")
            expected[name] = axioms
    if len(modules) != 8 or len(expected) != 64:
        raise ValueError("Expected eight modules and 64 declarations for experiments 01–09")
    return modules, expected


def citations(modules):
    r"""Resolve each report \formal{module} and \thm{name} pair, following TeX inputs."""
    cited = set()
    studies = set()

    def visit(path):
        text = re.sub(r"(?<!\\)%.*", "", path.read_text())
        module = None
        for kind, value in re.findall(r"\\(input|formal|thm)\s*\{([^{}]*)\}", text):
            value = value.strip()
            if kind == "input":
                visit((REPORT / value).with_suffix(".tex"))
            elif kind == "formal":
                if value not in modules:
                    raise ValueError(f"{path.name}: unknown module {value}")
                module = value
            else:
                # The synthesis can cite a theorem without its own module heading.
                owners = [m for m, names in modules.items() if value in names]
                owner = module or (owners[0] if len(owners) == 1 else None)
                if owner not in owners:
                    raise ValueError(f"{path.name}: cannot resolve {value} in {module}")
                name = modules[owner][value]
                print(f"{path.name} ({owner}): {name}")
                cited.add(name)
                if path.parent == REPORT / "results":
                    studies.add(path.name[:2])

    visit(REPORT / "mega_tech_report.tex")
    if studies != {f"{i:02d}" for i in range(1, 10)}:
        raise ValueError(f"Expected named Lean citations in all nine studies, got {sorted(studies)}")
    return cited


def main():
    modules, expected = inventory()
    cited = citations(modules)
    query = ["import SublinearOversight"]
    query.extend(f"#check {name}" for name in sorted(cited))
    query.extend(f"#print axioms {name}" for name in expected)
    run = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=LEAN,
                         input="\n".join(query) + "\n", text=True, stdout=subprocess.PIPE)
    print(run.stdout, end="")
    run.check_returncode()
    found = {n: set() for n in re.findall(r"'([^']+)' does not depend on any axioms", run.stdout)}
    for name, axioms in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", run.stdout):
        found[name] = {a.strip() for a in axioms.split(",")}
    if found != expected:
        wrong = [n for n in found.keys() | expected.keys() if found.get(n) != expected.get(n)]
        raise ValueError(f"Missing or changed axiom reports: {sorted(wrong)}")
    print(f"Checked {len(cited)} distinct named citations across nine studies.")
    print(f"All {len(found)} declarations resolve through the root and match approved axiom sets.")


if __name__ == "__main__":
    main()
