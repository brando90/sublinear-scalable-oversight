"""Post hoc only. A compatible completion for every possible half-panel of HL."""
import json
from fractions import Fraction as F

from inputs08 import release


def log_lower(ratio):
    """Positive terms through degree 15 in log(r) = 2 atanh((r-1)/(r+1))."""
    release.require(ratio > 1, "requires a positive transformed argument")
    w = (ratio - 1)/(ratio + 1)
    return 2*sum(w**p / p for p in range(1, 16, 2))


def obstruction(base, groups):
    # Use exact decimals from the release, rather than rounded binary floats.
    f = json.loads((base / "results/prospective/14b_final_frozen_forecast.json").read_text(),
                   parse_float=F)
    std = f["standardizers"]
    r = -f["coefficients"][3] / std["log_joint_signal_density"]["sd"]
    h = f["coefficients"][4] / std["signal_coverage"]["sd"]
    release.require(r > 0 and h > 0, "sign drift")
    mass, tokens = groups[release.CELLS.index("HH")].T
    rho = F(int(mass.sum())*10**6, 7*int(tokens.sum()))
    coverage = F(int(mass.sum())**2, 256*int((mass**2).sum()))
    total = int(groups[release.CELLS.index("HL"), :, 0].sum())
    # z is the average normalized mass on ANY 128 retained HL groups.
    limit = min(F(1), F(total, 128*32))
    margins = []
    for k in range(128):
        a, b = limit*k/128, limit*(k+1)/128
        # The other half has mass7=32 and 8 responses of 128 tokens each.
        # Bound coverage by Cauchy on the retained half, increasing up to z=1.
        density_low = 32*10**6*(1+a)/(7*(98304+8*128))
        coverage_high = (1+b)**2 / (2*(1+b*b))
        margins.append(r*log_lower(density_low/rho) + h*(coverage-coverage_high))
    worst = min(margins)
    release.require(worst > F(1, 200), "counterexample not established")
    return dict(post_hoc=True, retained_HL=128, total_HL_mass7=total, z_max=str(limit),
                changed_mass7=32, changed_tokens=1024, bins=len(margins),
                log_degree=15, smallest_bin=margins.index(worst),
                lower_HH_minus_changed_HL=str(worst), verified_above="1/200")
