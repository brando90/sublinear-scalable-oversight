"""Reconstruct Experiment 24 from per-task compiler logs, optionally checking source."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re
from scipy.stats import beta

from certificates import generate, load_task, render
from inventory import HERE, digest, freeze


def read(path):
    return json.loads(path.read_text())


def audited(half, pair=None):
    """Independently parse named axiom reports from the clean replays only."""
    if pair:
        prefix, goals = pair
        assert half["attempted"] == list(goals)
        for kind, names in [("probe", list(goals)), ("replay", half["selected"])]:
            if half[kind] is not None:
                src = render(prefix, goals, names)
                assert digest(src.encode()) == half[kind]["sha256"]
    proof = half["replay"]
    if not proof or proof["code"] != 0:
        assert not half["proved"]
        return set()
    assert not re.search(r"error:|sorry|ofReduceBool|admit", proof["log"])
    claims = {}
    for line in proof["log"].splitlines():
        if not line.startswith("'w24"):
            continue
        name, _, msg = line[4:].partition("' ")
        assert name not in claims
        if msg == "does not depend on any axioms":
            names = []
        else:
            assert msg.startswith("depends on axioms: [") and msg.endswith("]")
            names = msg.split("[")[1][:-1].split(", ")
            assert set(names) <= {"propext", "Quot.sound", "Classical.choice"}
        claims[name] = names
    assert list(claims) == half["selected"] and claims == half["proved"]
    return set(claims)


def controls(path):
    cases = read(path)
    expected = {"universal": {"preserve", "retain", "outer", "drop"},
                "point": {"domain", "expected", "different", "violation", "reject"},
                "legal": {"domain", "expected", "different"},
                "retained_error": set(), "outside": set(), "admitted": set()}
    assert set(cases) == set(expected)
    for name, part in cases.items():
        assert audited(part) == expected[name]
        assert part["probe"]["code"] in (0, 1)
    assert "sorryAx" in cases["admitted"]["probe"]["log"]
    assert "type mismatch" in cases["retained_error"]["probe"]["log"]
    assert "w24domain' depends on axioms:" in cases["outside"]["probe"]["log"]


def classify(u, p):
    point = {"domain", "expected", "different", "violation"}.issubset(p)
    return {"independent": point, "certified": point and "retain" in u,
            "flag": point and "intact" in u, "reject": "reject" in p,
            "conditional": point and "preserve" in u,
            "conjunct": point and {"outer", "drop"}.issubset(u)}


def interval(numerator, n):
    x = numerator
    low = beta.ppf(.025, x, n-x+1) if x else 0.0
    high = beta.ppf(.975, x+1, n-x) if x < n else 1.0
    return [round(float(low), 8), round(float(high), 8)]


def count(out, repo=None):
    panel = read(HERE/"inventory.json")
    assert digest((HERE/"inventory.json").read_bytes()) == (
        "3cf7d43c237d850aa4834d678d597e7d6cd02fe3008f14e7d2499f3212cf3ac5")
    tasks = panel["tasks"]
    ids = {r["id"] for r in tasks}
    assert len(ids) == len(tasks) == len({r["signature"]["name"] for r in tasks}) == 50
    assert ids == {f.stem for f in out.glob("verina_*.json")}
    if repo:
        assert panel == freeze(repo)
        assert read(out/"run.json")["manifest"] == digest((repo/"lake-manifest.json").read_bytes())
    controls(out/"controls.json")
    run = read(out/"run.json")
    assert "4.18.0" in run["version"] and run["seconds"] <= 1800
    stats, failures, table, runs = Counter(), {}, [], Counter()
    for rec in tasks:
        task = rec["id"]
        data = read(out/(task+".json"))
        assert data["id"] == task
        u, p = set(), set()
        unknown = False
        if "extraction" in data:
            stats["extraction_failure"] += 1
            unknown = True
        else:
            src = generate(*load_task(repo, rec)) if repo else {}
            if repo:
                prefixes = [s[0] for s in src.values()]
                assert "_spec_satisfied" not in prefixes[1]
                assert re.findall("^def w24mut .*", prefixes[0], re.M) == re.findall(
                    "^def w24mut .*", prefixes[1], re.M) != []
            u = audited(data["universal"], src.get("universal"))
            p = audited(data["point"], src.get("point"))
            for part in ("universal", "point"):
                for kind in ("probe", "replay"):
                    check = data[part][kind]
                    if check:
                        runs["invocations"] += 1
                        runs["timeout"] += int(check["code"] == 124)
                        if kind == "replay" and check["code"] == 0:
                            runs["clean_replay"] += 1
            unknown = "outer" not in u and "W24_NO_OUTER_AND" not in data["universal"]["probe"]["log"]
        assert rec["supplied"] or not u.intersection({"intact", "retain", "drop"})
        assert "drop" not in u or {"retain", "outer"} <= u
        derived = classify(u, p)
        assert derived == data["outcome"]
        assert not (derived["flag"] and derived["reject"])
        assert not derived["certified"] or derived["conditional"]
        row = {"id": task, "function": rec["signature"]["name"],
               "supplied": rec["supplied"], "outer_unknown": unknown,
               **{k: k in u | p for k in ("domain", "expected", "different", "violation",
                                          "preserve", "retain", "intact", "outer", "drop")},
               **derived, "abstain": not (derived["reject"] or derived["flag"])}
        stats.update({k: int(v) for k, v in row.items() if type(v) is bool})
        if not row["certified"]:
            failures[task] = [k for k in ("supplied", "retain", "domain", "expected",
                                          "different", "violation") if not row[k]]
        table.append(row)
    assert stats["reject"] + stats["flag"] + stats["abstain"] == len(tasks)
    ci = {k: interval(stats[k], len(tasks)) for k in ("certified", "flag", "abstain")}
    verdict = "SUPPORTED" if stats["certified"] >= 40 and stats["flag"] == 0 else "NOT_SUPPORTED"
    return dict(n=len(tasks), counts=dict(stats), intervals=ci, failures=failures,
                compiler=dict(runs), H24=verdict), table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE/"results")
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    summary, table = count(args.out, args.repo)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, list(table[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(table)
    for f, content in [("summary.json", json.dumps(summary, indent=2)+"\n"), ("pairs.csv", buf.getvalue())]:
        dest = args.out/f
        if args.write:
            dest.write_text(content)
        else:
            assert dest.read_text() == content, f
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
