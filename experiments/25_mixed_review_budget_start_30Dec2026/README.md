# Review costs with two kinds of access · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/25_mixed_review_budget_start_30Dec2026/README.md>

**TLDR:** Can a reviewer reduce the maximum cost by varying how many files receive manual inspection? Study 25 compares exact mixed and fixed budgets.

As of 12-30-2026 the [protocol](PROTOCOL.md), [results](results.md) and [checkpoint](CKPT_mixed.md) are live dependencies of the manuscript and report.

On 12-30-2026, all 300 certificates passed. See [exact budgets and their assumptions](results.md). From this directory run the following commands to verify the committed certificates, regenerate them and check the Lean library.

~~~sh
python3 scripts/verify_numbers.py
python3 -m pytest -q scripts/test_mixed_review.py
python3 scripts/budget.py
python3 scripts/verify_numbers.py
(cd ../../lean && lake build)
python3 ../../paper_latex_and_notes/exp17_integration_27Dec2026/check_theorems_17.py
~~~

The search uses SciPy linear programming to propose weights. Different solvers may give different valid mixtures for a given optimum. The verifier checks all constraints using fractions.

[Read the worked example](RESULTS_inspection_lottery.md)
