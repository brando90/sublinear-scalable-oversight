# Checkpoint — Experiment 19 (`12-29-2026`) — COMPLETE (4/4 Pre-Registered Gates SUPPORTED)

- **Pre-registration freeze:** `9159583` (`PREREG.md`, `PROTOCOL.md`, `verifier19.py`, `run_exp19.py`, `analyze_exp19.py`, `test_exp19.py`, Lean 4.36.0 `151/151` decls).
- **Part A (COMPLETE):** `gemini4_neon_med` (`26/26`, `13/13` TP, `0/13` FP, `21.06x`/`33.34x`) & `gpt6_astra` (`26/26`, `13/13` TP, `0/13` FP, `+7` gained, exact $p=0.0078125$, exact $p_{\mathrm{Holm}}=0.015625$, `14.83x`/`39.07x`).
- **Part B (COMPLETE):** `claude_opus_5_5` via `vals-claude` after `13:40 CST` reset (`26/26` scalar `0/13` FP / `13/13` TP; `26/26` contract-aligned witness `0/13` FP / `13/13` TP, `16.82x`/`24.29x` CP95 modeled wall savings).
- **Two-Process OS Isolation Hardening (Post Stage 8B Codex C1):** `verifier18.py` isolates trusted `source.py` evaluation and untrusted `f_bug` evaluation in two separate `python3 -I` subprocesses with trusted parent-process exact type/disagreement comparison (`26/26` adversarial exploits blocked, `0/78` witness replay discrepancies across all 3 companies).
