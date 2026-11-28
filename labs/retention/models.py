"""Holdout-only forecasts and censoring-aware metrics for the frozen July cohort."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, KaplanMeierFitter, WeibullAFTFitter
from lifelines.exceptions import ConvergenceWarning
import warnings
from sklearn.preprocessing import StandardScaler
from sksurv.ensemble import RandomSurvivalForest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from ipcw import CensoringCurve, horizon_auc, uno_concordance

MONTHS = np.arange(6.0, 19.0)
HORIZONS = [6, 12, 18]
SOURCE_PIN = {
    "input_snapshot.csv": "c3752e201853ee91ecab3411d3ae6bae16e751547851f12aa3836a7ec87549b4",
    "cross_validated_predictions.csv": "884614f4a9f00f863b887fe2d767aecc1293db592888b2373c7ae6d186003adc",
    "framework_config.json": "cf3d3e86191c40934649cbe17af4be752b5dc5139c0e662d011ee9fdea5a239d",
}
FOREST = dict(n_estimators=64, max_depth=6, min_samples_leaf=30, max_features="sqrt",
              max_samples=1800, random_state=502, n_jobs=2)


def read_data(folder):
    for name, expected in SOURCE_PIN.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{name} does not match the audited input")
    data = pd.read_csv(folder / "input_snapshot.csv").set_index("customer_id", verify_integrity=True)
    archive = pd.read_csv(folder / "cross_validated_predictions.csv").set_index("customer_id", verify_integrity=True)
    if not data.index.sort_values().equals(archive.index.sort_values()):
        raise ValueError("Archived fold membership does not cover the snapshot")
    archive = archive.loc[data.index]
    for col in ["months_observed", "attrition_event"]:
        np.testing.assert_array_equal(data[col], archive[col])
    config = json.loads((folder / "framework_config.json").read_text())
    return data, archive, config


def fit_cox(train, test, columns, penalty):
    scale = StandardScaler().fit(train[columns])
    train_x = pd.DataFrame(scale.transform(train[columns]), columns=columns, index=train.index)
    test_x = pd.DataFrame(scale.transform(test[columns]), columns=columns, index=test.index)
    model = CoxPHFitter(penalizer=penalty, l1_ratio=0.0)
    model.fit(train_x.join(train[["months_observed", "attrition_event"]]), "months_observed", "attrition_event")
    return model.predict_survival_function(test_x, times=MONTHS).to_numpy().T


def fit_rsf(train, test, columns, y_train):
    rsf = RandomSurvivalForest(**FOREST).fit(train[columns].to_numpy(), y_train)
    k = np.searchsorted(rsf.unique_times_, MONTHS, side="right") - 1
    if k.min() < 0:
        raise ValueError("Earliest training observation exceeds the evaluation grid")
    result = []
    for start in range(0, len(test), 48):
        x = test[columns].iloc[start:start + 48].to_numpy()
        curves = rsf.predict_survival_function(x, return_array=True)
        result.append(curves[:, k])
    return np.vstack(result)


def fixed_lab_auc(forecast, cases, controls, weights):
    # The archived comparison groups adjacent sorted risks within 1e-8. This
    # also keeps numerical noise in nominally tied tree predictions from
    # deciding a case/control pair.
    order = np.argsort(forecast)
    groups = np.empty(len(order), dtype=int)
    groups[order] = np.cumsum(np.r_[False, np.diff(forecast[order]) > 1e-8])
    return horizon_auc(groups, cases, controls, weights)


def evaluate(y_train, test, predictions, fold, name):
    times = test.months_observed.to_numpy()
    events = test.attrition_event.to_numpy().astype(bool)
    assert np.all((predictions >= 0) & (predictions <= 1)) and np.all(np.diff(predictions, axis=1) <= 1e-12)
    censor = CensoringCurve(y_train["time"], y_train["event"])
    km = KaplanMeierFitter().fit(times, events)
    row = {"fold": fold, "model": name, "n_test": len(test), "events_test": int(events.sum()),
           "Uno_C_through_18": uno_concordance(times, events, 1.0 - predictions[:, -1], censor, tau=18.0)}
    brier = []
    losses = None
    for j, month in enumerate(MONTHS):
        horizon = int(month)
        p = predictions[:, j]
        cases, controls, weights, _ = censor.horizon_weights(times, events, horizon)
        weighted_losses = weights * (controls.astype(float) - p)**2
        value = float(weighted_losses.mean())
        brier.append(value)
        if horizon in HORIZONS:
            row.update({f"IPCW_Brier_{horizon}": value, f"dynamic_AUC_{horizon}": fixed_lab_auc(p, cases, controls, weights),
                        f"calibration_pred_minus_KM_{horizon}": float(p.mean() - km.predict(horizon)),
                        f"at_risk_{horizon}": int((times >= horizon).sum())})
        if horizon == 12:
            losses = weighted_losses
    row["IBS_6_to_18_monthly"] = float(np.trapezoid(brier, MONTHS) / (MONTHS[-1] - MONTHS[0]))
    return row, losses


def fit_aft(train, test, columns):
    """A common Weibull shape makes each scale covariate an event-time ratio."""
    scale = StandardScaler().fit(train[columns])
    features = pd.DataFrame(scale.transform(train[columns]), columns=columns, index=train.index)
    new_features = pd.DataFrame(scale.transform(test[columns]), columns=columns, index=test.index)
    model = WeibullAFTFitter(penalizer=.001, l1_ratio=0, model_ancillary=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model.fit(features.join(train[["months_observed", "attrition_event"]]), "months_observed", "attrition_event")
    conv = [str(w.message) for w in caught if issubclass(w.category, ConvergenceWarning)]
    if conv or not np.isfinite(model.log_likelihood_):
        raise ArithmeticError(f"AFT solver failed to converge: {conv}")
    beta = model.params_.loc["lambda_"]
    raw_beta = beta.reindex(columns) / scale.scale_
    examples = ["auto_renew_flag", "service_incidents_90d"]
    result = {"weibull_shape": float(np.exp(model.params_.loc[("rho_", "Intercept")])),
              "convergence_warning_count": len(conv), "log_likelihood": float(model.log_likelihood_),
              "time_ratios_per_one_raw_unit": {k: float(np.exp(raw_beta[k])) for k in examples}}
    return model.predict_survival_function(new_features, times=MONTHS).to_numpy().T, result
