window.MSBFTwoMerchants = {
  "version": 1,
  "study": "25,000-application synthetic MSBF campaign",
  "question": "Both merchants owe about $4,440. Which will finish paying in the next 30 days?",
  "selection": {
    "scenario": "BASELINE",
    "landmark_day": 30,
    "horizon_day": 60,
    "baseline_open_paths": 2464,
    "baseline_median_balance": 4852.62,
    "balance_fraction_of_median": [
      0.8,
      1.2
    ],
    "pace_day_bands": [
      [
        15,
        25
      ],
      [
        45,
        75
      ]
    ],
    "rule": "Choose the pair with the smallest difference in day-30 balances, within these pre-outcome balance and pace bands. Break ties by closeness of the average balance to the median, then by merchant identifiers."
  },
  "cases": [
    {
      "merchant": "M006449",
      "scenario": "BASELINE",
      "opening_receivable": 13210.01,
      "day_30": {
        "date": "2026-08-24",
        "balance": 4438.61,
        "remitted_total": 8771.4,
        "mean_daily": 292.38,
        "pace_days": 15.181,
        "estimated_payoff_by_60": 1.0
      },
      "outcome": {
        "day_60_balance": 0.0,
        "payoff_day": 47,
        "day_120_balance": 0
      }
    },
    {
      "merchant": "M011187",
      "scenario": "BASELINE",
      "opening_receivable": 6637.77,
      "day_30": {
        "date": "2026-08-24",
        "balance": 4438.19,
        "remitted_total": 2199.58,
        "mean_daily": 73.32,
        "pace_days": 60.5323,
        "estimated_payoff_by_60": 0.130435
      },
      "outcome": {
        "day_60_balance": 2077.78,
        "payoff_day": 87,
        "day_120_balance": 0
      }
    }
  ],
  "portfolio": {
    "eligible_paths": 3157,
    "eligible_merchants": 2464,
    "paid_by_60": 1576,
    "mean_predicted_payoff": 0.593069,
    "predicted_full_probability": {
      "paths": 1389,
      "paid_by_60": 1350,
      "still_open_at_60": 39
    }
  },
  "source_sha256": {
    "holdout_daily_csv": "55cb4b80440ce6d6586e8b871057d313f71623cbced750cfc01845ff92083355",
    "training_daily_csv": "6af0e3adc50ff7ea4b1dbd6288816dfa9ffe78b232a5e729ce01e981e0d8a307",
    "public_endpoints": "cac56271aff85d1c6c73d9082346c1533335902b48e331b3c73c56940ae06d1f",
    "aggregate_receipt": "a0b5f20291a6b1c0ec95e8aed7077cca50cfa34e6a689fda32ab9fbe6d60e54d",
    "public_evidence_manifest": "7b56d3ac019423afb84e1ec4d8c61c5977d27f22ee75526b11b1094148450ce8"
  }
};
