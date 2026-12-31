"""Automated verifier for the 8-page ICML 2027 manuscript, anonymity, and receipt consistency."""
from __future__ import annotations

from collections import Counter
import csv
import gzip
import json
import os
import re
import subprocess
import shutil
import tempfile
from pathlib import Path

PAPER_DIR = Path(__file__).resolve().parent
ROOT = PAPER_DIR.parents[1]


def check_pdf_pages(pdf: Path, label: str) -> None:
    out = subprocess.check_output(["pdfinfo", str(pdf)], text=True)
    m = re.search(r"Pages:\s+(\d+)", out)
    assert m, f"Could not read page count for {pdf}"
    n_pages = int(m.group(1))
    print(f"{label}: {n_pages} total pages")
    p8 = subprocess.check_output(["pdftotext", "-f", "8", "-l", "8", str(pdf), "-"], text=True)
    p9 = subprocess.check_output(["pdftotext", "-f", "9", "-l", "9", str(pdf), "-"], text=True)
    assert "Impact Statement" in p8, f"{label}: Impact Statement not found on Page 8!"
    assert "AI Disclosure Statement" in p8, f"{label}: AI Disclosure Statement not found on Page 8!"
    assert "References" in p9, f"{label}: References not found on Page 9!"
    fonts = subprocess.check_output(["pdffonts", str(pdf)], text=True)
    assert "Type 3" not in fonts, f"{label}: Embedded Type 3 font detected!"
    print(f"{label}: PASS — Impact + AI Disclosure on Page 8, References on Page 9, 0 Type 3 fonts.")


def check_anonymity(pdf: Path) -> None:
    txt = subprocess.check_output(["pdftotext", str(pdf), "-"], text=True)
    txt += subprocess.check_output(["pdfinfo", str(pdf)], text=True)
    txt += subprocess.check_output(["pdfinfo", "-url", str(pdf)], text=True)
    pat = r"\b(Brando|Miranda|brando90|Stanford|skampere|TTJ\d*|Trustworthy Theorem|VeriBench|VB256|Anarres|native-heavy|check_theorems_12|check_theorems_15|check_theorems_16|check_theorems_17|verifier16|E09_MAIN)\b|PROTOCOL\.md"
    leaks = re.findall(pat, txt, flags=re.I)
    assert not leaks, f"{pdf.name}: double-blind anonymity leak(s): {sorted(set(leaks))}"
    print(f"{pdf.name}: PASS — 0 double-blind anonymity leaks (strict regex).")


def check_log_clean(log_path: Path, label: str) -> None:
    text = log_path.read_text(errors="replace")
    problems = [line for line in text.splitlines() if re.search(
        r"Overfull \\[hv]box|(?:citation|reference).*(?:undefined|multiply defined)|"
        r"undefined (?:references|citations)|Rerun to get|^! |Missing character:", line, re.I)]
    assert not problems, f"{label}: problems in final LaTeX pass: {problems}"
    print(f"{label}: 0 overfull boxes, undefined references or citations.")


def check_native_counts(body, app):
    """Check each new row as a unit, including the threshold and interval."""
    for exp in (21, 22):
        folder, = (ROOT / "experiments").glob(f"{exp}_*")
        gates = json.loads((folder / "results/census/summary.json").read_text())["gates"]
        for gate, g in gates.items():
            frac = f"{g['count']}/{g['n']}"
            lo, hi = g["ci95"]
            interval = f"{100*lo:.1f}--{100*hi:.1f}"
            decision = g["verdict"].replace("_", r"\_")
            tail = f"& {frac} & {g['tasks']} & {interval} & {g['minimum']} & " + decision
            rows = [line for line in app.splitlines() if line.startswith(gate + " & ")]
            assert len(rows) == 1 and tail in rows[0], (gate, tail, rows)
            if gate in ("H21a", "H21d", "H22b", "H22c"):
                assert frac in body, (gate, frac)
    first = next((ROOT / "experiments").glob("21_*/results/census"))
    second = next((ROOT / "experiments").glob("22_*/results/census"))

    def ledger(path):
        return [json.loads(line) for line in path.read_text().splitlines()]

    orig = [r for r in ledger(first / "extraction.jsonl") if r["panel"] == "original"]
    follow = ledger(second / "recovery.jsonl")
    assert [r["id"] for r in follow] == [r["id"] for r in orig if r["status"] != "pass"]
    why = {"universes": "Unsupported universes", "timeout": "Timeout",
           "source_error": "Source error", "no_target": "No target function",
           "inventory": "Unresolved inventory", "no_link": "No link to target",
           "residual": "Residual reference"}
    attempted = Counter(r["initial"] for r in follow)
    recovered = Counter(r["initial"] for r in follow if r["status"] == "pass")
    assert attempted.keys() == why.keys()
    for key, title in why.items():
        n, k = attempted[key], recovered[key]
        assert f"{title} & {n} & {k} & {n-k} " in app
    direct, linked, total = [sum(len(r.get(field, [])) for r in orig)
                             for field in ("direct", "linked", "inventory")]
    assert f"{direct} of {total:,} named statements" in app
    assert f"linked count to {linked}" in app
    extra = sum(len(r.get("linked", [])) for r in follow)
    assert f"added {extra} linked statements" in app
    p11 = {r["id"] for r in orig if r["p11"]}
    n1 = sum(r["status"] == "pass" and r["id"] in p11 for r in orig)
    n2 = n1 + sum(r["status"] == "pass" and r["id"] in p11 for r in follow)
    assert f"from {n1}/{len(p11)} to {n2}/{len(p11)}" in app


def check_wave4(body: str, app: str) -> None:
    def summary(n):
        path, = (ROOT / "experiments").glob(f"{n}_*/results/summary.json")
        return json.loads(path.read_text())

    first, costs, replay = map(summary, (24, 25, 26))
    for study in (first, replay):
        assert study["n"] == 50
        assert f"{study['counts']['certified']}/50" in body
        assert not study["counts"]["flag"]
        assert study["counts"]["reject"] + study["counts"]["abstain"] == 50

    def fields(study, key):
        bounds = "--".join(f"{v * 100:.1f}" for v in study["intervals"][key])
        return f"{study['counts'][key]}/50 & {bounds}"

    for label, key in [("Certified omission", "certified"), ("Clean flag", "flag"),
                       ("Clean abstention", "abstain")]:
        assert f"{label} & {fields(first, key)} & {fields(replay, key)} " in app
    pairs = replay["pairs"]
    assert f"{pairs['01']} gains and {pairs['10']} losses" in app
    assert pairs["01"] - pairs["10"] == replay["counts"]["certified"] - first["counts"]["certified"]
    assert costs["arithmetic"] == "PASS" and costs["budgets"] == len(costs["groups"])*50
    assert f"{costs['subset_pairs']:,} pairs of subsets in {costs['small_cells']:,} cells" in app
    assert {r["H"] for r in costs["groups"]} == {8, 50-first["counts"]["certified"]}
    for row in costs["groups"]:
        selected = {r["K"]: f"{r['fixed']}/{r['mixed']}" for r in row["examples"]}
        values = [row["H"], row["c"], f"{row['improved']}/50", row["maximum"], row["first_k"]]
        assert " & ".join(map(str, values + [selected.get(k, "---") for k in (1, 5, 10)])) in app
        if row["H"] == 8 and row["c"] == 10:
            fixed, mixed = selected[5].split("/")
            assert f"ceiling of {mixed}, versus {fixed} for fixed quotas" in body
    for n, label in ((27, "Original groups (interrupted)"), (28, "Smaller groups")):
        result = summary(n)
        data = result["counts"]
        assert result["panel"] == 50 and result["eligible"] == 34 and data["slots"] == 382
        assert sum(result["first_input"].values()) == data["hit"] == data["recovered"] + data["new"]
        row = [label] + [f"{data[k]}/{den}" for k, den in
                         (("hit", 34), ("recovered", 5), ("new", 29), ("flag", 34), ("abstain", 34))]
        assert " & ".join(row) in app
        assert f"{data['hit']}/34" in body and f"{data['hit']}/50" in app
    search_dir, = (ROOT / "experiments").glob("27_*")
    replay_dir, = (ROOT / "experiments").glob("28_*")
    inventory, = (ROOT / "experiments").glob("24_*/inventory.json")
    tasks = json.loads(inventory.read_text())["tasks"]
    supplied = {t["id"] for t in tasks if t["supplied"]}
    assert len(tasks) == len({t["id"] for t in tasks}) == first["n"]
    assert len(supplied) == first["counts"]["supplied"] == 42
    assert f"{len(supplied)}/{len(tasks)} had one" in body

    with (replay_dir / "results/tasks.csv").open() as src:
        rows = list(csv.DictReader(src))
    eligible = {r["id"] for r in rows}
    assert len(eligible) == len(rows) == summary(28)["eligible"]
    assert eligible <= {t["id"] for t in tasks}
    assert len(eligible - supplied) == 5
    assert f"supplied for only {len(eligible & supplied)}/{len(eligible)} tasks" in app
    assert all(r["id"] in supplied for r in rows if r["hit"] == "True")

    # The original run completed the point checks. Its unstarted or unfinished
    # universal proofs stayed outside the partitioned replay by design.
    with gzip.open(search_dir / "results/logs.json.gz", "rt") as src:
        slots = json.load(src)
    with gzip.open(replay_dir / "results/universal.json.gz", "rt") as src:
        replayed = json.load(src)
    unfinished = {k for k, v in slots.items() if "universal" not in v}
    assert set(replayed) == set(slots) - unfinished
    assert len(replayed) == summary(28)["attempts"] == 298
    assert len(unfinished) == summary(27)["counts"]["incomplete"] == 84
    missing = {slots[k]["task"] for k in unfinished}
    known = {r["id"] for r in rows if r["known"] == "True"}
    assert missing.isdisjoint({slots[k]["task"] for k in replayed})
    assert (len(missing), len(missing & known), len(known - missing)) == (8, 3, 2)
    assert all(r["hit"] == "False" for r in rows if r["id"] in missing)
    checkpoint = json.loads((replay_dir / "results/checkpoint_150/checkpoint.json").read_text())
    assert checkpoint["attempts"] == 150 and checkpoint["counts"]["hit"] == 7
    assert checkpoint["attempts"] + checkpoint["counts"]["unresolved"] == len(replayed)
    example, = [r for r in rows if r["name"] == "removeElement"]
    choice = json.loads((search_dir / "results/proposals.json").read_text())[example["first"]]
    assert choice == dict(task="verina_basic_29", index=2, slot=1, alt="#[]")
    assert "s=[10,20,30,40]" in app and "k=0" in app and "removeElement" in app
    assert summary(28)["counts"]["previous"] == summary(27)["counts"]["hit"]
    assert "1247/24990" in app and "2123/41328" in app
    assert "MixedReview" in app and "mixed\\_review\\_incompatible" in app
    assert not re.search(r"(?:168 (?:checked|tracked) declarations|15 modules|@@)", body + app)


def check_receipt_numbers() -> None:
    body = (PAPER_DIR / "paper_body.tex").read_text()
    app = (PAPER_DIR / "appendix.tex").read_text()
    check_native_counts(body, app)
    check_wave4(body, app)
    full = body + "\n" + app

    s11 = json.loads((ROOT / "experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/results/summary.json").read_text())
    s12 = json.loads((ROOT / "experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/results/summary.json").read_text())
    s13 = json.loads((ROOT / "experiments/13_conformal_ppi_evalue_baselines_under_shift_start_25Dec2026/results/summary.json").read_text())
    s14 = json.loads((ROOT / "experiments/14_lean_env_interconnected_library_scaling_start_25Dec2026/results/summary.json").read_text())
    s15 = json.loads((ROOT / "experiments/15_live_prospective_witness_audit_and_measured_costs_start_25Dec2026/results/summary.json").read_text())
    s16 = json.loads((ROOT / "experiments/16_wild_multitheorem_multiprobe_and_spec_consistent_audit_start_26Dec2026/results/summary.json").read_text())
    s17 = json.loads((ROOT / "experiments/17_identity_aware_repeat_denoising_vs_persistent_fp_start_27Dec2026/results/summary.json").read_text())
    s18 = json.loads((ROOT / "experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026/results/summary.json").read_text())
    s19 = json.loads((ROOT / "experiments/19_contract_aligned_3family_synthesis_and_soundness_closure_start_29Dec2026/results/summary19.json").read_text())
    s20 = json.loads((ROOT / "experiments/20_waingarten_cis6770_tolerant_and_distance_cert_start_30Dec2026/results/summary.json").read_text())
    wrows = list(csv.DictReader((ROOT / "experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/results/witness_scaling.csv").open()))
    by_eps = {float(r["eps"]): r for r in wrows}

    q_noisy_1 = int(by_eps[0.01]["q_noisy_a005_s080"])
    q_noisy_10 = int(by_eps[0.10]["q_noisy_a005_s080"])
    q_wit81_1 = int(by_eps[0.01]["q_witness_cp95_lo"])
    q_wit81_10 = int(by_eps[0.10]["q_witness_cp95_lo"])
    q_wild_10 = int(by_eps[0.10]["q_wild86_pt"])

    assert f"{q_noisy_1:,}" in full, f"Missing exact q_noisy_1={q_noisy_1:,}"
    assert str(q_noisy_10) in full, f"Missing exact q_noisy_10={q_noisy_10}"
    assert str(q_wit81_1) in full and str(q_wit81_10) in full
    assert str(q_wild_10) in full, f"Missing exact q_wild_10={q_wild_10}"
    p8_10_lo, p8_10_pt = int(by_eps[0.10]["q_ttj80_cp95_lo"]), int(by_eps[0.10]["q_ttj80_pt"])
    p8_1_lo, p8_1_pt = int(by_eps[0.01]["q_ttj80_cp95_lo"]), int(by_eps[0.01]["q_ttj80_pt"])
    assert f"{p8_10_lo} / {p8_10_pt}" in body, f"Missing exact P8 eps=10% cell {p8_10_lo} / {p8_10_pt}"
    assert f"{p8_1_lo} / {p8_1_pt}" in body, f"Missing exact P8 eps=1% cell {p8_1_lo} / {p8_1_pt}"
    assert "107.5" not in full, "Stale 107.5x ratio found in manuscript!"
    assert r"\usepackage[preprint]{icml2027}" in (PAPER_DIR / "main_arxiv.tex").read_text(), "main_arxiv.tex must use [preprint]!"
    for stale in ("9,884", "9,920", "162 Lean", "162 checked", "162 decl"):
        assert stale not in full, f"Stale non-exact number found in manuscript: {stale}"

    # Exp 11 & 12
    assert str(s11["n_unique_scalar_items_opus"]) in full
    assert f"{s11['id_cv_cp_passed_folds']}/{s11['id_cv_cp_decided_folds']}" in full
    assert f"{s11['id_cv_plugin_passed_folds']}/{s11['id_cv_plugin_decided_folds']}" in full
    assert "0/94" in full and "0/282" in full
    assert str(s12["part_a"]["gold_files"]) in full
    assert f"{s12['part_a']['per_query_frac_loglog_slope']:.4f}" in full, "Exact negative slope missing!"
    # Exp 13
    rcps_cc = s13["cross_class_90"]["task_rcps_bonf"]
    ev_id = s13["in_distribution_90"]["evalue_seq"]
    ev_cc = s13["cross_class_90"]["evalue_seq"]
    assert f"{ev_id['n_pass']}/{ev_id['n_decided']}" in full
    assert f"{rcps_cc['n_fail']}/{rcps_cc['n_decided']}" in full
    assert f"{ev_cc['n_fail']}/{ev_cc['n_decided']}" in full
    # Exp 14
    pa14 = s14["part_a_init_std_lean_env"]
    pb14 = s14["part_b_veribench_fixed"]
    assert f"{pa14['total_raw_constants']:,}" in full
    assert f"{pa14['retained_declarations']:,}" in full
    assert f"{pa14['log_log_slopes_vs_N']['rinf_all']:.4f}" in full
    assert f"{pa14['log_log_slopes_vs_N']['r1_direct']:.4f}" in full
    assert f"{pb14['log_log_slope']:.4f}" in full
    # Exp 15 & 16
    assert f"{s15['w_p10_wall_median']:.3f}" in full
    assert f"{s15['w_frozen_char_max']:.2f}" in full
    assert f"{s15['live_prospective_30']['gemini4_neon_med']['w_total_wall_ratio']:.3f}" in full
    assert f"{s15['live_prospective_30']['gpt6_astra']['w_total_wall_ratio']:.3f}" in full
    g16 = s16["live"]["gemini4_neon_med"]
    assert f"{g16['by_k']['k3']['clean_fp']}/20" in full
    assert f"{g16['by_k']['k3']['low_hits']}/20" in full
    assert f"{g16['fleet_10k_eps1']['q_hyp_pt']:,}" in full
    assert "1,126" in full and "1,475" in full and "4,197" in full
    g17 = s17["models"]["gemini4_neon_med"]
    c17 = s17["models"]["gpt6_astra"]
    assert f"{g17['persistent_5of5_count']}/24" in full
    assert f"{c17['persistent_5of5_count']}/24" in full
    assert f"{g17['by_r']['r5']['q_tot_emp_unan_eps1']:,}" in full
    assert "171 checked declarations" in body and "171 tracked declarations" in app
    assert "16 modules" in body and "16 modules" in app
    review, = (ROOT / "experiments").glob("23_*")
    finite = json.loads((review / "results/summary.json").read_text())
    for field in ("budget_cells", "matrices"):
        n = finite[field]
        assert f"{n:,}/{n:,}" in app
    assert f"{finite['pairs']:,} pairs" in app
    example = json.loads((review / "results/illustration.json").read_text())
    h = json.loads(next((ROOT / "experiments").glob("22_*/results/census/summary.json")).read_text())["gates"]["H22b"]
    if example["conditional"]:
        one = example["conditional"][0]
        assert one["hidden"] == 1 and one["unsupported"] == h["n"] - h["count"]
        assert f"{one['zero_alarms']} of the {one['unsupported']} unsupported files" in body
        five = example["conditional"][1]
        assert five["hidden"] == 5 and f"With five omissions the minimum is {five['zero_alarms']}." in body
    ref1, ref5 = example["reference"]
    assert ref1["allowed_5pct"] == ref1["zero_alarms"]
    assert f"one omission needs {ref1['zero_alarms']} inspections" in app
    assert f"Five omissions need {ref5['allowed_5pct']} at $c=19$ and {ref5['zero_alarms']} at $c=20$" in app
    assert not any(tag in full for tag in ["KONE","KTWO","KEXPORT","KFIT","KREVIEW","NATIVETABLE"])
    assert not re.search(r"(?<![,{}])\b151\b(?!\.\d)", full), "Stale 151 Lean declaration count found in manuscript!"
    assert not re.search(r"(?<![,{}])\b145\b(?!\.\d)", full), "Stale 145 Lean declaration count found in manuscript!"
    assert not re.search(r"(?<![,{}])\b136\b(?!\.\d)", full), "Stale 136 Lean declaration count found in manuscript!"
    # Exp 20 exact receipts (including stale pre-QA minimum guards)
    t20_0 = s20["tolerant_grid"][0]
    t20_1 = s20["tolerant_grid"][1]
    full_norm = full.replace("{,}", ",")
    assert str(t20_0["q_wit_p8"]) in full_norm and f"{t20_0['q_scalar_ref']:,}" in full_norm
    assert str(t20_1["q_wit_p8"]) in full_norm and f"{t20_1['q_scalar_ref']:,}" in full_norm
    assert f"{t20_0['ratio_ref_over_wit_p8']:.2f}" in full_norm and f"{t20_0['ratio_opus_over_wit_p8']:.2f}" in full_norm
    assert f"{t20_1['ratio_ref_over_wit_p8']:.2f}" in full_norm and f"{t20_1['q_wit_p13b_cp95_robust']:,}" in full_norm
    assert "91.7" in full_norm and "95.5" in full_norm and "waingarten2026cis6770" in body
    for stale20 in ("12,255", "15,683", "18.71", "16.46", "25.9%--77.1%"):
        assert stale20 not in full_norm, f"Stale pre-QA Exp 20 number found in manuscript: {stale20}"
    # Exp 18 exact receipts + cell-by-cell Table 5 assertions (C2 closure)
    g18_11 = s18["p11"]["models"]["gemini4_neon_med"]
    g18_13b = s18["p13b"]["models"]["gemini4_neon_med"]["witness"]
    c18_13b = s18["p13b"]["models"]["gpt6_astra"]["witness"]
    assert f"{g18_11['low_hits']}/20" in full and f"{g18_11['fleet_10k_eps1']['q_hyp_pt']:,}" in full
    assert f"{g18_13b['def_tp']}/13" in full and f"{100*g18_13b['def_recall']:.1f}" in full
    assert f"{c18_13b['def_tp']}/13" in full and f"{100*c18_13b['def_recall']:.1f}" in full
    assert f"{g18_13b['wall_savings_vs_noisy_9776_cp95_lo']:.2f}" in full
    assert str(s18["p13b"]["total_theorems"]) in full
    assert "0/13" in full and "0/52" in full
    # Exact Table 5 (tab:witness) Exp 18 & Exp 19 cell assertions (both eps=10% and eps=1% with-replacement)
    f11 = g18_11["fleet_10k_eps1"]
    assert f"{f11['q_wr_eps10_cp95_lo']:,} / {f11['q_wr_eps10_pt']:,}" in body, "Missing exact Table 5 P11 eps=10% cell"
    assert f"{f11['q_wr_cp95_lo']:,} / {f11['q_wr_pt']:,}" in body, "Missing exact Table 5 P11 eps=1% cell"
    assert f"{g18_13b['q_wr_eps10_cp95_lo']:,} / {g18_13b['q_wr_eps10_pt']:,}" in body, "Missing exact Table 5 P13b Gem4 eps=10% cell"
    assert f"{g18_13b['q_wr_eps1_cp95_lo']:,} / {g18_13b['q_wr_eps1_pt']:,}" in body, "Missing exact Table 5 P13b Gem4 eps=1% cell"
    assert f"{c18_13b['q_wr_eps10_cp95_lo']:,} / {c18_13b['q_wr_eps10_pt']:,}" in body, "Missing exact Table 5 P13b Astra eps=10% cell"
    assert f"{c18_13b['q_wr_eps1_cp95_lo']:,} / {c18_13b['q_wr_eps1_pt']:,}" in body, "Missing exact Table 5 P13b Astra eps=1% cell"
    g19 = s19["models"]["gemini4_neon_med"]["contract_witness"]
    c19 = s19["models"]["gpt6_astra"]["contract_witness"]
    o19 = s19["models"]["claude_opus_5_5"]["contract_witness"]
    assert f"\\textbf{{{g19['q_wr_eps10_cp95_lo']:,}}} / {g19['q_wr_eps10_pt']:,}" in body, "Missing exact Table 5 Exp 19 eps=10% cell"
    assert f"\\textbf{{{g19['q_wr_eps1_cp95_lo']:,}}} / {g19['q_wr_eps1_pt']:,}" in body, "Missing exact Table 5 Exp 19 eps=1% cell"
    assert f"{g19['wall_savings_bal_cp95']:.2f}" in full and f"{g19['wall_savings_rewt_cp95']:.2f}" in full
    assert f"{c19['wall_savings_bal_cp95']:.2f}" in full and f"{c19['wall_savings_rewt_cp95']:.2f}" in full
    assert f"{o19['wall_savings_bal_cp95']:.2f}" in full and f"{o19['wall_savings_rewt_cp95']:.2f}" in full
    assert "0.0156" in full and "26/26" in full and "13/13" in full and "0/39" in full
    assert "0.015624" not in full, "Prematurely rounded 0.015624 found!"
    for stale18 in ("284 / 118", "843 / 486", "2,884 / 972", "51,644", "3--34"):
        assert stale18 not in full, f"Stale Exp 18 number found in manuscript: {stale18}"
    for stale16 in ("1,390", "1,137", "4 sound channels"):
        assert stale16 not in full, f"Stale Exp 16 claim found in manuscript: {stale16}"
    # Verify preprint Fig 4 legend uses VeriBench while main.pdf has 0 VeriBench leaks
    p_arxiv_txt = subprocess.check_output(["pdftotext", str(PAPER_DIR / "main_arxiv.pdf"), "-"], text=True)
    assert "VeriBench modular (fixed)" in p_arxiv_txt, "main_arxiv.pdf Fig 4 legend must say VeriBench modular (fixed)!"
    # Abstract length & raw-tag hygiene ([m5])
    m_abs = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", body, re.S)
    assert m_abs, "Missing abstract!"
    abs_plain = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", " ", m_abs.group(1))
    abs_words = re.findall(r"[A-Za-z0-9]+", abs_plain)
    assert len(abs_words) <= 255, f"Abstract too long: {len(abs_words)} words"
    for raw_tag in ("H2_list_fold", "H3_rare_cex", "high_5", "PY_DISAGREE_VERIFIED"):
        assert raw_tag not in full, f"Raw internal tag leaked into manuscript: {raw_tag}"
    assert "AGY" not in full, "Internal shorthand AGY leaked into manuscript!"
    assert "`" not in body and "`" not in app, "Found stray Markdown backtick in LaTeX source!"
    print(f"Receipt number & exact-consistency checks (Exps 11-28 + 16 Lean modules [171 decls], Abstract={len(abs_words)}w): PASS")


def check_final_pass(target: str) -> None:
    """Ignore stale build products. Never overwrite the reader's LaTeX intermediates."""
    log_root = os.getenv("PAPER_LOG_ROOT")
    if log_root:
        out = Path(log_root) / target
        check_log_clean(out / f"{target}.log", target)
        assert (out / f"{target}.pdf").read_bytes() == (PAPER_DIR / f"{target}.pdf").read_bytes()
        return
    log = PAPER_DIR / f"{target}.log"
    inputs = [PAPER_DIR / name for name in (f"{target}.tex", "appendix.tex", "paper_body.tex",
                                             "references.bib", "icml2027.sty", f"{target}.pdf")]
    if log.exists() and all(log.stat().st_mtime_ns >= f.stat().st_mtime_ns for f in inputs):
        check_log_clean(log, target)
        return
    with tempfile.TemporaryDirectory(prefix="oversight-paper-") as temp:
        out = Path(temp)
        # BibTeX can otherwise consume stale auxiliary files in the working tree.
        for ext in ("tex", "sty", "bst", "bib"):
            for src in PAPER_DIR.glob("*." + ext):
                shutil.copy2(src, out)
        shutil.copytree(PAPER_DIR / "figures", out / "figures")
        result = subprocess.run(["latexmk", "-g", "-pdf", "-interaction=nonstopmode", "-halt-on-error",
                                 f"{target}.tex"], cwd=out, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
        assert result.returncode == 0, result.stdout[-1500:]
        check_log_clean(out / f"{target}.log", target)
        def pages(folder):
            return subprocess.check_output(["pdftotext", "-layout", str(folder / f"{target}.pdf"), "-"])
        assert pages(out) == pages(PAPER_DIR), f"{target}.pdf does not match a fresh build"


def main() -> None:
    check_pdf_pages(PAPER_DIR / "main.pdf", "main.pdf (ICML 2027 anonymous)")
    check_pdf_pages(PAPER_DIR / "main_arxiv.pdf", "main_arxiv.pdf (preprint)")
    check_anonymity(PAPER_DIR / "main.pdf")
    for target in ("main", "main_arxiv"):
        check_final_pass(target)
    check_receipt_numbers()
    print("ALL ICML PAPER CHECKS PASSED.")


if __name__ == "__main__":
    main()
