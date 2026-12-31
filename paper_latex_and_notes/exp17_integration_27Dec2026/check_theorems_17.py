"""Verify all 16 Lean 4.36.0 modules through SublinearOversight root and write receipt."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEAN = ROOT / "lean"
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def generate_module_receipt(rel_path: str, ns: str, out_name: str) -> Path:
    src = LEAN / rel_path
    kinds = "theorem|def" if src.stem == "MixedReview" else "theorem"
    names = re.findall(rf"^(?:{kinds}) (\w+)", src.read_text(), re.M)
    full_names = [f"{ns}.{n}" for n in names]
    mod_import = rel_path.replace("/", ".").removesuffix(".lean")
    query = [f"import {mod_import}"]
    query.extend(f"#print axioms {n}" for n in full_names)
    run = subprocess.run(
        ["lake", "env", "lean", "--stdin"], cwd=LEAN,
        input="\n".join(query) + "\n", text=True, stdout=subprocess.PIPE, check=True,
    )
    axioms_map = {n: [] for n in re.findall(r"'([^']+)' does not depend on any axioms", run.stdout)}
    for name, ax in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", run.stdout):
        axioms_map[name] = sorted(a.strip() for a in ax.split(",") if a.strip())
    problems = []
    for n in full_names:
        if n not in axioms_map:
            problems.append(f"missing axioms for {n}")
        elif not set(axioms_map[n]) <= ALLOWED:
            problems.append(f"disallowed axioms for {n}: {axioms_map[n]}")
    receipt = {
        "file": rel_path,
        "toolchain": (LEAN / "lean-toolchain").read_text().strip(),
        "outcome": "passed" if not problems else "failed",
        "problems": problems,
        "declarations": full_names,
        "axioms": axioms_map,
    }
    out = LEAN / "receipts" / out_name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, indent=2) + "\n")
    return out


def main() -> None:
    info_receipt = generate_module_receipt(
        "SublinearOversight/InformationLowerBound.lean",
        "SublinearOversight.InformationLowerBound",
        "information_lower_bound_lean_check.json",
    )
    ville_receipt = generate_module_receipt(
        "SublinearOversight/VilleAndAdaptive.lean",
        "SublinearOversight.VilleAndAdaptive",
        "ville_and_adaptive_lean_check.json",
    )
    id_receipt = generate_module_receipt(
        "SublinearOversight/IdentityAwareLimits.lean",
        "SublinearOversight.IdentityAwareLimits",
        "identity_aware_limits_lean_check.json",
    )
    tol_receipt = generate_module_receipt(
        "SublinearOversight/TolerantAudit.lean",
        "SublinearOversight.TolerantAudit",
        "tolerant_audit_lean_check.json",
    )
    review_receipt = generate_module_receipt(
        "SublinearOversight/UnsupportedReview.lean",
        "SublinearOversight.UnsupportedReview",
        "unsupported_review_lean_check.json",
    )
    receipts = sorted(ROOT.glob("experiments/[01][0-9]_*/results/lean*.json"))
    receipts.append(LEAN / "receipts/chernoff_and_witness_lean_check.json")
    receipts.append(info_receipt)
    receipts.append(ville_receipt)
    receipts.append(id_receipt)
    receipts.append(tol_receipt)
    receipts.append(review_receipt)
    receipts.append(generate_module_receipt(
        "SublinearOversight/MixedReview.lean",
        "SublinearOversight.MixedReview",
        "mixed_review_lean_check.json",
    ))
    modules, expected = {}, {}
    for path in receipts:
        record = json.loads(path.read_text())
        if record["outcome"] != "passed" or record["problems"]:
            raise ValueError(f"Failed receipt: {path}")
        source = LEAN / record["file"]
        kinds = "theorem|def" if source.stem in ("RealDefectAudit", "JudgeAwareAudit", "MixedReview") else "theorem"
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

    if len(modules) != 16:
        raise ValueError(f"Expected 16 modules, got {len(modules)}")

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
