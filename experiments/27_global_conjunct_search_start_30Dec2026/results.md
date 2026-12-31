# Searching for omissions · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/results.md>

**Status:** RUNNING (started 12-30-2026 22:40 PST)

**Last updated:** 12-30-2026 22:57 PST

| Phase | Status | Evidence |
|---|---|---|
| Design | DONE | [Plan](PREREG.md) |
| Controls | DONE | Isolation, label stripping and [three deletion toys](results/toys.json) passed |
| Lean point checks | DONE | 277/298 proved violations in this import group. [Interim logs](results/lean_point_checkpoint.json.gz). Universal checks pending. |
| Lean universal checks | TIMED OUT | The group of 298 exceeded 300 seconds. [220 interim probe diagnostics](results/unscored_probe_snapshot.json.gz) saved just before timeout. No clean replays for those 298, all count as misses. |
| All point checks | DONE | [350/382 point violations](results/all_point_checkpoint.json.gz). No universal check inferred from a point result. |
| Search | IN PROGRESS | [382 proposals](results/proposals.json) fixed before evaluation on 34 eligible tasks |

**TLDR-end:** [sublinear-scalable-oversight: Wave 4] As of 12-30-2026 22:57 PST, the large universal group timed out. The remaining universal checks are running.
