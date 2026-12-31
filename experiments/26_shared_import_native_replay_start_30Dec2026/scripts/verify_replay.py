"""Rebuild the paired table from clean per-file receipts for both configurations."""
import argparse
import csv
import io
import json
from pathlib import Path
from collections import Counter, defaultdict

from replay import DRIVER, HERE, ORIGINAL, header, sources
from inventory import digest, freeze
from verify_numbers import audited, classify, count, interval, read


def timed_out(record):
    return any((record.get(side, {}).get(phase) or {}).get("code") == 124
               for side in ("point", "universal") for phase in ("probe", "replay"))


def check_controls(folder):
    cases = read(folder/"controls.json")
    expected = dict(universal={"preserve", "retain", "outer", "drop"},
                    point={"domain", "expected", "different", "violation", "reject"},
                    retained_error=set(), outside=set(), legal={"domain", "expected", "different"},
                    admitted=set(), first={"first"}, second=set())
    assert set(cases) == expected.keys()
    for name, goals in expected.items():
        assert audited(cases[name]) == goals
    assert "unknown identifier 'checkpoint26'" in cases["second"]["probe"]["log"]
    assert "sorryAx" in cases["admitted"]["probe"]["log"]
    assert "type mismatch" in cases["retained_error"]["probe"]["log"]
    assert "w24domain' depends on axioms:" in cases["outside"]["probe"]["log"]


def verify(folder, repo=None):
    original = ORIGINAL/"results"
    first, _ = count(original, repo)
    assert first == read(original/"summary.json")
    check_controls(folder)
    panel = read(ORIGINAL/"inventory.json")
    if repo:
        assert panel == freeze(repo)
    run = read(folder/"run.json")
    assert run["version"] == read(original/"run.json")["version"]
    assert run["manifest"] == read(original/"run.json")["manifest"]
    assert run["seconds"] <= 1200
    assert len(run["groups"]) == 8
    for group in run["groups"]:
        text = DRIVER.read_text().replace("import Lean\n", "import "+group["group"]+"\n", 1)
        assert digest(text.encode()) == group["driver"]
    assert {p.stem for p in folder.glob("verina*.json")} == {r["id"] for r in panel["tasks"]}
    totals, paired, reasons = Counter(), Counter(), defaultdict(list)
    table = []
    for task in panel["tasks"]:
        key = task["id"]
        a, b = (read(root/(key+".json")) for root in [original, folder])
        assert key == a["id"] == b["id"]
        u, p = set(), set()
        if "extraction" in b:
            totals["extraction"] += 1
        else:
            if repo:
                inputs, converted = sources(repo, task)
                assert b["converted"] == converted
                for side in inputs:
                    assert header(inputs[side][0]) in ("Lean", "Mathlib")
            else:
                inputs = {}
            totals["coerced_fields"] += len(b["converted"])
            if "extraction" not in a:
                assert not b["converted"]
                for side in ("point", "universal"):
                    assert a[side]["probe"]["sha256"] == b[side]["probe"]["sha256"]
                totals["matched_sources"] += 1
            u = audited(b["universal"], inputs.get("universal"))
            p = audited(b["point"], inputs.get("point"))
        assert not {"retain", "intact", "drop"}.intersection(u) or task["supplied"]
        d = classify(u, p)
        assert d == b["outcome"]
        assert not (d["flag"] and d["reject"])
        prev, now = a["outcome"]["certified"], d["certified"]
        reason = ("hit" if prev else "extraction" if "extraction" in a else
                  "timeout" if timed_out(a) else "other")
        tech = reason in ("extraction", "timeout")
        paired[f"{int(prev)}{int(now)}"] += 1
        reasons[reason + ("_pass" if now else "_miss")].append(key)
        entry = dict(id=key, first=reason, **d, retain="retain" in u,
                     outer="outer" in u, timeout=timed_out(b), technical=tech,
                     recovered=tech and now, abstain=not (d["flag"] or d["reject"]))
        totals.update({k: int(v) for k, v in entry.items() if type(v) is bool})
        table.append(entry)
    assert sum(paired.values()) == 50 and paired["10"]+paired["11"] == first["counts"]["certified"]
    assert totals["reject"]+totals["abstain"]+totals["flag"] == 50
    gate_a = totals["certified"] >= 40 and not totals["flag"]
    gate_b = 2*totals["recovered"] > totals["technical"] and not paired["10"]
    return dict(n=50, counts=dict(totals), pairs={k: paired[k] for k in ("00", "01", "10", "11")},
                reasons=dict(reasons), intervals={k: interval(totals[k], 50)
                for k in ("certified", "flag", "abstain")},
                H26a="SUPPORTED" if gate_a else "NOT_SUPPORTED",
                H26b="SUPPORTED" if gate_b else "NOT_SUPPORTED"), table


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE/"results")
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    report, rows = verify(args.out, args.repo)
    s = io.StringIO()
    writer = csv.DictWriter(s, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    for file, content in [("pairs.csv", s.getvalue()), ("summary.json", json.dumps(report, indent=2)+"\n")]:
        if args.write:
            (args.out/file).write_text(content)
        else:
            assert (args.out/file).read_text() == content
    print(json.dumps(report, indent=2))
