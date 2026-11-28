"""Build the offline teaching view from the two aggregate forecast receipts."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def study(filename):
    receipt = json.loads((HERE / filename).read_text())
    train = receipt["inputs"][receipt["train_study"]]
    test = receipt["inputs"][receipt["holdout_study"]]
    days = []
    for day, horizon in receipt["holdout"].items():
        pace, expanded = (horizon["models"][key] for key in ("pace_cox", "pace_trend_variability_cox"))
        calibrated = horizon["models"]["calibrated_pace"]
        benchmark = horizon["models"]["training_km"]
        days.append(dict(calibratedBrier=calibrated["brier"], calibratedPredicted=calibrated["mean_predicted_payoff"],
                         historicalPredicted=benchmark["mean_predicted_payoff"], historicalBrier=benchmark["brier"],
                         day=int(day), observed=horizon["observed_payoff"], observedPaid=horizon["observed_paid"],
                         baselinePredicted=pace["mean_predicted_payoff"], modelPredicted=expanded["mean_predicted_payoff"],
                         baselineBrier=pace["brier"], modelBrier=expanded["brier"]))
    return dict(trainingStudy=receipt["train_study"], testStudy=receipt["holdout_study"],
                trainN=train["eligible_paths"], testN=test["eligible_paths"], trainMerchants=train["eligible_merchants"],
                testMerchants=test["eligible_merchants"], byDay=days, baselineLabel="Pace-only Cox", modelLabel="Expanded Cox",
                scope="Funded paths still open at day 30. Both campaigns use the same simulated calendar. Training uses the 750 Local DBeaver campaign.")


if __name__ == "__main__":
    data = study("receipt.json")
    data["externalValidation"] = study("receipt_25000.json")
    target = HERE.parents[1] / "docs/showcase/forecast-data.js"
    target.write_text("window.MSBF_FORECAST = " + json.dumps(data, indent=2) + ";\n", encoding="utf-8")
