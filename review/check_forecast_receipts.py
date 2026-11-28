"""Verify two saved aggregate pilot receipts against independent reference values.

Run: python check_pilot_receipts.py /path/to/labs/msbf_forecast
No source ZIPs, scientific packages, network, or private records are needed.
"""
import argparse
import json
import math
from pathlib import Path

# External reference from a separate extraction and SciPy Efron/Breslow fit on the retained paths.
# Tuple columns are day, payoff counts, training-KM / pace-Cox / expanded-Cox / calibrated-pace
# Brier scores, calibrated-pace mean probability, expanded-minus-pace and expanded-minus-calibrated intervals.
REFERENCES = {
    "receipt.json": (51480, 429, 327, 250, 102, 298, [
        (60, 163, [.25, .123534, .083791, .078603], .580252, [-.052359,-.028926], [-.014166,.022716]),
        (90, 255, [.176628,.147375,.092413,.092136], .856710, [-.071996,-.039325], [-.010139,.010118]),
    ]),
    "receipt_25000.json": (521040, 4342, 3157, 2464, 1185, 2938, [
        (60, 1576, [.25,.121050,.088085,.073307], .593069, [-.036425,-.029633], [.008800,.020566]),
        (90, 2523, [.163076,.118871,.083068,.075736], .875150, [-.040568,-.031398], [.003685,.010914]),
    ]),
}


def verify(folder):
    count = 0
    def match(actual, expected, label):
        nonlocal count
        if not math.isclose(actual,expected,rel_tol=0.0,abs_tol=0.000004):
            raise ValueError(f"{label} differs: observed {actual}, expected {expected}")
        count += 1
    for filename, (rows, funded, eligible, merchants, early, paid120, horizons) in REFERENCES.items():
        data = json.loads((folder / filename).read_text(encoding="utf-8"))
        train = data["inputs"][data["train_study"]]
        test = data["inputs"][data["holdout_study"]]
        for key, observed, expected in [
            ("training paths",train["eligible_paths"],100), ("training merchants",train["eligible_merchants"],82),
            ("daily rows",test["raw_path_days"],rows), ("funded paths",test["funded_paths"],funded),
            ("eligible paths",test["eligible_paths"],eligible), ("eligible merchants",test["eligible_merchants"],merchants),
            ("paid by landmark",test["already_paid_by_day30"],early), ("paid by 120",test["paid_by_day120_among_eligible"],paid120),
            ("landmark",data["landmark_day"],30), ("merchant overlap",data["train_eval_merchant_overlap"],0)]:
            match(observed,expected,f"{filename}: {key}")
        for day, n_paid, scores, mean_iso, rich_vs_pace_ci, rich_vs_iso_ci in horizons:
            row = data["holdout"][str(day)]
            match(row["fully_observed_n"],eligible,"scoring denominator")
            match(row["observed_paid"],n_paid,"observed payoffs")
            match(row["observed_payoff"],n_paid/eligible,"observed payoff rate")
            models = row["models"]
            for key, score in zip(["training_km","pace_cox","pace_trend_variability_cox","calibrated_pace"], scores):
                match(models[key]["brier"],score,f"{filename} day {day} {key} Brier")
            match(models["calibrated_pace"]["mean_predicted_payoff"],mean_iso,"calibrated-pace mean")
            match(row["expanded_minus_pace_brier"],scores[2]-scores[1],"expanded minus pace")
            match(row["expanded_minus_calibrated_pace_brier"],scores[2]-scores[3],"expanded minus calibrated")
            for key, want in [("expanded_minus_pace_brier_95pct_merchant_bootstrap",rich_vs_pace_ci),
                              ("expanded_minus_calibrated_pace_brier_95pct_merchant_bootstrap",rich_vs_iso_ci)]:
                for got, target in zip(row[key],want,strict=True):
                    match(got,target,key)
    return count


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("folder",type=Path)
    print(f"Passed {verify(p.parse_args().folder)} aggregate checks.")
