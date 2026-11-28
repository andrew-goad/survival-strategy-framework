window.MSBF_FORECAST = {
  "trainingStudy": "750 Local DBeaver",
  "testStudy": "2500 AWS PowerShell",
  "trainN": 100,
  "testN": 327,
  "trainMerchants": 82,
  "testMerchants": 250,
  "byDay": [
    {
      "calibratedBrier": 0.078603,
      "calibratedPredicted": 0.580252,
      "historicalPredicted": 0.5,
      "historicalBrier": 0.25,
      "day": 60,
      "observed": 0.498471,
      "observedPaid": 163,
      "baselinePredicted": 0.594654,
      "modelPredicted": 0.569553,
      "baselineBrier": 0.123534,
      "modelBrier": 0.083791
    },
    {
      "calibratedBrier": 0.092136,
      "calibratedPredicted": 0.85671,
      "historicalPredicted": 0.85,
      "historicalBrier": 0.176628,
      "day": 90,
      "observed": 0.779817,
      "observedPaid": 255,
      "baselinePredicted": 0.86959,
      "modelPredicted": 0.866959,
      "baselineBrier": 0.147375,
      "modelBrier": 0.092413
    }
  ],
  "baselineLabel": "Pace-only Cox",
  "modelLabel": "Expanded Cox",
  "scope": "Funded paths still open at day 30. Both campaigns use the same simulated calendar. Training uses the 750 Local DBeaver campaign.",
  "externalValidation": {
    "trainingStudy": "750 Local DBeaver",
    "testStudy": "25000 AWS GUI",
    "trainN": 100,
    "testN": 3157,
    "trainMerchants": 82,
    "testMerchants": 2464,
    "byDay": [
      {
        "calibratedBrier": 0.073307,
        "calibratedPredicted": 0.593069,
        "historicalPredicted": 0.5,
        "historicalBrier": 0.25,
        "day": 60,
        "observed": 0.499208,
        "observedPaid": 1576,
        "baselinePredicted": 0.605448,
        "modelPredicted": 0.578919,
        "baselineBrier": 0.12105,
        "modelBrier": 0.088085
      },
      {
        "calibratedBrier": 0.075736,
        "calibratedPredicted": 0.87515,
        "historicalPredicted": 0.85,
        "historicalBrier": 0.163076,
        "day": 90,
        "observed": 0.799176,
        "observedPaid": 2523,
        "baselinePredicted": 0.885572,
        "modelPredicted": 0.882011,
        "baselineBrier": 0.118871,
        "modelBrier": 0.083068
      }
    ],
    "baselineLabel": "Pace-only Cox",
    "modelLabel": "Expanded Cox",
    "scope": "Funded paths still open at day 30. Both campaigns use the same simulated calendar. Training uses the 750 Local DBeaver campaign."
  }
};
