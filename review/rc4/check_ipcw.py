"""Exercise both scorers on a hand fixture and independently recalculate the exported scores.

Run with the model environment. For example:
  python review/rc4/check_ipcw.py --devices labs/your_question/example-results
  python review/rc4/check_ipcw.py --native runs/retention
  python review/rc4/check_ipcw.py --archived outputs --retention labs/retention/reference-result.json
"""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
import json
import sys
from math import isclose
from pathlib import Path

import numpy as np
import pandas as pd


def check(actual, expected):
    if not isclose(float(actual), float(expected), abs_tol=1e-9, rel_tol=0):
        raise ValueError(f"Measured {actual}, expected {expected}")


def censor_probabilities(t, e):
    failures = Counter(t[e])
    censored = Counter(t[~e])
    grid = sorted(failures.keys() | censored.keys())
    tail = [1.0]
    n = len(t)
    for when in grid:
        n -= failures[when]
        tail.append(tail[-1] * (1 - censored[when]/n if n else 1))
        n -= censored[when]
    return (lambda when: tail[bisect_left(grid, when)],
            lambda when: tail[bisect_right(grid, when)])


def weights(t, e, h, before, through):
    case = (t <= h) & e
    control = t > h
    w = np.array([1/before(x) if c else 1/through(h) if later else 0
                  for x, c, later in zip(t, case, control)])
    old = w.copy()
    old[case] = [1/through(x) for x in t[case]]
    return case, control, w, old


def metrics(p, case, control, w, tie_tolerance=0):
    # For each case count strictly higher survival forecasts among eligible controls.
    brier = np.mean(w * (control.astype(float) - p)**2)
    if tie_tolerance:
        knots = np.sort(np.unique(p))
        starts = np.r_[True, np.diff(knots) > tie_tolerance]
        p = np.searchsorted(knots[starts], p, side="right")
    ranked = np.sort(p[control])
    lower = np.searchsorted(ranked, p[case], side="left")
    upper = np.searchsorted(ranked, p[case], side="right")
    favorable = len(ranked) - (lower + upper)/2
    auc = np.average(favorable / len(ranked), weights=w[case])
    return float(brier), float(auc)


def check_tied_fixture():
    repo = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(repo/"src"))
    sys.path.insert(0, str(repo/"labs/your_question"))
    from compare_models import horizon_evidence, score
    from sksurv.util import Surv
    from survival_strategy_framework import ipcw_brier_score

    training_t = np.array([2., 2., 2., 2., 5.])
    training_e = np.array([True, True, False, False, True])
    t = np.array([2., 4., 2.])
    e = np.array([True, False, False])
    c, s, w, _, obs = horizon_evidence(Surv.from_arrays(training_e, training_t), t, e, 3)
    np.testing.assert_allclose(w, [1, 3, 0], atol=1e-12)
    result = {}
    for p, expected in [(.50, 1/3), (.75, 1/4)]:
        prob = np.full(3, p)
        native = ipcw_brier_score(t, e, prob, 3, training_durations=training_t, training_events=training_e)
        portable = score(prob, c, s, w, obs)["brier"]
        check(native, expected)
        check(portable, expected)
        result[str(p)] = float(portable)
    return {"case_control_early_censor_weights": w.tolist(), "Brier": result}


def check_devices(folder):
    frame = pd.read_csv(folder/"predictions.csv")
    receipt = json.loads((folder/"result.json").read_text())
    h = receipt["contract"]["horizon"]
    by_model = {r["id"]: [] for r in receipt["models"]}
    changed = 0
    for fold, test in frame.groupby("fold"):
        train = frame[frame.fold != fold]
        before, through = censor_probabilities(train.duration.to_numpy(), train.event.to_numpy(bool))
        case, control, w, old = weights(test.duration.to_numpy(), test.event.to_numpy(bool), h, before, through)
        np.testing.assert_allclose(test.ipcw_weight, w, atol=1e-10, rtol=0)
        changed += int(sum(abs(w-old)>1e-10))
        for model in by_model:
            p = test["event_free_" + model].to_numpy()
            by_model[model].append(metrics(p, case, control, w))
    means = {model: np.mean(rows, axis=0).tolist() for model, rows in by_model.items()}
    for row in receipt["models"]:
        np.testing.assert_allclose(means[row["id"]], [row["brier"], row["dynamic_auc"]], atol=1e-9, rtol=0)
    return {"subjects": len(frame), "changed_weights": changed, "Brier_and_AUC": means}


def check_native(folder):
    files = list(folder.rglob("cross_validated_predictions.csv"))
    if len(files) != 1:
        raise ValueError("The native directory must contain exactly one completed run.")
    predictions = pd.read_csv(files[0])
    calibration = pd.read_csv(files[0].parent/"calibration_metrics.csv")
    result = {}
    for _, row in calibration.iterrows():
        h = int(row.Horizon)
        if not row.Horizon_Supported:
            assert pd.isna(row.IPCW_Brier_Score)
            result[h] = {"supported": False, "at_risk": int(row.At_Risk_At_Horizon)}
            continue
        values, prior = [], []
        changed = 0
        for fold, test in predictions.groupby("CV_Fold"):
            train = predictions[predictions.CV_Fold != fold]
            before, through = censor_probabilities(train.months_observed.to_numpy(), train.attrition_event.to_numpy(bool))
            _, control, w, old = weights(test.months_observed.to_numpy(), test.attrition_event.to_numpy(bool), h, before, through)
            loss = (control.astype(float) - test[f"OOF_Survival_At_{h}"].to_numpy())**2
            values.extend(w*loss)
            prior.extend(old*loss)
            changed += int(sum(abs(w-old)>1e-10))
        check(np.mean(values), row.IPCW_Brier_Score)
        result[h] = {"supported": True, "changed_weights": changed, "RC3_on_same_predictions": float(np.mean(prior)),
                     "corrected_Brier": float(np.mean(values))}
    return result


def check_retention(archive, receipt_file):
    frame = pd.read_csv(archive/"cross_validated_predictions.csv")
    receipt = json.loads(receipt_file.read_text())
    expected = next(m for m in receipt["models"] if m["id"] == "cox")
    all_scores = {h: [] for h in [6, 12, 18]}
    selected_capture = total_capture = 0.0
    for fold, test in frame.groupby("CV_Fold"):
        train = frame[frame.CV_Fold != fold]
        before, through = censor_probabilities(train.months_observed.to_numpy(), train.attrition_event.to_numpy(bool))
        for h in all_scores:
            c, s, w, _ = weights(test.months_observed.to_numpy(), test.attrition_event.to_numpy(bool), h, before, through)
            pred = test[f"OOF_Survival_At_{h}"].to_numpy()
            all_scores[h].append(metrics(pred, c, s, w, tie_tolerance=1e-8))
            if h == 12:
                order = np.lexsort((test.customer_id.to_numpy(), np.round(pred,12)))
                first = order[:receipt["capacity"]["selected_per_fold"]]
                selected_capture += w[first][c[first]].sum()
                total_capture += w[c].sum()
    means = {h: np.mean(rows, axis=0).tolist() for h,rows in all_scores.items()}
    for row in expected["by_horizon"]:
        for a,b in zip(means[row["month"]], [row["brier"],row["dynamic_auc"]]):
            check(a,b)
    check(selected_capture/total_capture, expected["event_capture_25pct"])
    return {"archived_Cox_Brier_and_AUC": means, "top_quarter_event_capture": selected_capture/total_capture}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--devices", type=Path)
    args.add_argument("--native", type=Path)
    args.add_argument("--archived", type=Path)
    args.add_argument("--retention", type=Path)
    options = args.parse_args()
    if not any(vars(options).values()):
        root = Path(__file__).resolve().parents[2]
        options.devices = root/"labs/your_question/example-results"
        options.archived = root/"outputs"
        options.retention = root/"labs/retention/reference-result.json"
    if bool(options.archived) != bool(options.retention):
        args.error("Specify a device or native run, or supply both the archive and retention receipt.")
    report = {"three_subject_fixture": check_tied_fixture()}
    if options.devices:
        report["devices"] = check_devices(options.devices)
    if options.native:
        report["native"] = check_native(options.native)
    if options.archived:
        report["retention"] = check_retention(options.archived, options.retention)
    print(json.dumps(report, indent=2))
