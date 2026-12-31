# Project: brando90/sublinear-scalable-oversight

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/AGENTS.md>

**TLDR:** Early-stage research repository on sublinear algorithms with guarantees for scalable oversight: can a human or LLM judge get higher confidence by examining only a sublinear part of an agent's massive output? Inspired by Ronitt Rubinfeld's MIT 6.5240 *Sublinear Time Algorithms* (Fall 2026). The project plans Lean 4 formalization of the guarantees plus differential testing (DT) of the formal assumptions against reality. Work in numbered dated `experiments/` folders straight on `origin/main` (experiments over branches; no feature branches, PRs, or issues), and follow Brando's shared `agents-config` standards. `AGENTS.md` and `CLAUDE.md` are byte-identical.

## Start here

At each new non-trivial task, refresh and read the home-level index `~/agents-config/INDEX_RULES.md`, and follow its triggered rules:

```bash
if [ -d "$HOME/agents-config/.git" ]; then git -C "$HOME/agents-config" pull --ff-only
else git clone https://github.com/brando90/agents-config.git "$HOME/agents-config"; fi
```

If offline, read <https://raw.githubusercontent.com/brando90/agents-config/main/INDEX_RULES.md>. Also read `~/agent-sync/PRIORITIES.md`, `~/agent-sync/coding/STATE.md`, and the last 20 lines of `~/agent-sync/coding/log.md` at task start, and append one log line (plus update `coding/STATE.md` if state changed) at task end.

Then read [README.md](README.md), including the core research questions from Brando's handwritten prompt.

## 1. Repository identity and layout

- **Standalone repository:** `origin` is `brando90/sublinear-scalable-oversight` (<https://github.com/brando90/sublinear-scalable-oversight>, not a fork). Single `main` branch.
- **Four-bucket root layout** (agents-config `skills/expt-folders/references/research-repo-layout.md`):
  - [experiments/](experiments/README.md): every study, with its scripts, protocols, logs, and results; unstarted proposals in `experiments/ideas/`.
  - [paper_latex_and_notes/](paper_latex_and_notes/README.md): papers, research notes, and summaries of the Rubinfeld course notes.
  - [src/](src/README.md): shared code (audit simulators, samplers, testers) and shared prompts.
  - `lean/`: Lean 4 (`v4.36.0`) formalization of the sublinear oversight guarantees (`SublinearOversight/Core.lean`, `SublinearOversight/TwoSided.lean`).
- **Status:** Active (`12-30-2026`): Experiments 01–28, all 16 Lean 4.36.0 modules (`171/171` verified declarations through `lean/SublinearOversight.lean`, including machine-checked Le Cam / $\chi^2$-TV lower bound, certified unconditional witness separation, Ville's maximal optional-stopping inequality, multi-probe witness amplification, fixed-$r$ / deterministic / randomized adaptive full-transcript / infinite-repeat latent-type oracle lower bounds, and tolerant $\varepsilon_0>0$ auditing + certified distance bounds, plus finite inspection bounds and a two-price review example), the 8-page ICML 2027 manuscript (`paper_latex_and_notes/icml2027_paper/main.pdf`), and the 28-study technical report are live on `main`. Never invent results, numbers, or citations.

## 2. Research workflow: numbered dated experiment folders straight to `main`

Commit and push directly to `main`, following the owner's standing instruction.
Inspect changes and preserve concurrent work: `git pull --rebase` before pushing,
never force-push, and never clobber in-flight edits. Each piece of work lives in
`experiments/<name>/` on `main`, never in a long-lived branch. Use
`experiments/NN_<setup_name>_start_<DDMonYYYY>/` as the canonical record.
Do not create branches or pull requests for that work. Shared files such as
`README.md`, `AGENTS.md`, `CLAUDE.md` and the manuscript stay where they belong.

- **Experiments over branches:** put every new experiment, analysis, literature review, or course-note summary in its own numbered dated folder on `main`, using the local `America/Los_Angeles` date. New studies take the next free two-digit number; never reuse or overwrite an existing folder. Put unstarted proposals in `experiments/ideas/<descriptive_setup>/`.
- **Keep data and code together:** keep each experiment's `README.md` (question, hypothesis, decision criterion), frozen `PROTOCOL.md`, scripts, configs, logs, results, and `results.md` inside its folder, and update [experiments/README.md](experiments/README.md) in the same commit.
- **Stray branches:** if any non-`main` branch exists locally or on `origin`, inspect its diff against `main` so no unique work is lost, merge it into `main`, push `main`, and delete the merged branch so only `main` remains.
- **Clean staging:** stage with explicit pathspecs (`git add -- <files>`), never `git add -A`. Do not edit root `.gitignore` unless Brando explicitly asks. Credentials, API keys, `.env`, and private secrets never enter Git.
- **Synchronized instructions:** keep `AGENTS.md` and `CLAUDE.md` byte-identical (`cmp -s AGENTS.md CLAUDE.md`) and consistent with [`.cursor/rules/`](.cursor/rules/).

## 3. Research directions and standards

- **Scope boundary — theorems and specs, not Lean proofs:** Lean 4's kernel already verifies proofs mechanically and perfectly (Proof Completion $P$), so **proofs do not need scalable oversight**. Every experiment, mapping, and formalization in this repo must target **formal specifications, theorem statements, interface contracts, and unproven theorems/requirements** (Formal Specification Coverage $C$): auditing an agent's massive set of $N$ specs/theorems by inspecting $o(N)$ of them. Never frame Lean-checked proofs as needing scalable oversight.
- **Core question:** sublinear algorithms with guarantees for scalable oversight: higher confidence by looking only at a sublinear part of an agent's massive output (for example by a human or LLM judge). Sub-questions: how parallelism helps and what trade-offs or dependencies limit it; collecting the SOTA MIT notes (Ronitt Rubinfeld's course); encoding increasingly accurate assumptions so the (Lean) proofs approach reality; and whether differential testing (DT) with reality can supply accurate assumptions for the (Lean) maths.
- **Lean formalization (planned):** guarantees stated as theorems are machine-checked in Lean 4 (pinned toolchain, zero `sorry`, `#print axioms` within `propext`, `Classical.choice`, `Quot.sound`, compiler output saved), alongside deterministic seeded `pytest` numerical checks. Label anything not Lean-checked explicitly (`"numerically checked, Lean pending"`, `"analytical"`, or `"cited"`).
- **Differential testing of assumptions against reality (planned):** state each assumption a Lean theorem relies on explicitly, test it against real model outputs, judge behavior, and tasks, and record where the assumption holds or fails. Use the mismatches to refine the assumptions, and keep a record of which version of each assumption a proof uses.
- **Pre-registration:** commit `PROTOCOL.md` (question, hypotheses, metrics, splits, decision rules, budget) before measured runs. Use `train` / `validation` / `test` splits only, with no train/eval overlap.
- **Retain counterevidence:** report `NOT_ESTABLISHED` and `NOT_SUPPORTED` gates with the same prominence as `SUPPORTED` gates.
- **Research precision:** read every number, setting, and citation from committed files or receipts before writing it; never fabricate.

## 4. Result clarity and reporting

- Every reported number, table, plot, and caption states the data and split with exact `n`, the metric (name, definition, range, better direction), the difference order in words, the uncertainty (interval type, resampling unit, draws), and the model/judge, harness, and compute used.
- Call `ax.grid(True)` on every new or regenerated Matplotlib data subplot. Keep `results.md` and `CKPT_*.md` live.
- Keep replies short and results-first, and end with `TLDR-end: [sublinear-scalable-oversight: <task>] ...`.

## 5. Verification and opt-in QA

- **Before pushing:** run relevant `pytest` / `test_*.py` suites, `cmp -s AGENTS.md CLAUDE.md`, check that local Markdown links resolve on edited docs, and run `git diff --check`.
- **Model-reviewer QA** (`light qa`, `mid qa`, `mega qa`) is explicit opt-in only (agents-config Hard Rule 3).

## 6. Related repositories

- `brando90/agents-config`
- `brando90/agent-sync`
- `brando90/the-difficulty-confound`
- `brando90/provable-reward-hacking-tests-vs-proofs`
- `brando90/trustworthy-theorem-judges`
