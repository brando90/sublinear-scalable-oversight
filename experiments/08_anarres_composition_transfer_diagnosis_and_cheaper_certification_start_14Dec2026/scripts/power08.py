"""Prospective sample sizes only. No new trajectories or prompt samples."""
from math import isfinite
from statistics import stdev

from scipy.stats import binom, ncf, t

BUDGETS = (8_000_000, 16_000_000, 24_000_000)
ALPHA, POWER = 0.05 / len(BUDGETS), 0.80
ARMS = {"UNIFORM_minus_HL": 2, "UNIFORM_minus_pure_average": 5}


def paired_power(n, effect, sd):
    """Two tails under a normal matched-block difference with unknown variance."""
    cutoff = t.isf(ALPHA / 2, n - 1)
    # Squaring the noncentral t gives noncentral F(1, n-1). This avoids
    # numerical failures of the far negative t tail at larger effects.
    result = float(ncf.sf(cutoff ** 2, 1, n - 1, n * (effect / sd) ** 2))
    if not 0 <= result <= 1:
        raise ArithmeticError("invalid paired power")
    return result


def blocks(effect, sd):
    if not (isfinite(sd) and sd > 0 and isfinite(effect) and effect > 0):
        raise ValueError("expected positive finite effect and SD")
    lo, hi = 1, 2
    while paired_power(hi, effect, sd) < POWER:
        lo, hi = hi, 2 * hi
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if paired_power(mid, effect, sd) >= POWER:
            hi = mid
        else:
            lo = mid
    return hi


def ranking():
    """Search every n because discreteness makes binomial power nonmonotone."""
    for n in range(1, 1001):
        wins = int(binom.isf(ALPHA, n, 0.50)) + 1
        power = float(binom.sf(wins - 1, n, 0.75))
        if power >= POWER:
            return dict(independent_pairs=n, minimum_wins=wins, null_win_rate=0.50,
                        alternative_win_rate=0.75, size=float(binom.sf(wins - 1, n, 0.50)),
                        power=power, trajectories=2 * n, tokens=2 * n * BUDGETS[-1])
    raise ValueError("ranking design exceeds search grid")


def plan(audit):
    """Return budget-ordered vectors and cost for one common set of fresh blocks."""
    rows = audit["paired_comparisons"]
    contrasts = {(r["contrast"], r["budget"]): r["seed_estimates_pp"] for r in rows}
    expected = {(c, b) for c in ARMS for b in BUDGETS}
    if len(rows) != len(expected) or set(contrasts) != expected:
        raise ValueError("missing, duplicate or unexpected paired contrast")
    if any(len(x) != 2 for x in contrasts.values()):
        raise ValueError("expected exactly two seed differences per contrast")

    plans = {}
    for contrast, arms in ARMS.items():
        pilot = [stdev(contrasts[contrast, b]) for b in BUDGETS]
        cases = []
        for source, sds in [("two_seeds", pilot), ("fixed_2", [2] * 3), ("fixed_4", [4] * 3)]:
            for effect in (1, 2, 4):
                ns = [blocks(effect, sd) for sd in sds]
                actual = [round(paired_power(n, effect, sd), 8) for n, sd in zip(ns, sds)]
                trajectories = arms * max(ns)
                cases.append(dict(sd_source=source, effect_pp=effect, blocks=ns, power=actual,
                                  trajectories=trajectories, tokens=trajectories * BUDGETS[-1]))
        plans[contrast] = dict(arms_per_block=arms, two_seed_sample_sd_pp=pilot, cases=cases)

    return dict(budget_tokens=BUDGETS, alpha_per_budget=ALPHA, marginal_power_target=POWER,
                matched_t=plans, ranking=ranking(), assumptions=[
                    "Separate test families. Bonferroni across budgets within each family.",
                    "Blocks and power follow budget order. Costs run the largest required cohort "
                    "through all checkpoints and exclude screening and evaluation.",
                    "Paired tests assume independent normal block differences. The two-seed SD "
                    "has one degree of freedom and cannot establish variance across mixtures.",
                    "Ranking uses one run per arm in each independent new composition pair. "
                    "Freeze the predictor first and count ties as losses. This targets realized "
                    "pair wins, not latent mean rankings or five-way selection.",
                    "Power is marginal per budget. No joint power or success guarantee."
                ])
