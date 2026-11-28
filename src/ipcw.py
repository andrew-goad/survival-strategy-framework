"""Training-fold inverse-probability-of-censoring weights under event-before-censor ties."""
import numpy as np
from sklearn.metrics import roc_auc_score


class CensoringCurve:
    def __init__(self, times, events):
        self.times, index, exits = np.unique(times, return_inverse=True, return_counts=True)
        failures = np.bincount(index, weights=np.asarray(events, dtype=float))
        # A same-time failure leaves risk before a censor can occur.
        exposed_to_censoring = np.cumsum(exits[::-1])[::-1] - failures
        censor_fraction = np.divide(exits - failures, exposed_to_censoring, out=np.zeros_like(failures),
                                    where=exposed_to_censoring > 0)
        self.survival = np.r_[1.0, np.cumprod(1.0 - censor_fraction)]

    def at_failures(self, times):
        """G(T−): surviving censoring just before each observed failure."""
        return self.survival[np.searchsorted(self.times, times, side="left")]

    def through(self, horizon):
        """G(h): surviving censoring through the evaluation horizon."""
        return float(self.survival[np.searchsorted(self.times, horizon, side="right")])

    def horizon_weights(self, times, events, horizon):
        cases = events & (times <= horizon)
        controls = times > horizon
        if not controls.any() or self.times[-1] <= horizon:
            raise ValueError("Training and held-out subjects must have follow-up strictly beyond the chosen horizon.")
        g_horizon = self.through(horizon)
        g_event = self.at_failures(times[cases])
        if g_horizon <= 0 or np.any(g_event <= 0):
            raise ValueError("Training censoring support is zero at a required evaluation time.")
        weights = np.zeros(len(times))
        weights[cases] = 1.0 / g_event
        weights[controls] = 1.0 / g_horizon
        return cases, controls, weights, g_horizon


def horizon_auc(forecast, cases, controls, weight):
    """Weighted case–control comparisons, using risk of event as the ranking score."""
    if not cases.any() or not controls.any():
        return None
    observed = cases | controls
    return float(roc_auc_score(cases[observed], 1.0 - forecast[observed], sample_weight=weight[observed]))


def uno_concordance(times, events, risk, censor, tau):
    """Truncated Uno C, with G(T−)² for ordered pairs and half credit for tied risks.

    The earlier member must fail strictly before tau. A subject censored at that same
    time is comparable under event-first ordering. Two tied failures are incomparable.
    """
    numerator = denominator = 0.0
    for t in np.unique(times[events & (times < tau)]):
        failed = events & (times == t)
        comparable = (times > t) | ((times == t) & ~events)
        other = np.sort(risk[comparable])
        if not len(other):
            continue
        g = censor.at_failures(t)
        if g <= 0:
            raise ValueError("Censoring support is zero for a required concordance pair.")
        w = 1.0 / g**2
        # Preserve the preceding published comparison's 1e-8 risk-tie tolerance.
        below = np.searchsorted(other, risk[failed] - 1e-8, side="left")
        through = np.searchsorted(other, risk[failed] + 1e-8, side="right")
        numerator += w * (below + 0.5 * (through - below)).sum()
        denominator += w * failed.sum() * len(other)
    if denominator == 0:
        raise ValueError("No comparable failure pairs before the concordance cutoff.")
    return float(numerator / denominator)
