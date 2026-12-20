"""Offline checks for the 12-20-2026 report, run from the repository root."""
import csv
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

paper = Path("paper_latex_and_notes")
report = paper / "mega_tech_report"
audit = paper / "completion_pass_20Dec2026"
studies = {i: next(Path("experiments").glob(f"0{i}_*")) for i in range(1, 9)}


def data(i, name):
    p = studies[i] / "results" / name
    if p.suffix == ".json":
        return json.loads(p.read_text())
    with p.open() as f:
        return list(csv.DictReader(f))


def git_object(ref):
    subprocess.run(["git", "cat-file", "-e", ref], check=True)


def links():
    count = 0
    for path in [Path("README.md"), paper / "README.md", paper / "sublinear_spec_oversight_report.md", audit / "number_audit.md", audit / "STATUS.md"]:
        for label in re.findall(r'\]\(([^)]+)\)', path.read_text()):
            url = urlsplit(label)
            if url.scheme:
                continue
            dest = path.parent / unquote(url.path) if url.path else path
            assert dest.exists(), (path, label)
            if url.fragment:
                headings = re.findall(r"^#+ (.+)", dest.read_text(), re.M)
                assert url.fragment in [h.lower().replace(" ", "-") for h in headings], label
            count += 1
    print(count, "local Markdown links resolved")
    output = subprocess.check_output(["pdfinfo", "-url", report / "mega_tech_report.pdf"], text=True)
    urls = {row.split()[-1] for row in output.splitlines()[1:]}
    prefix = "https://github.com/brando90/sublinear-scalable-oversight/"
    manifest = json.loads((studies[1] / "sources/course_manifest.json").read_text())
    course = [f for row in manifest["lectures"] for f in row["files"]]
    assert len(course) == 42 and all(f["http_status"] == 200 and f["text_extracted"] for f in course)
    external = {f["url"] for f in course}
    for i in (6, 7, 8):
        external.update(re.findall(r'https://[^\s)]+', (studies[i] / "results.md").read_text()))
    for url in sorted(urls):
        if not url.startswith(prefix):
            assert url in external, url
            continue
        parts = url[len(prefix):].split("/", 2)
        if parts[0] == "commit":
            git_object(parts[1])
        elif parts[1] == "main":
            assert Path(parts[2]).exists()
        else:
            git_object(parts[1] + ":" + parts[2])
    print(len(urls), "unique PDF URLs matched repository objects, local targets or archived citations")


def proofs():
    declarations = {}
    for i, study in studies.items():
        for p in (study / "results").glob("lean*.json"):
            record = json.loads(p.read_text())
            for name in record["declarations"]:
                declarations[name.split(".")[-1]] = Path(record["file"]).stem
    names = set()
    fragments = sorted((report / "results").glob("0[1-8]_*.tex"))
    assert len(fragments) == 8
    for i, fragment in enumerate(fragments, start=1):
        text = fragment.read_text()
        assert f"%% experiment: {studies[i].name}" in text
        sha = re.search(r"\\sourcecommit\{(\w+)\}", text)[1]
        stamp = subprocess.check_output(["git", "show", "-s", "--format=%ci", sha], text=True)
        assert stamp.startswith("2026-12-14 " + re.search(r"%% result-time: (\d+:\d+)", text)[1])
        git_object(f"{sha}:{studies[i]}/results.md")
        module = re.search(r"\\formal\{(\w+)\}", text)[1]
        for name in re.findall(r"\\thm\{(\w+)\}", text):
            assert declarations[name] == module, name
            names.add(name)
    print("Verified study headers, module attribution and", len(names), "named Lean citations")


def tables():
    """Cross-check table cells against their underlying counts, including early rounding errors."""
    def tex(i):
        return next((report / "results").glob(f"0{i}_*.tex")).read_text()

    def fraction(r):
        return f"{r['k']:,}/{r['n']:,}"

    sim = data(1, "simulation_summary.json")
    cases = {r["regime"]: r for r in sim["records"] if r["N"] == 10000 and r["q"] == 91}
    for key in ("a_ideal", "a_noisy_80", "a_blindspot_50", "a_clustered_contiguous", "b_single_bug"):
        r = cases["regime_" + key]
        lo, hi = r["wilson_95_ci"]
        lower = f"{lo:.4f}" if lo else "0"
        assert f"& {r['misses']:,} & $[{lower},{hi:.4f}]$" in tex(1)

    dt = data(2, "empirical_dt_results.json")
    for judge in ("gpt-6-astra", "claude-opus-5-5"):
        d = dt["d1_cint10"]["cutoffs"]["flag_le_3"][judge]
        cats = d["defect_categories"]
        assert " & ".join(map(fraction, (cats["BUG"], cats["VAC"], d["valid_pooled_fpr_alpha"]))) in tex(2)
    majority = dt["d2_ttj28"]["live_sublinear_backtest"]["judges"]["majority_2of3"]
    point = next(r for r in majority["by_q"] if r["q"] == 91)
    for rule in ("one_strike", "two_sided"):
        for error in ("false_reject_valid", "false_accept_defective"):
            assert f"& {point[rule+'_'+error]['k']:,} " in tex(2)

    for c in data(3, "exp03_spec_dependency_results.json").values():
        if not isinstance(c, dict):
            continue
        cells = [f"{c[k]:,}" for k in ("n_files", "total_defs", "total_theorems")]
        cells += [str(c["read_cone_size"]["mean"]), fraction(c["within_file_cone_fraction"]["frac_gt_10pct"])]
        assert " & ".join(cells) in tex(3)

    witness = data(4, "exp04_spec_witness_results.json")
    q10 = next(r for r in witness["prototype_a"]["by_q"] if r["q"] == 10)
    for field in ("raw_sampling_dropped_spec", "tau_bidirectional_pointer_audit", "tau_amplified_k4_crosscheck"):
        assert f"& {q10[field]['k']:,} &" in tex(4)
    tasks = witness["prototype_b"]["tasks"]
    assert len(tasks) == 16 and sum(r["killed_by_full_spec"] for r in tasks) == 160
    assert sum(r["survived_weak_spec_but_buggy"] for r in tasks) == 100

    panel = data(5, "exp05_correlated_and_dist_results.json")["part_a_correlated_budget"]
    for strategy in panel["strategies"].values():
        r = next(v for v in strategy if v["call_budget"] == 90)
        fr, fa = r["false_reject"]["k"], r["false_accept"]["k"]
        assert f"& {r['specs_audited_q']} & {fr:,} & {fa:,} & {(fr+fa)/(2*r['n_trials']):.4f}" in tex(5)

    for r in data(6, "curves.csv"):
        if r["split"] == "test" and int(r["q"]) in (16, 32, 48, 64, 254):
            lo, hi = json.loads(r["ci95"])
            interval = f"{100*lo:.2f}--{100*hi:.2f}".replace("100.00", "100")
            sd = float(r["sd_panel_mean_pp"])
            spread = f"{sd:.3f}" if sd else "0"
            cells = [r["q"], f"{int(r['successes']):,}", interval+r"\%",
                     f"${float(r['mean_pp']):.3f}"+r"\pm"+spread+"$", f"{int(r['certified']):,}"]
            assert " & ".join(cells) in tex(6)
    decisions = data(6, "audit.json")["release"]["budget_decisions"]
    assert [d["observed_best"] for d in decisions] == ["HL", "LL", "HL"]
    assert all(d["predicted"] == "HL" and len(set(d["seed_winners"])) == 2 for d in decisions)
    print("Studies 01–06 display counts, costs, intervals and decision checks passed")


def figures():
    sizes = data(7, "real_sizes.csv")
    for r in sizes:
        assert math.isclose(float(r["model_q10"]), 1 - (1 - 4 / int(r["K"]))**10)
    assert sum(int(r["hits_q10"]) for r in sizes[:-1]) == 455736
    assert int(sizes[-1]["hits_q10"]) == 89
    fits = data(7, "fits.json")
    for i, fleet in enumerate(data(7, "fleets.json")):
        q = fits["A"]["values"][i]
        h = fleet["N"] // 4532
        local = q * (1 + fleet["mean_cone"])
        for name, value in (("local", local), ("cached", local+h), ("uncached", local+q*h)):
            assert math.isclose(fits[name+"_reads"]["values"][i], value)
    choices = data(7, "budgets.csv")
    primary = [r for r in choices if r["target"] == "9500"]
    assert len(primary) == 25 and sum(r["passes"] == "True" for r in primary) == 19
    assert sum(float(r["model_detection"]) >= .95 and float(r["model_alarm"]) <= .05 for r in primary) == 18
    assert sum(r["passes"] == "True" for r in choices if r["target"] == "9600") == 25
    models = data(8, "summary.csv")
    assert len(models) == 30 and all(float(r["hit_14b"]) == 0 and abs(float(r["error_pp"])) > 1 for r in models)
    endpoint = [r for r in models if r["budget"] == "24000000"]
    assert len(endpoint) == 10 and all(float(r["uniform_pp"]) < 0 for r in endpoint)
    for r in data(8, "diagnosis.csv"):
        miss = float(r["observed_pp"]) - float(r["original_pp"])
        assert math.isclose(miss, sum(float(r[k+"_pp"]) for k in ("pooling", "pure_residual", "nonadditivity")))
    for r in data(8, "stopping.csv"):
        assert r["correct_half"] == r["wrong_half"] == "0"
        thresholds = {"coupled": "244", "sequence": "240", "rectangle": "256" if r["design"] == "quartiles" else "254"}
        assert r["first_passing_q"] == thresholds[r["rule"]]
    print("Figure inputs, primary/margin counts, held-out predictions, decomposition and stopping thresholds checked")


if __name__ == "__main__":
    lines = (report / "source_sha256.txt").read_text().splitlines()
    for line in lines:
        digest, path = line.split("  ")
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest, path
    print(len(lines), "source hashes match")
    tables()
    figures()
    proofs()
    links()
