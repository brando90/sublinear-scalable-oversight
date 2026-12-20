"""Check the archived declaration inventory through the default Lean import."""
from pathlib import Path
import json
import re
import subprocess

root = Path(__file__).resolve().parents[2]
checks = {}
modules = set()
for path in sorted(root.glob("experiments/0[1-8]_*/results/lean*.json")):
    record = json.loads(path.read_text())
    assert record["outcome"] == "passed" and not record["problems"]
    source = root / "lean" / record["file"]
    modules.add(source.stem)
    actual = set(re.findall(r"^theorem (\w+)", source.read_text(), flags=re.M))
    names = record["declarations"]
    assert actual == {name.split(".")[-1] for name in names}
    print(source.name, len(names))
    for name in names:
        assert name not in checks
        checks[name] = set(record["axioms"][name])

assert len(checks) == 53 and len(modules) == 7
query = "import SublinearOversight\n" + "".join(f"#print axioms {n}\n" for n in checks)
process = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=root / "lean",
                         text=True, input=query, stdout=subprocess.PIPE, check=True)
print(process.stdout, end="")
found = {n: set() for n in re.findall(r"'([^']+)' does not depend on any axioms", process.stdout)}
for name, axioms in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", process.stdout):
    found[name] = set(re.split(r",\s*", axioms))
assert found == checks and all(a <= {"propext", "Classical.choice", "Quot.sound"} for a in found.values())
print(f"{len(found)} declarations imported. All axiom sets match receipts and the allowed set.")
