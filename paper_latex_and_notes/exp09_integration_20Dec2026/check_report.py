"""Verify the nine-study edition offline from the repository root."""
import csv
import hashlib
import json
import math
import re
import subprocess
import importlib.util
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo

audit = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "prior_report", audit.parent / "completion_pass_20Dec2026/check_report.py")
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)

snapshot = "a6226a547f747ec91238b8416f2b7a191eb95417"
report = prior.report
study = next(Path("experiments").glob("09_*"))
tex = (report / "results/09_real_defects.tex").read_text()


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def sources():
    # Compare all local files to the committed snapshot as well as the manifest.
    rows = (report / "source_sha256.txt").read_text().splitlines()
    blobs = {s.split("\t")[1]: s.split()[2] for s in git("ls-tree", "-r", snapshot).splitlines()}
    paths = []
    for row in rows:
        digest, path = row.split("  ")
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest, path
        paths.append(path)
    hashes = git("hash-object", "--", *paths).splitlines()
    assert len(paths) == len(set(paths)) and hashes == [blobs[p] for p in paths]
    assert snapshot in (report / "mega_preamble.tex").read_text()
    assert git("log", "-1", "--format=%h", snapshot, "--", str(study / "results.md")) == "da71a09"
    stamp = datetime.fromisoformat(git("show", "-s", "--format=%cI", "da71a09"))
    pacific = stamp.astimezone(ZoneInfo("America/Los_Angeles"))
    assert pacific.strftime("%%%% result-date: %m-%d-%Y") in tex
    assert pacific.strftime("%%%% result-time: %H:%M") in tex
    assert f"%% experiment: {study.name}" in tex and r"\sourcecommit{da71a09}" in tex
    meta = (report / "mega_results.tex").read_text()
    assert meta.count(r"\ResultMeta") == 9 and r"\input{results/09_real_defects}" in meta
    assert len(list((report / "charts").glob("*.pdf"))) == 4
    print(len(paths), "distinct file hashes match both the manifest and", snapshot)


def read(name):
    return json.loads((study / "results" / (name + ".json")).read_text())


def judges():
    controls = read("controls")["train_only"]
    scores = read("judges")
    passes, retuned = [], []
    for judge, label in [("argon", "Gemini 4 Argon"), ("opus", "Claude Opus 5.5"), ("astra", "GPT-6 Astra")]:
        replay = scores[judge]["transfer"]
        assert replay["status"] == "NOT_SUPPORTED" and len(replay["cells"]) == 5
        count = 0
        for i, r in enumerate(replay["cells"]):
            assert r["fold"] == i
            a = Fraction(r["train_flags"][0], r["train_n"] - r["train_low"])
            s = Fraction(r["train_flags"][1], r["train_low"])
            k = int(36 * (a + Fraction(3, 20) * (s-a))) + 1
            assert r["min_flags"] == k
            clean = r["flags"][0] / (r["n"] - r["d"])
            low = r["flags"][1] / r["d"]
            for field, p in (("detect_30", .3*low + .7*clean), ("alarm", clean)):
                tail = sum(math.comb(36, j) * p**j * (1-p)**(36-j) for j in range(k, 37))
                assert math.isclose(tail, r[field]), (judge, i, field)
            assert (r["status"] == "SUPPORTED") == (r["detect_30"] >= .95 and r["alarm"] <= .05)
            count += r["status"] == "SUPPORTED"
        passes.append(count)
        retuned.append(sum(c["status"] == "SUPPORTED" for c in controls[judge]))
        assert controls[judge][1]["status"] == "NOT_SUPPORTED"
        reversal = replay["cells"][1]
        assert reversal["flags"] == [3 if judge == "astra" else 1, 0]
        assert reversal["detect_30"] < reversal["alarm"]
        diag = scores[judge]["diagnostic"]
        tp, fn, fp, tn = diag["tp_fn_fp_tn"]
        cells = [label]
        for key, num, den in (("sensitivity", tp, tp+fn), ("fpr", fp, fp+tn)):
            assert diag[key]["valid"] == 2000
            lo, hi = diag[key]["ci"]
            cells.append(f"{num}/{den} [{100*lo:.1f}, {100*hi:.1f}]")
        assert " & ".join(cells + [f"{count}/5"]) in tex
    assert passes == [3, 2, 1] and retuned == [3, 3, 1]
    for i in range(5):
        rows = [scores[j]["transfer"]["cells"][i] for j in ("argon", "opus", "astra")]
        r = rows[0]
        assert all((v["n"], v["d"], v["tasks"]) == (r["n"], r["d"], r["tasks"]) for v in rows)
        cells = [str(i), str(r["tasks"]), f"{r['d']}/{r['n']}"]
        cells += [f"{100*v['detect_30']:.2f} / {100*v['alarm']:.2f}" for v in rows]
        assert " & ".join(cells) in tex, cells
    pooled = scores["argon"]["descriptive"]["q36"]
    assert pooled["min_flags"] == 4 and pooled["status"] == "SUPPORTED"
    assert f"{pooled['detect_30']:.2%}".replace("%", r"\%") in tex
    assert f"{pooled['alarm']:.3%}".replace("%", r"\%") in tex
    print("09 pooled Argon, judge intervals, 30 binomial tails, fold passes", passes, "and control", retuned)


def costs():
    curves, controls = read("scaling"), read("controls")
    inputs, density = read("inputs"), read("density")
    assert inputs["seed"] == 20261220 and inputs["intersecting_panel_ids"] == density["participants"]["n"] == 75
    assert density["ttj"]["families"] == {"old": [38, 15, 22], "new": [3, 81, 16]}
    assert density["ttj"]["n"] == 175 and curves["ttj"]["tasks"] == 46
    for key, hits, expected in [("ttj", 55, .4834858754457849), ("participants", 23, 23/29)]:
        base = curves[key]
        n, d = base["n"], base["d"]
        assert math.isclose(base["one_start"]["four"], hits/n)
        assert math.isclose(base["one_start"]["four_shuffled"], 1 - math.comb(n-d, 4)/math.comb(n, 4))
        assert math.isclose(controls["stratified"][key]["expected_window"], expected)
        graph = curves[key+"_graph"]
        row = [str(graph["tasks"]), f"{graph['d']}/{graph['n']}"]
        row.append(" / ".join(f"{graph['rules'][k]['reads'][0]:,.2f}" for k in ("single", "fan")))
        row.append(str(controls["full_pass"][key]["reads"]))
        assert " & ".join(row) in tex
    ttj = curves["ttj"]["rules"]
    assert ttj["dense"]["q"] == [9]*6 and ttj["single"]["q"][::5] == [409, 13132]
    names = curves["names"]
    with (study / "results/name_counts.csv").open() as handle:
        counts = list(csv.DictReader(handle))
    assert len(counts) == inputs["pairing"]["paired"] == 356 and inputs["pairing"]["candidates"] == 368
    assert all(r["gold"] == r["gaps"] for r in counts)
    assert sum(int(r["gaps"]) for r in counts) == names["n"] == 2582 and names["tasks"] == 119
    assert (names["groups"], names["max_group"], names["group_cost_sum"]) == (617, 76, 9912)
    direct = controls["full_pass"]["names"]["reads"]
    assert direct == 17821
    for key, units, width, cost in [("single", 2582, 1, direct), ("single4", 2582, 4, direct),
                                    ("group", 617, 1, names["group_cost_sum"])]:
        r = names["rules"][key]
        fit = r["reads_fit"]
        assert fit["valid"] == 2000 and fit["linear"] == "SUPPORTED" and fit["sublinear"] == "NOT_SUPPORTED"
        lo, hi = fit["ci"]
        assert f"{r['q'][0]:,} & {r['reads'][0]:,.0f} & {fit['point']:.5f} [{lo:.5f}, {hi:.5f}]" in tex
        for i, m in enumerate((1, 2, 4, 8, 16, 32)):
            assert names["sizes"][i] == 2582*m
            q = math.ceil(math.log(.05)/math.log1p(-width/(units*m)))
            assert q == r["q"][i] and math.isclose(q*width*cost/units, r["reads"][i])
    print("09 panel overlap, order controls, graph and pointer tables, Figure 4 series and full passes checked")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    sources()
    prior.tables()
    prior.figures()
    receipt = prior.data(4, "exp04_spec_witness_results.json")["prototype_a"]
    lengths = [int(r["K"]) for r in prior.data(7, "real_sizes.csv") if r["file"] != "all_gold"]
    assert (len(lengths), min(lengths), max(lengths)) == (50, 6, 89)
    assert [receipt["theorems_per_file_" + k] for k in ("min", "max")] == [6, 89]
    print("Studies 01–08 only:", end=" ")
    prior.proofs()
    module = json.loads((study / "results/lean_check.json").read_text())
    refs = set(re.findall(r"\\thm\{(\w+)\}", tex))
    assert refs == {"scan_iff", "index_cost", "index_budget"}
    assert all("SublinearOversight.RealDefectAudit." + name in module["declarations"] for name in refs)
    print("Study 09 adds 3 citations, 17 total. Run check_theorems.py for live Lean checks.")
    judges()
    costs()
    prior.audit = audit
    prior.links()
