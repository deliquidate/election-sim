import numpy as np


def pct_to_shift(pct, source, election_results):
    return int(np.ceil(election_results[source] * pct / 100))


def detect_tipping_point(results, threshold=0.5):
    irv_rates = results['irv_green_win'].values
    pcts = results['pct'].values

    above = irv_rates >= threshold
    if not above.any():
        return None
    if above[0]:
        return 0.0

    for i in range(len(above) - 1):
        if above[i]:
            return float(pcts[i])
        if above[i + 1]:
            lo, hi = pcts[i], pcts[i + 1]
            rlo, rhi = irv_rates[i], irv_rates[i + 1]
            t = (threshold - rlo) / (rhi - rlo)
            return float(lo + t * (hi - lo))

    return None


def wilson_ci(successes, trials, z=1.96):
    if trials == 0:
        return (0.0, 0.0)
    p = successes / trials
    denom = 1 + z**2 / trials
    centre = (p + z**2 / (2 * trials)) / denom
    margin = z * np.sqrt((p * (1 - p) + z**2 / (4 * trials)) / trials) / denom
    return (centre - margin, centre + margin)
