# Pre-Registered Protocol — Experiment 17: Identity-Aware Repeat Denoising vs. Persistent Clean False Positives

- **Date:** 12-27-2026 (`America/Los_Angeles`)
- **Budget:** `$0.00` paid API spend (strictly local CPU and locally signed-in CLI subscriptions with `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY` stripped from environment).
- **Seed:** `20261227` (`2,000`-draw `24`-task cluster bootstrap for 95% CIs; exact one-sided 95% Clopper–Pearson bounds).
- **Scope boundary:** Formal Specification Coverage ($C$) only (theorem statements, `Pre`, `Post_prop`, `correctness_thm`; proof bodies omitted).

## 1. Frozen Benchmark & Prompt
- **Dataset:** Read-only `/Users/brandomiranda/trustworthy-theorem-judges/experiments/79_vb256_cue_free_wrong_program_certified_completeness_start_25Dec2026/results/bank79.json` (`P7` cue-free wrong-program certified completeness): all `24` clean `equiv_rewrite` (`y = 1`) + all `24` defective `wrong_prog_incomplete` (`y = 0`) items (`N = 48` balanced items across all `24` distinct tasks).
- **Prompt:** Identical reference-free `M1_equiv` cue-free scalar prompt from `run_exp79.py` (`python_src` + `cand_spec`, returning `{"p_sound": <0..1>, "reason": "<one sentence>"}`; flagged defective iff `p_sound < 0.50`).

## 2. Blinded `r = 5` Independent Repeat Protocol
- **Isolation:** Empty working directory `/tmp/exp17_blind_cwd`, API keys stripped, `SHA-256` prompt hash logged, full raw response + parsed `p_sound` + wall-clock seconds saved per call (`48 × 5 = 240` calls per model).
- **Models (2 independent frontier families):**
  1. `gemini4_neon_med` (`agy --model gemini-4-neon-medium --sandbox --disable-slash-commands -p ...`, `workers = 6`)
  2. `gpt6_astra` (`codex exec --skip-git-repo-check -s read-only -m gpt-6-astra -o ...`, `workers = 6`)

## 3. Primary Metrics & Honest Retention
1. Empirical clean FPR $\hat{\alpha}_{\mathrm{unan}}(r)$ ($r$-of-$r$ unanimity, $r \in \{1..5\}$) and $\hat{\alpha}_{\mathrm{maj}}(r)$ (majority vote, $r \in \{1, 3, 5\}$) vs. idealized independent predictions ($\hat{\alpha}_1^r$ and binomial majority tail).
2. Empirical defective sensitivity $\hat{s}_{\mathrm{unan}}(r)$ and $\hat{s}_{\mathrm{maj}}(r)$ across $r \in \{1..5\}$.
3. **Persistent clean-FP floor** $\hat{\alpha}_{\mathrm{pers}} = \frac{1}{24} \sum_{i \in \mathrm{clean}} \mathbf{1}[\text{all } 5/5 \text{ repeats flag } i]$ and within-item binary intra-class correlation $\hat{\rho}_{\mathrm{within}}$ (one-way random-effects ICC across the 5 repeats on clean items).
4. Exact binomial 95%/5% total judge calls $q_{\mathrm{tot}} = r \cdot m$ at $N = 10{,}000, \varepsilon = 1\%$ comparing idealized independent `r = 5`, empirical `r = 1, 3, 5` unanimity/majority, and Lean-kernel dual-witness `P8` on the exact same `24` tasks.
5. Report all exact counts, denominators, task-bootstrap 95% CIs, and any negative/mixed outcomes honestly.
