# Cost of replaying supplied omission certificates · 01-01-2027

**As of 01-01-2027.** The eight recovered certificates took **49.333 seconds of recorded per-task replay work**. All eight became available **124.954–126.415 seconds after replay started**. The full 50-task replay cost **126.414 wall seconds**, or **15.802 seconds per gain** if all replay time is charged to the eight gains. The underlying measurements come from the same 50 exposed test tasks with supplied witnesses and 50 matched intact controls. [Study 24 results](../24_native_verina_omissions_start_30Dec2026/results.md) · [Study 26 results](../26_shared_import_native_replay_start_30Dec2026/results.md)

## Paired outcomes

A certificate requires a clean replay proving the retained contract and an independent in-domain violation of the omitted requirement. The fixed-panel difference, Study 26 minus Study 24, was **+8/50 certificates** (+16 percentage points). All 32 first-pass certificates were retained. Ten tasks remained misses.

| First-pass status on the 50 omission cases | Replay certified | Replay missed | Probe comparison |
|---|---:|---:|---|
| Certificate | 32 | 0 | Source-identical on both proof sides |
| Timeout | 7 | 1 | Source-identical on both proof sides |
| Extraction failure | 1 | 0 | No comparable first-pass probe. The replay converted two decimal fields. |
| Missing supplied proof | 0 | 8 | Source-identical on both proof sides |
| Failed proof obligation | 0 | 1 | Source-identical on both proof sides |
| **Total** | **40** | **10** | **49 identical, 0 observed hash changes, 1 incomparable** |

The remaining first-pass timeout turned into a compiler error during replay. The other failed proof obligation had an independently established disagreement without a proof of violation. An intact flag requires incompatible proofs in this harness. The **0/50** flags in each run check consistency. Intact abstentions fell from **12/50 to 4/50**, with eight changing to a proved rejection of the candidate and 38 earlier rejections preserved. These are distinct from omission misses. [Saved decisions and compiler receipts, Study 24](../24_native_verina_omissions_start_30Dec2026/results/) · [Saved decisions and compiler receipts, Study 26](../26_shared_import_native_replay_start_30Dec2026/results/)

## Elapsed time and verifier work

Both studies used Lean 4.18.0 on local central processing units with the same pinned Mathlib build. Study 24 used three concurrent workers, each running single-thread Lean processes. Study 26 used eight serial, single-thread import-group invocations. There was no model, judge, or new inference. The full-wall estimand uses the saved run clocks. The per-task estimand is elapsed verifier work in the relevant timer scope. The two studies' per-task timer scopes differ.

| Measured scope on the same exposed test panel | Probe seconds | Clean-replay attempt seconds | Total seconds |
|---|---:|---:|---:|
| Study 24 all 50, summed process wall time across workers | 2,425.573 | 1,191.881 | 3,617.454 worker-s |
| Study 24 eight eventual gains, summed process wall time | 1,172.346 | 156.921 | 1,329.267 worker-s |
| Study 26 all 50, summed per-task time inside groups | 24.397 | 56.361 | 80.758 s |
| Study 26 eight gains, summed per-task time inside groups | 9.416 | 39.917 | 49.333 s |
| Study 26 seven recovered timeouts, inside groups | 7.249 | 29.991 | 37.240 s |
| Study 26 one recovered extraction failure, inside groups | 2.167 | 9.926 | 12.093 s |

Study 24 spent **1,354.672 worker-seconds** on 15 timeouts across eight tasks, including **1,174.371 worker-seconds** on 13 attempts on the seven eventual timeout recoveries. These sums include process startup and timeout handling. Subprocess completion is right-censored at the nominal **90-second** limit. The record identifies the time spent, with no completion time or proof inferred beyond the cutoff. The extraction failure launched no first-pass prover process and its parsing time is unmeasured. The first pass took **1,228.095 wall seconds**. Summing concurrent process times gives **3,617.454 worker-seconds** of occupied process time, leaving **66.831 worker-seconds** of nominal capacity for all unmeasured work and idle time across the three workers.

Study 26 spent **124.962 wall seconds** in its eight serial groups. Subtracting internal task time leaves **44.204 seconds** of group residual (rounding band **43.997–44.411**). The remaining **1.452 seconds** outside groups (rounding band **1.443–1.461**) include controls and harness work. Group residual includes import and startup work, receipt writing, and other uninstrumented time. The timers do not isolate those components. Zero of the eight groups timed out.

Group sizes, elapsed capacity and per-task receipt presence identify every import assignment under the saved harness's common-header and serial-order assumptions. All eight gains fell in Mathlib. The first gained proof finished internally **108.088–114.353 seconds** after replay start. The last finished internally **120.150–126.415 seconds** after start. The verifier had both sides and made all eight results available by **124.954–126.415 seconds** after start, or **1,362.695–1,364.157 seconds** from Study 24 start. Exact internal completion and availability timestamps were unrecorded.

Charging the eight gains for their own measured work and anywhere from none to all of the unassigned run time gives **49.301–95.157 seconds** of attributable elapsed time, including receipt rounding. Restricting shared batch charges to the cohort that processed the gains narrows that band to **49.301–92.959 seconds**. These are allocation bounds on the run that happened. A separate run targeting eight cases would have different setup, scheduling and task interactions. Its time is unmeasured. [Run metadata, Study 24](../24_native_verina_omissions_start_30Dec2026/results/run.json) · [Run metadata, Study 26](../26_shared_import_native_replay_start_30Dec2026/results/run.json) · [Computed timing and 50 paired rows](results.json)

## Certificates at fixed wall-clock budgets

Each cell shows certificate count out of the same 50 exposed omission cases and certificates per budget minute in parentheses. A band counts decisions that must or could have been available by the deadline. Rates divide by the full fixed budget, including any unused time after a run ends. The historical sequence retains certificates once available and uses the latest available intact decision per pair.

| Budget | Study 24 from its start | Study 26 from its start | Historical sequence from Study 24 start |
|---:|---:|---:|---:|
| 1 min | 0–11 (0–11.00) | 30 (30.00) | 0–11 (0–11.00) |
| 2 min | 0–13 (0–6.50) | 30 (15.00) | 0–13 (0–6.50) |
| 3 min | 11–14 (3.67–4.67) | 40 (13.33) | 11–14 (3.67–4.67) |
| 5 min | 13–17 (2.60–3.40) | 40 (8.00) | 13–17 (2.60–3.40) |
| 10 min | 18–25 (1.80–2.50) | 40 (4.00) | 18–25 (1.80–2.50) |
| 20 min | 32 (1.60) | 40 (2.00) | 32 (1.60) |
| 21 min | 32 (1.52) | 40 (1.90) | 32 (1.52) |
| 22 min | 32 (1.45) | 40 (1.82) | 32 (1.45) |
| 23 min | 32 (1.39) | 40 (1.74) | 40 (1.74) |

Study 26 had **0 flags, 3 abstentions and 11 pending intact decisions out of 50** at one and two minutes. At three minutes it had **0 flags, 4 abstentions and 0 pending**. The [machine-readable budget table](results.json) gives flags, abstentions and pending decisions at every deadline on all three clocks, including the original looser first-pass bounds. For example, at 20 historical minutes the tighter bounds put abstentions at **10–12/50** and pending decisions at **0–5/50**. A pending decision contributes to neither the flags nor the abstentions.

Over whole measured runs, Study 24 yielded **1.563 certificates per minute** and Study 26 yielded **18.985**, including **3.797 new-to-the-pair certificates per replay minute**. The replay started **9.647 seconds** after the first measured run ended. The combined sequence yielded **1.772 distinct certificates per measured minute** excluding that gap, and **1.759 per elapsed minute** including it. The 40 certificates on the combined sequence are counted once per task.

## What the receipts identify

The bands are deterministic partial-identification bounds on one observed run per configuration. There is no sampling confidence interval or significance test. The original Study 24 bound uses recorded work lengths and first-in, first-out dispatch with three workers. The tighter sensitivity bound uses the full **67.016 worker-second** conservative slack allowance to bound task finalization. Before a task dispatches, only earlier tasks can use credited process time. After dispatch, its worker's elapsed time contains its own credited process work and at most the unspent slack. The reconstruction therefore needs neither observed per-task starts nor simulated service times. For Study 26, preceding and following group durations bound group endpoints, and receipt ordering and counts bound the task's final proof. A one-millisecond allowance per recorded interval covers rounding. Wall clock and monotonic run timestamps are assumed aligned across the two runs when reporting their gap.

Exact phase timestamps, pure import costs, worker idle time, parsing and formatting time, shared setup attribution, and machine load are unavailable from the run metadata and drivers of Studies 24 and 26. There is no counterfactual timing trace at matched parser, concurrency and timeout settings. The proof-enriched selection, related functions, proof reuse, different harness and deadline, and the one parser repair prevent interpreting the differences as a causal estimate or as performance on new tasks. [First-pass driver](../24_native_verina_omissions_start_30Dec2026/scripts/run.py) · [Batch driver](../26_shared_import_native_replay_start_30Dec2026/scripts/Batch.lean) · [Replay orchestration](../26_shared_import_native_replay_start_30Dec2026/scripts/replay.py)

**Study 29 remains NOT_ESTABLISHED.** The exposed 40/50 replay is ineligible for the fresh panel. Its existing gate requires 50 independently established nonredundant omissions, 50 matched intact controls, documented family eligibility and independent verification receipts. The decision remains at least 40 discoveries, zero intact flags and at most five intact abstentions. [Frozen Study 29 protocol](../29_blinded_proposer_start_31Dec2026/PROTOCOL.md)

## Implementation verification

**22/22 deterministic tests passed** with Python 3.11.6 on local CPU. Eighteen synthetic tests cover receipt joins, source comparison, censored attempts, bounds on concurrent and serial work, assignment capacity, and decisions at deadlines. Four integration tests check the saved historical decision and timing totals, the fixed budgets, and exact reproduction of the aggregate and all 50 anonymized rows. These counts concern the implementation. [Tests](test_analyze.py)
