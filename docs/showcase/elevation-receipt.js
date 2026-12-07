/* Display subset of the unchanged public day-60 receipt. No new analytical run. */
window.SurvivalElevationReceipt = {
  "source": "../../labs/msbf_forecast/receipt_25000.json",
  "source_sha256": "a0b5f20291a6b1c0ec95e8aed7077cca50cfa34e6a689fda32ab9fbe6d60e54d",
  "study": "25000 AWS GUI",
  "landmark_day": 30,
  "horizon_day": 60,
  "paths": 3157,
  "merchants": 2464,
  "observed_paid": 1576,
  "observed_payoff": 0.499208,
  "models": {
    "calibrated_pace": {
      "brier": 0.073307,
      "mean_predicted_payoff": 0.593069
    },
    "pace_cox": {
      "brier": 0.12105,
      "mean_predicted_payoff": 0.605448
    },
    "pace_trend_variability_cox": {
      "brier": 0.088085,
      "mean_predicted_payoff": 0.578919
    },
    "training_km": {
      "brier": 0.25,
      "mean_predicted_payoff": 0.5
    }
  }
};
