"""Compare fixed survival models on the same subjects at one decision horizon."""
import argparse
import csv
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys
import tempfile
import warnings

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, KaplanMeierFitter, WeibullAFTFitter
from lifelines.exceptions import ConvergenceError, ConvergenceWarning
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler
from sksurv.ensemble import RandomSurvivalForest
from sksurv.util import Surv

SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))
from ipcw import CensoringCurve, horizon_auc

from render_comparison import write_report
from run_question import check_predictors, read_cohort, read_contract

SEED = 42
FOLDS = 5
MODELS = {"km": "Kaplan–Meier", "cox": "Penalized Cox", "aft": "Weibull AFT",
          "forest": "Random survival forest"}
FOREST = dict(n_estimators=64, max_depth=6, min_samples_leaf=5, max_features="sqrt",
              random_state=SEED, n_jobs=1)
COX_PENALTY = 0.10
AFT_PENALTY = 0.001


def horizon_evidence(train_y, times, event, horizon):
    """Estimate censoring probabilities strictly from training; events win ties with censoring."""
    censor = CensoringCurve(train_y["time"], train_y["event"])
    cases, controls, weight, gh = censor.horizon_weights(times, event, horizon)
    observed = float(KaplanMeierFitter().fit(times, event).predict(horizon))
    return cases, controls, weight, gh, observed


def fit_probabilities(x_train, x_test, train_y, horizon, feature_names):
    """One train/test split. All models estimate P(T > horizon) for every held-out row."""
    if np.unique(train_y["time"][train_y["event"]]).size < 2:
        raise ValueError("The training fold needs observed events at two or more distinct times.")
    constant = np.ptp(x_train, axis=0) == 0
    if np.any(constant):
        columns = [name for name, flag in zip(feature_names, constant) if flag]
        raise ValueError(f"Unvarying training-fold predictor(s): {columns}.")
    scale = StandardScaler().fit(x_train)
    # Formula-based AFT fitting otherwise interprets user column names as syntax.
    aliases = [f"x{i}" for i in range(len(feature_names))]
    features = pd.DataFrame(scale.transform(x_train), columns=aliases)
    test = pd.DataFrame(scale.transform(x_test), columns=aliases)
    train = features.assign(elapsed=train_y["time"], occurred=train_y["event"])
    km = KaplanMeierFitter().fit(train_y["time"], train_y["event"])
    forecasts = {"km": np.full(len(test), float(km.predict(horizon)))}

    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        cox = CoxPHFitter(penalizer=COX_PENALTY).fit(train, "elapsed", "occurred")
        aft = WeibullAFTFitter(penalizer=AFT_PENALTY).fit(train, "elapsed", "occurred")
        if not np.isfinite([cox.log_likelihood_, aft.log_likelihood_]).all():
            raise ValueError("Parametric model fit has a nonfinite likelihood.")
        # Cox's baseline cumulative hazard is a step function; evaluate the latest observed
        # value at or before the requested horizon instead of interpolating future jumps.
        baseline = cox.baseline_cumulative_hazard_.loc[:horizon].iloc[:, 0]
        h0 = 0.0 if baseline.empty else baseline.iloc[-1]
        forecasts["cox"] = np.exp(-h0 * cox.predict_partial_hazard(test).to_numpy())
        forecasts["aft"] = aft.predict_survival_function(test, times=[horizon]).iloc[0].to_numpy()

    forest = RandomSurvivalForest(max_samples=min(len(train), 1800), **FOREST)
    forest.fit(x_train, train_y)
    j = np.searchsorted(forest.unique_times_, horizon, side="right") - 1
    if j < 0:
        forecasts["forest"] = np.ones(len(test))
    else:
        # Bound the number of full survival functions materialized at once.
        forecasts["forest"] = np.concatenate([
            forest.predict_survival_function(x_test[i:i+48], return_array=True)[:, j]
            for i in range(0, len(test), 48)
        ])
    for model, probabilities in forecasts.items():
        if (len(probabilities) != len(test) or not np.all(np.isfinite(probabilities)) or
                np.any((probabilities < 0) | (probabilities > 1))):
            raise ValueError(f"Invalid held-out probability from {MODELS[model]}.")
    return forecasts


def score(probabilities, cases, controls, weight, observed):
    # All held-out subjects remain in the Brier denominator, including early censorings.
    brier = np.mean(weight * (controls.astype(float) - probabilities)**2)
    auc = horizon_auc(probabilities, cases, controls, weight)
    predicted = float(probabilities.mean())
    return {"brier": float(brier), "dynamic_auc": auc, "mean_predicted_event_free": predicted,
            "observed_event_free": observed, "calibration_gap": predicted-observed}


def compare(rows, question):
    id_col, duration_col, event_col = (question[key] for key in ("id_col", "duration_col", "event_col"))
    frame = pd.DataFrame.from_records(rows).sort_values(id_col).reset_index(drop=True)
    if len(frame) < FOLDS:
        raise ValueError(f"At least {FOLDS} unique subjects are required for {FOLDS} folds.")
    check_predictors(frame, question)
    features = question["predictors"]
    x = frame[features].to_numpy(dtype=float)
    times = frame[duration_col].to_numpy(dtype=float)
    event = frame[event_col].to_numpy(dtype=bool)
    y = Surv.from_arrays(event, times)
    horizon = question["horizon"]
    assignments = KFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    folds, subject_parts = [], []
    for fold, (train, test) in enumerate(assignments.split(x), start=1):
        try:
            if not event[train].any():
                raise ValueError("Training fold has no observed events.")
            cases, controls, weight, gh, observed = horizon_evidence(y[train], times[test], event[test], horizon)
            forecasts = fit_probabilities(x[train], x[test], y[train], horizon, features)
        except (ArithmeticError, ValueError, ConvergenceError, ConvergenceWarning) as exc:
            raise ValueError(f"Fold {fold}: {exc}") from exc
        fold_models = {key: score(p, cases, controls, weight, observed) for key, p in forecasts.items()}
        folds.append({"fold": fold, "train": len(train), "test": len(test),
                      "train_events": int(event[train].sum()), "test_events": int(event[test].sum()),
                      "test_cases_by_horizon": int(cases.sum()), "test_controls_past_horizon": int(controls.sum()),
                      "test_censored_by_horizon": int((~cases & ~controls).sum()),
                      "train_censor_survival_at_horizon": gh, "models": fold_models})
        records = pd.DataFrame({"subject_id": frame[id_col].iloc[test].to_numpy(), "fold": fold,
                                "duration": times[test], "event": event[test].astype(int), "ipcw_weight": weight})
        for key, p in forecasts.items():
            records[f"event_free_{key}"] = p
        subject_parts.append(records)
    subjects = pd.concat(subject_parts, ignore_index=True).sort_values("subject_id")
    if len(subjects) != len(frame) or not subjects["subject_id"].is_unique:
        raise ValueError("Held-out assignments do not cover each subject exactly once.")

    models = []
    fold_sizes = [row["test"] for row in folds]
    for key, label in MODELS.items():
        summary = {"id": key, "label": label}
        for metric in folds[0]["models"][key]:
            numbers = [row["models"][key][metric] for row in folds]
            summary[metric] = None if any(n is None for n in numbers) else float(np.average(numbers, weights=fold_sizes))
        models.append(summary)
    cohort = {"subjects": len(frame), "events": int(event.sum()), "censored": int((~event).sum()),
              "at_risk_before_horizon": int((times >= horizon).sum())}
    return cohort, models, folds, subjects


def implementation_digests():
    digests = {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in ("compare_models.py", "run_question.py", "render_comparison.py")}
    digests["src/ipcw.py"] = hashlib.sha256((SRC / "ipcw.py").read_bytes()).hexdigest()
    return digests


def run(config_path, data_path, output):
    config_path, data_path, output = map(Path, (config_path, data_path, output))
    output = output.expanduser().resolve()
    if output.exists():
        raise ValueError(f"Choose a new output directory: {output}")
    implementation = implementation_digests()
    config_bytes, csv_bytes = config_path.read_bytes(), data_path.read_bytes()
    question = read_contract(config_bytes)
    rows = read_cohort(csv_bytes, question)
    cohort, models, folds, subjects = compare(rows, question)
    design = {
        "folds": FOLDS, "seed": SEED, "split": "ID-sorted subjects; shuffled KFold. One held-out prediction per subject.",
        "prediction": "P(T > horizon). Cox, AFT and forest use the same declared entry predictors; KM uses training outcomes only.",
        "parameters": {"cox_ridge_penalty": COX_PENALTY, "weibull_ridge_penalty": AFT_PENALTY,
                       "forest": {**FOREST, "max_samples": "min(1800, training fold size)"}},
        "scoring": "Training reverse-KM IPCW. Case: observed event by h, weighted by 1/G(T-). Control: follow-up beyond h, weighted by 1/G(h). "
                   "Early censoring, including at h, contributes zero Brier loss. Divide by all subjects.",
        "summary": "Fold-size-weighted mean of the five held-out scores. Calibration gap is mean predicted "
                   "event-free probability minus held-out Kaplan–Meier. Dynamic AUC requires cases and controls in every fold.",
        "scope": "Independent subjects, one right-censored event, exchangeable random folds and entry-time predictors. "
                 "A temporal, repeated-subject, competing-risk or intervention study requires a different validation design."
    }
    receipt = {"schema_version": 1, "kind": "matched_survival_comparison", "contract": question, "cohort": cohort,
               "design": design, "models": models, "folds": folds, "input_sha256": hashlib.sha256(csv_bytes).hexdigest(),
               "config_sha256": hashlib.sha256(config_bytes).hexdigest(),
               "implementation_sha256": implementation,
               "package_versions": {key: version(key) for key in
                                    ("scikit-survival", "scikit-learn", "lifelines", "numpy", "pandas", "scipy")}}
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".matched-") as workspace:
        stage = Path(workspace) / "result"
        stage.mkdir()
        predictions = stage / "predictions.csv"
        subjects.to_csv(predictions, index=False)
        receipt["predictions_sha256"] = hashlib.sha256(predictions.read_bytes()).hexdigest()
        report = stage / "comparison.html"
        write_report(report, receipt)
        receipt["comparison_html_sha256"] = hashlib.sha256(report.read_bytes()).hexdigest()
        (stage / "result.json").write_text(json.dumps(receipt, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        if implementation != implementation_digests():
            raise ValueError("Source changed during the fit. Rerun against a fixed checkout.")
        if output.exists():
            raise ValueError(f"Another result already occupies {output}.")
        stage.rename(output)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = run(args.config, args.data, args.output)
    except (ValueError, OSError, csv.Error, ArithmeticError) as error:
        parser.exit(1, f"Comparison failed: {error}\n")
    print(json.dumps(report["models"], indent=2))
    print(f"Results: {args.output.resolve()}")
