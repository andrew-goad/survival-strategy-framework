"""Reconstruct the two opening decisions from the packaged financial and retention evidence."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean


def load_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(root):
    study = root / "labs/msbf_forecast/receipt_25000.json"
    forecast = json.loads(study.read_bytes())
    day = forecast["holdout"]["60"]
    total = day["fully_observed_n"]
    paid = day["observed_paid"]
    methods = day["models"]
    pace = methods["calibrated_pace"]
    expanded = methods["pace_trend_variability_cox"]
    require(total == sum(s["paths"] for s in day["by_scenario"].values()) == 3157 and paid == 1576, "Day-60 population differs")
    require(pace["brier"] < expanded["brier"] < methods["training_km"]["brier"], "Model ranking differs")
    small = json.loads((study.parent/"receipt.json").read_bytes())
    for horizon in ("60","90"):
        lo, hi = small["holdout"][horizon]["expanded_minus_calibrated_pace_brier_95pct_merchant_bootstrap"]
        require(lo <= 0 <= hi, "Smaller holdout uncertainty differs")
    out = root / "outputs"
    hazard = [r for r in load_csv(out/"cox_baseline_cumulative_hazard.csv") if float(r["index"]) == 12.0]
    if hazard:
        h12 = float(hazard[0]["baseline cumulative hazard"])
    else:
        points = sorted((float(r["index"]),float(r["baseline cumulative hazard"])) for r in load_csv(out/"cox_baseline_cumulative_hazard.csv"))
        t0, h0 = max(p for p in points if p[0] < 12)
        t1, h1 = min(p for p in points if p[0] > 12)
        h12 = h0 + (h1-h0)*(12-t0)/(t1-t0)
    rows = []
    for r in load_csv(out/"scenario_target_scores.csv"):
        if r["Scenario_Name"] == "Onboarding Completion Improvement":
            survival = math.exp(-h12 * float(r["Baseline_Partial_Hazard"]))
            counter = math.exp(-h12 * float(r["Scenario_Partial_Hazard"]))
            rows.append((r["customer_id"],survival,counter-survival))
    require(len(rows)==len({r[0] for r in rows})==1875,"Retention IDs differ")
    groups = {"risk_first":sorted(rows,key=lambda r:(r[1],r[0]))[:250],
              "modeled_change_first":sorted(rows,key=lambda r:(-r[2],r[0]))[:250]}
    ids = {k:{r[0] for r in v} for k,v in groups.items()}
    require(len(ids["risk_first"] & ids["modeled_change_first"]) == 0,"Pilot lists overlap")
    ref = json.loads((root/"labs/retention/reference-result.json").read_bytes())["onboarding"]
    rules = {}
    for key, group in groups.items():
        pp = 100*mean(row[2] for row in group)
        require(math.isclose(pp,ref["rules"][key]["mean_modeled_difference_pp"],abs_tol=1e-8),"Projected difference differs")
        rules[key]={"people":len(group),"modeled_difference_percentage_points":round(pp,6),
                    "first_id":group[0][0],"ordered_ids_sha256":hashlib.sha256("".join(row[0]+"\n" for row in group).encode()).hexdigest()}
    return {"merchant":{"landmark":30,"horizon":60,"paths":total,"merchants":forecast["inputs"]["25000 AWS GUI"]["eligible_merchants"],
                        "observed_payoffs":paid,"mean_observed":paid/total,"pace_expected_count":round(pace["mean_predicted_payoff"]*total),
                        "excess_expected_payoffs":round(pace["mean_predicted_payoff"]*total)-paid,
                        "models":methods,"day60_expanded_minus_pace_brier_paired_interval":day["expanded_minus_calibrated_pace_brier_95pct_merchant_bootstrap"]},
            "retention":{"eligible":len(rows),"shared_ids":len(ids["risk_first"]&ids["modeled_change_first"]),"rules":rules,
                         "interpretation":"Full-fit synthetic scenario. Incremental response to actual outreach requires a controlled pilot."}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,nargs="?",default=Path(__file__).resolve().parents[2])
    args=parser.parse_args()
    print(json.dumps(check(args.root),indent=2))
