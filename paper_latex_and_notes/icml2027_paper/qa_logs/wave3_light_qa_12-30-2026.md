# Wave 3 Light QA · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/paper_latex_and_notes/icml2027_paper/qa_logs/wave3_light_qa_12-30-2026.md>

**TLDR:** The reviewer found no material factual or mathematical errors in the supplied evidence. The native contract study supports extraction and type compatibility claims. It leaves native satisfaction unproved.

## Review scope

Light QA used **1 model, 1 stage**. The requested Claude route produced no review. The explicit Fable option required credits and the configured Stanford model had reached its five-hour limit. The authorized fallback ran once in Cursor ask mode with `grok-4.7-high` and no API keys. It returned success after 214.223 seconds. New paid API spend was $0.00.

The reviewer received selected [paper and repository text at a04d19a](https://github.com/brando90/sublinear-scalable-oversight/tree/a04d19a643daef7f6f2574aa938bcd364fa7bbb0), plans and results for Experiments 21–23, the two extractors, the finite review proof, arithmetic and gate checks, and verification output. The reviewer assessed that packet in read-only mode. No independent compiler rerun or full-paper audit was requested from the reviewer.

> One read-only Light QA pass on the enclosed Wave 3 research evidence. No tools, edits, delegation or communications. Compare preregistrations, extraction versus satisfaction, pairing and denominators, timing and selection caveats, and the exact Lean theorem hypotheses versus manuscript claims, including the 19/20 factors and rounding. Find material factual or mathematical errors and precise corrections. Give a verdict and at most five prioritized findings with section or file pointers in under 350 words. Do not assume anything missing from excerpts is absent in the project.

## Findings and disposition

1. Six of seven extraction and portability thresholds were missed. Only the extra links after unfolding passed. The seven reported ranges agree with the stored intervals after rounding.
2. Reconstructing requirements on 76/100 files and fitting the three archived programs on 9/13 tasks establish different facts. Neither proves the programs satisfy those requirements.
3. The two compiler passes account for all 40 failures, with 16 recovered and 24 remaining. Among 39 programs, 28 fit, six have a type mismatch, two fail to compile and three lack an extracted contract. The three programs for one task are paired.
4. The follow-up used observed failures. Five provisional rows preceded a parser repair. CPU load limits the interpretation of timeout recovery.
5. The Lean bounds assume the incidence counts. The reviewer confirmed the factors 19 and 20 and the integer minima. With 24 unsupported files, both policies need 23 reviews for one hidden omission and 10 for five.

No scientific change was requested. We removed a duplicated time zone from two records and updated the ranked table to match the corrected ledger. The plans, methods, numerical results and paper were unchanged.

## Deterministic checks

* All 153 tests passed in one run with the pinned Anarres source available at revision `67e10457d40edca9efaaf5673f31fb3a83523ce0`, the existing VeriBench dataset and numeric checker. The first local run skipped three tests because that checkout was missing. An isolated run initially lacked the paths to the latter two dependencies. Restoring those paths completed the suite.
* All 168 declarations in 15 modules resolved through the library root with allowed axioms. Receipt verification reproduced the reported counts and ranges. Two exact methods agreed on 10,100 budgets and all 240 incidence matrices passed.
* Each PDF has eight main pages, references on page nine and 20 pages total. The anonymous manuscript passed the identity check. Neither paper build had an overfull box, undefined reference or undefined citation. The 30-page technical report covers all 23 studies. All 64 source hashes and 23 linked ledgers matched.

Packet SHA-256 `759061926f97987bc8e75670d70bccdaf459645663c30de0ba3a62a77f3597f4`

Review text SHA-256 `b0d00db0c05326cfd6e9f631993cc43ad52a5c35a1faa721205bf25732c2fda1`

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] The review found no material correction in the evidence it checked. The native verification question remains open.
