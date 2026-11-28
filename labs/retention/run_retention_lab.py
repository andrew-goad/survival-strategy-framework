"""Rebuild the synthetic retention exhibit using the original July comparison cohort."""
import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
import platform
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter
from sksurv.util import Surv

from crossing_risk import run_stress_test
from models import CensoringCurve, FOREST, HORIZONS, MONTHS, SOURCE_PIN, evaluate, fit_aft, fit_cox, fit_rsf, read_data

ARCHIVE = "620991e428942b0cc09faaafc111670ad35deca2"
HERE = Path(__file__).resolve().parent
LABELS = {"km": "Kaplan–Meier", "cox": "Published Cox", "aft": "Weibull AFT",
          "forest": "Random survival forest", "cox_light": "Lightly penalized Cox"}
SCENARIO_PIN = {
    "scenario_target_scores.csv": "103eb93dcbf054834cbc25ca23cc2a2efd21e641baafbda9688a6289b4a1d340",
    "scenario_results.csv": "1229d0740f29499333138509e83a31ad8a4da186b73814e84a8c1f29cdb343e1",
    "cox_baseline_cumulative_hazard.csv": "d4196054ad40b317cd23abd1262eb99ec64f90989e3ff8711960542f5673290f",
}


def onboarding_exercise(source, capacity=250):
    """Compare two assignments under one archived full-fit scenario, separately from OOF rankings."""
    for name, expected in SCENARIO_PIN.items():
        if hashlib.sha256((source / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{name} does not match the July scenario archive")
    curve = pd.read_csv(source / "cox_baseline_cumulative_hazard.csv")
    hazard12 = np.interp(12.0, curve["index"], curve["baseline cumulative hazard"])
    name = "Onboarding Completion Improvement"
    registry = pd.read_csv(source / "scenario_results.csv").set_index("Scenario_Name")
    records = pd.read_csv(source / "scenario_target_scores.csv")
    records = records.loc[records.Scenario_Name == name].copy()
    records.set_index("customer_id", verify_integrity=True, inplace=True)
    baseline = np.exp(-hazard12 * records.Baseline_Partial_Hazard)
    proposed = np.exp(-hazard12 * records.Scenario_Partial_Hazard)
    expected = registry.loc[name]
    assert len(records) == int(expected.Target_Cohort_Count)
    np.testing.assert_allclose([baseline.mean(), proposed.mean()],
                               [expected.Baseline_Survival_At_Horizon, expected.Scenario_Survival_At_Horizon], atol=1e-9)
    if not 0 < capacity <= len(records):
        raise ValueError("Capacity must be between one and the eligible customer count")
    ordered = pd.DataFrame({"baseline": baseline, "proposed": proposed, "change": proposed - baseline}).reset_index()
    ranked = {"risk_first": ordered.sort_values(["baseline", "customer_id"]).head(capacity),
              "modeled_change_first": ordered.sort_values(["change", "customer_id"], ascending=[False, True]).head(capacity)}
    by_rule = {}
    for rule, selected in ranked.items():
        row = selected.iloc[0]
        by_rule[rule] = {"mean_modeled_difference_pp": float(100 * selected.change.mean()), "first_id": row.customer_id,
                         "first_baseline_survival": float(row.baseline), "first_scenario_survival": float(row.proposed)}
    return {"scenario": name, "parameter": "Add 0.10 to onboarding completion, capped at 1.0",
            "eligible": len(records), "capacity": capacity,
            "shared_ids": len(set(ranked["risk_first"].customer_id) & set(ranked["modeled_change_first"].customer_id)),
            "rules": by_rule, "scope": "Full-fit July scenario projection, distinct from the held-out model comparison. No observed treatment responses."}


def rank_within_fold(subject, model):
    """Order by predicted survival (ascending) and synthetic ID on reproducibly quantized ties."""
    ranked = subject.reset_index()[["customer_id", "fold", f"survival_{model}"]].copy()
    ranked["sort_survival"] = ranked[f"survival_{model}"].round(12)
    ranked.sort_values(["fold", "sort_survival", "customer_id"], inplace=True)
    ranked["rank"] = ranked.groupby("fold").cumcount() + 1
    return ranked.set_index("customer_id")["rank"].reindex(subject.index)


def calibration_bins(subject, model):
    """Quintiles position each fold's held-out forecasts relative to that fold only."""
    if model == "km":
        groups = pd.Series(1, index=subject.index)
    else:
        groups = 5 - ((subject[f"rank_{model}"] - 1) // 300)
    rows = []
    for group, members in subject.groupby(groups):
        estimate = KaplanMeierFitter().fit(members.time, members.event).predict(12)
        rows.append({"model": model, "bin": int(group), "n": len(members),
                     "at_risk_12": int((members.time >= 12).sum()),
                     "predicted_survival": float(members[f"survival_{model}"].mean()),
                     "observed_survival": float(estimate)})
    return rows


def disagreement_cases(subject):
    cohort_size = 1500
    cases = []
    # The two named pairs are the largest movements across the outreach cutoff in each direction.
    for selected, omitted in [("cox", "forest"), ("forest", "cox")]:
        members = subject[(subject[f"rank_{selected}"] <= 375) & (subject[f"rank_{omitted}"] > 375)].copy()
        members["rank_difference"] = members[f"rank_{omitted}"] - members[f"rank_{selected}"]
        chosen = members.reset_index().sort_values(["rank_difference", "customer_id"], ascending=[False, True]).head(2)
        for _, row in chosen.iterrows():
            cases.append({"id": row.customer_id, "fold": int(row.fold), "cohort_size": cohort_size, "change": f"{selected}_only",
                          "cox_rank": int(row.rank_cox), "forest_rank": int(row.rank_forest),
                          "cox_risk_12": float(1 - row.survival_cox), "forest_risk_12": float(1 - row.survival_forest)})
    return cases


def pair_interval(subject, model, reference, seed):
    rng = np.random.default_rng(seed)
    contrast = subject[f"loss_{model}"] - subject[f"loss_{reference}"]
    simulated = np.zeros(2000)
    for _, group in contrast.groupby(subject.fold):
        simulated += rng.choice(group.to_numpy(), size=(len(simulated), len(group))).sum(axis=1) / len(subject)
    return {"model": model, "reference": reference, "mean_brier12_difference": float(contrast.mean()),
            "conditional_95_percent_interval": np.quantile(simulated, [.025, .975]).tolist()}


def compare_models(source):
    data, archive, config = read_data(source)
    folds = archive.CV_Fold
    if folds.value_counts().sort_index().tolist() != [1500] * 5:
        raise ValueError("Five original folds of 1,500 customers are required")
    columns = config["model_features"]
    rows, subject_rows, aft_diagnostics = [], [], []
    max_archive_difference = 0.0
    for fold in sorted(folds.unique()):
        mask = folds == fold
        train, test = data.loc[~mask], data.loc[mask]
        y_train = Surv.from_arrays(train.attrition_event.astype(bool), train.months_observed)
        aft, diag = fit_aft(train, test, columns)
        aft_diagnostics.append({"fold": int(fold), **diag})
        marginal = KaplanMeierFitter().fit(train.months_observed, train.attrition_event)
        forecasts = {"km": np.tile(marginal.predict(MONTHS).to_numpy(), (len(test), 1)),
                     "cox": fit_cox(train, test, columns, float(config["penalizer"])),
                     "aft": aft, "forest": fit_rsf(train, test, columns, y_train),
                     "cox_light": fit_cox(train, test, columns, .001)}
        for h in HORIZONS:
            difference = np.abs(archive.loc[mask, f"OOF_Survival_At_{h}"].to_numpy() - forecasts["cox"][:, h-6]).max()
            max_archive_difference = max(float(difference), max_archive_difference)
        subject = pd.DataFrame({"fold": int(fold), "time": test.months_observed, "event": test.attrition_event}, index=test.index)
        early = (subject.time <= 12) & subject.event.astype(bool)
        subject["event12_ipcw"] = 0.0
        censor = CensoringCurve(y_train["time"], y_train["event"])
        subject.loc[early, "event12_ipcw"] = 1 / censor.at_failures(subject.loc[early, "time"].to_numpy())
        for name, prediction in forecasts.items():
            metrics, loss = evaluate(y_train, test, prediction, int(fold), name)
            rows.append(metrics)
            subject[f"survival_{name}"] = prediction[:, 6]
            subject[f"loss_{name}"] = loss
        subject_rows.append(subject)
        print(f"Scored original fold {fold} of 5", flush=True)
    if max_archive_difference > 1e-8:
        raise ValueError("Published Cox survival probabilities did not reproduce on the pinned cohort")
    scores = pd.DataFrame(rows)
    subject = pd.concat(subject_rows).sort_index()
    for name in LABELS:
        if name != "km":
            subject[f"rank_{name}"] = rank_within_fold(subject, name)
    models, bins = [], []
    for name, label in LABELS.items():
        avg = scores[scores.model == name].mean(numeric_only=True)
        model = {"id": name, "label": label, "uno_c_18": avg.Uno_C_through_18, "brier_12": avg.IPCW_Brier_12,
                 "ibs_6_18": avg.IBS_6_to_18_monthly, "flag_count": None, "event_capture_25pct": None, "overlap_vs_cox": None,
                 "by_horizon": [{"month": h, "brier": avg[f"IPCW_Brier_{h}"], "dynamic_auc": avg[f"dynamic_AUC_{h}"],
                                 "pred_minus_observed_survival": avg[f"calibration_pred_minus_KM_{h}"]} for h in HORIZONS]}
        if name != "km":
            selected = subject[f"rank_{name}"] <= 375
            model.update(flag_count=int(selected.sum()), overlap_vs_cox=int((selected & (subject.rank_cox <= 375)).sum()),
                         event_capture_25pct=float(subject.loc[selected, "event12_ipcw"].sum() / subject.event12_ipcw.sum()))
        models.append(model)
        bins.extend(calibration_bins(subject, name))
    lab = {"schema_version": "1.1.0", "censoring_weight_convention": "Training reverse KM, event before censor at ties. Cases use G(T-), horizon survivors use G(h).", "source_commit": ARCHIVE, "cohort": {"accounts": len(data), "events": int(data.attrition_event.sum()),
           "folds": 5, "train_per_fold": 6000, "test_per_fold": 1500, "feature_count": len(columns)},
           "horizons": HORIZONS, "support": [{"month": h, "at_risk": int((data.months_observed >= h).sum())} for h in [6,12,18,24]],
           "models": models, "calibration_bins": bins, "capacity": {"selected_per_fold": 375, "eligible_count": len(data),
           "selected_total": 1875, "horizon": 12}, "disagreements": disagreement_cases(subject),
           "paired_differences": [pair_interval(subject, "forest", "cox", 2655), pair_interval(subject, "aft", "cox_light", 77531)],
           "aft": {"shape_range": [min(d["weibull_shape"] for d in aft_diagnostics), max(d["weibull_shape"] for d in aft_diagnostics)],
                   "incident_time_ratio_range": [f(d["time_ratios_per_one_raw_unit"]["service_incidents_90d"] for d in aft_diagnostics)
                                                 for f in (min,max)]},
           "interpretation": "All forecasts use original held-out synthetic customers. Outreach prioritization measures coverage of events. A controlled intervention is needed to measure incremental retention."}
    evidence = {"source_commit": ARCHIVE, "source_sha256": {**SOURCE_PIN, **SCENARIO_PIN}, "python": platform.python_version(),
                "versions": {p: metadata.version(p) for p in ["numpy","pandas","scipy","scikit-learn","scikit-survival","lifelines"]},
                "feature_names": columns, "forest": FOREST, "cox_penalties": [.1, .001], "aft_penalty": .001,
                "archived_cox_max_abs_error": max_archive_difference, "fold_metrics": rows, "aft_diagnostics": aft_diagnostics}
    return lab, evidence


def stress_display(stress):
    mapping = {"KM": "km", "Cox_published_penalty": "cox", "Cox_low_shrinkage": "cox_light",
               "random_survival_forest": "forest", "two_phase_exponential": "two_phase"}
    models = []
    for original, name in mapping.items():
        row = stress["test_results"][original]
        models.append({"id": name, "label": LABELS.get(name, "Two-phase exponential"), "brier_12": row["IPCW_Brier_12"],
                       "ibs_6_18": row["IBS_6_to_18_monthly"], "auc_6": row["dynamic_AUC_6"], "auc_18": row["dynamic_AUC_18"],
                       "curves": {label: [{"month": h, "survival": stress["test_group_mean_predictions"][original][str(g)][str(h)]}
                                          for h in HORIZONS] for g, label in [(0,"other"), (1,"high_friction")]}})
    return {"train": stress["train_n"], "test": stress["test_n"], "events": stress["test_events"], "switch_month": 6,
            "train_seed": stress["train_seed"], "test_seed": stress["test_seed"], "models": models,
            "support": [{"month": h, "at_risk": stress["test_results"]["KM"][f"at_risk_{h}"]} for h in HORIZONS],
            "scope": "Separate constructed cohort. The two-phase model was given the designed six-month breakpoint and estimated four rates from training data."}


def stable_numbers(value):
    """Suppress platform-level floating noise in the compact reader-facing data."""
    if isinstance(value, dict):
        return {k: stable_numbers(v) for k, v in value.items()}
    if isinstance(value, list):
        return [stable_numbers(v) for v in value]
    if isinstance(value, (float, np.floating)):
        # Significant digits keep very small synthetic survival probabilities distinct from zero.
        return float(f"{value:.11g}")
    if isinstance(value, np.integer):
        return int(value)
    return value


def publish_files(out, contents):
    """Finish evaluation and encode every file before replacing any prior result."""
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as workspace:
        staging = Path(workspace)
        for name, value in contents.items():
            (staging / name).write_text(value, encoding="utf-8")
        for name in contents:
            os.replace(staging / name, out / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=HERE.parents[1] / "outputs", help="July archive outputs directory")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory for browser data and run evidence")
    args = parser.parse_args()
    # Validate the scenario inputs as well as the cohort before running any fitting.
    onboarding = onboarding_exercise(args.archive)
    lab, evidence = compare_models(args.archive)
    stress = run_stress_test()
    lab.update(stress=stress_display(stress), onboarding=onboarding)
    evidence["stress"] = stress
    lab_text = json.dumps(stable_numbers(lab), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    evidence_text = json.dumps(evidence, indent=2, ensure_ascii=False, allow_nan=False)
    publish_files(args.out_dir, {"reference-result.json": lab_text + "\n",
                                 "reference-result.js": "window.SurvivalRetentionLab = " + lab_text + ";\n",
                                 "run-evidence.json": evidence_text + "\n"})
    print(f"Wrote verified exhibits and run evidence to {args.out_dir}", flush=True)


if __name__ == "__main__":
    main()
