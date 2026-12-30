# Experiment 20: Tolerant Specification Auditing, Certified Distance Bounds, and Judge-Consistency Diagnostics (Waingarten CIS 6770 Audit)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/20_waingarten_cis6770_tolerant_and_distance_cert_start_30Dec2026/README.md>
**Date:** 12-30-2026 (`America/Los_Angeles`)
**Spend:** `$0.00` (exact finite-sample math, Lean 4.36.0 machine-checked proofs, and frozen Exp 11/15/17/19 receipt replay).

## Research Question

Erik Waingarten's UPenn CIS 6770 (*Trust, but Verify: Property Testing of Large Language Models*, Fall 2026, Intro p. 2 & Part II) highlights two core challenges when bringing property testing to real LLMs: (1) real LLM-generated objects almost never have exact distance $0$, pushing theory *"between vanilla property testing and tolerant testing"*, and (2) LLM-as-a-judge self-consistency does not certify ground-truth accuracy.

For formal specification coverage ($C$), we ask:
1. **Tolerant Auditing ($\varepsilon_0 > 0$ vs. $\varepsilon_1$):** When an acceptable fleet has nonzero baseline defect rate $\varepsilon_0 > 0$, does 1-strike witness rejection break, and does two-sided witness auditing still preserve a large query advantage over noisy scalar judges ($\alpha > 0$)?
2. **Certified Distance Bounds ("between vanilla and tolerant testing"):** From $k$ verified witnesses in $q$ draws ($\alpha_{\mathrm{cert}} = 0$), how tight are exact Clopper–Pearson sensitivity-free lower bounds and FPR-free upper bounds on true defect prevalence $\varepsilon$ compared to noisy scalar judges?
3. **Consistency $\neq$ Accuracy Diagnostic:** On our frozen Exp 17 blinded $r=5$ `P7` judge receipts (`480` calls), how often are frontier LLM judges unanimously 5/5 self-consistent while systematically wrong?

## Hypotheses & Decision Criteria

See frozen [`PROTOCOL.md`](PROTOCOL.md). All four gates (`H20a`–`H20d`) are deterministic finite-sample or Lean 4.36.0 verifications with zero new paid API spend.
