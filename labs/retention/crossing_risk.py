"""One fixed, independently generated stress design with crossing hazards.

The CLI in run_retention_lab.py invokes this lesson.
"""

import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter
from sksurv.util import Surv

from models import MONTHS, FOREST, evaluate, fit_cox, fit_rsf

FEATURES = ["onboarding_completion", "service_incidents", "high_initial_friction"]
SWITCH = 6.0
# The threshold group has early friction but lower subsequent risk. Group 0 has delayed risk.
# The early/late break was fixed before viewing the independent cohort.
RATES = np.array([[.022, .115], [.15, .012]])


def cohort(n, seed):
    rng = np.random.default_rng(seed)
    onboarding = rng.uniform(size=n)
    incidents = rng.poisson(lam=2, size=n)
    group = ((onboarding < .55) & (incidents >= 2)).astype(int)
    hazard_units = rng.exponential(size=n)
    early = hazard_units <= SWITCH * RATES[group, 0]
    event = np.where(early, hazard_units / RATES[group, 0],
                     SWITCH + (hazard_units - SWITCH * RATES[group, 0]) / RATES[group, 1])
    censor = rng.uniform(8, 24, size=n)
    return pd.DataFrame({"onboarding_completion": onboarding, "service_incidents": incidents,
                         "high_initial_friction": group, "months_observed": np.minimum(event, censor),
                         "attrition_event": event <= censor})


def fit_two_phase(train, test):
    """Estimate rates as events / observed person-time in each prespecified group/phase."""
    rate = np.empty((2, 2))
    for group in [0, 1]:
        cohort = train[train.high_initial_friction == group]
        t = cohort.months_observed.to_numpy()
        d = cohort.attrition_event.to_numpy()
        rate[group, 0] = (d & (t <= SWITCH)).sum() / np.minimum(t, SWITCH).sum()
        rate[group, 1] = (d & (t > SWITCH)).sum() / np.maximum(t - SWITCH, 0).sum()
    assigned = rate[test.high_initial_friction.to_numpy()]
    return np.exp(-assigned[:, :1] * np.minimum(MONTHS, SWITCH) - assigned[:, 1:] * np.maximum(MONTHS - SWITCH, 0)), rate


def run_stress_test():
    train = cohort(6000, 8291)
    test = cohort(2000, 11404)
    truth = Surv.from_arrays(train.attrition_event, train.months_observed)
    km = KaplanMeierFitter().fit(train.months_observed, train.attrition_event)
    piecewise, estimated = fit_two_phase(train, test)
    models = {"KM": np.tile(km.predict(MONTHS).to_numpy(), (len(test), 1)),
              "Cox_published_penalty": fit_cox(train, test, FEATURES, .1),
              "Cox_low_shrinkage": fit_cox(train, test, FEATURES, .001),
              "random_survival_forest": fit_rsf(train, test, FEATURES, truth),
              "two_phase_exponential": piecewise}
    scores = {}
    group_means = {}
    for name, prediction in models.items():
        score, _ = evaluate(truth, test, prediction, 1, name)
        scores[name] = score
        group_means[name] = {str(g): dict(zip(["6", "12", "18"], prediction[test.high_initial_friction == g][:, [0, 6, 12]].mean(axis=0).tolist())) for g in [0, 1]}
    summary = {"design": "Independent constructed threshold x phase stress test, not the published input.",
               "train_seed": 8291, "test_seed": 11404, "train_n": len(train), "test_n": len(test),
               "train_events": int(train.attrition_event.sum()), "test_events": int(test.attrition_event.sum()),
               "test_high_initial_friction_n": int(test.high_initial_friction.sum()),
               "features": FEATURES, "forest": FOREST, "switch_month": SWITCH, "true_rates": RATES.tolist(),
               "two_phase_estimated_rates": estimated.tolist(), "test_group_mean_predictions": group_means, "test_results": scores}
    return summary
