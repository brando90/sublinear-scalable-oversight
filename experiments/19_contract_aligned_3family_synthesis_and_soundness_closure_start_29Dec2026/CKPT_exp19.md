# Checkpoint — Experiment 19 (`12-29-2026`)

- **Pre-registration freeze:** `9159583` (`PREREG.md`, `PROTOCOL.md`, `verifier19.py`, `run_exp19.py`, `analyze_exp19.py`, `test_exp19.py`, Lean 4.36.0 `151/151` decls).
- **Part A (COMPLETE):** `gemini4_neon_med` (`26/26`, `13/13` TP, `0/13` FP) & `gpt6_astra` (`26/26`, `13/13` TP, `0/13` FP), `52/52` untruncated receipts, `0/52` replay mismatches, `25/25` adversarial exploits blocked, `H19a`/`H19b`/`H19d` **SUPPORTED** (`gpt6_astra` `+7` gained, $p_{\mathrm{Holm}}=0.015624$).
- **Part B (Optional 3rd family `claude_opus_5_5`):** Pending `vals-claude` 5-hour reset at `13:40 CST` (`14:00 CST` `stanford-claude`). Resume command once unlocked:
  ```bash
  python3 experiments/19_contract_aligned_3family_synthesis_and_soundness_closure_start_29Dec2026/scripts/run_exp19.py \
    --models claude_opus_5_5 --arms scalar contract_witness --workers 3 --claude-config-dir "$HOME/.claude-vals" && \
  python3 experiments/19_contract_aligned_3family_synthesis_and_soundness_closure_start_29Dec2026/scripts/analyze_exp19.py
  ```
