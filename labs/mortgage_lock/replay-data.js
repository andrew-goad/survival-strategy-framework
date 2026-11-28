window.MortgageLockReplay = {
  "principal": 350000,
  "term_years": 30,
  "cases": [
    {
      "date": "2024-09-05",
      "rate": 6.35,
      "target": 6.1,
      "treasury_change": -0.19,
      "treasury_quotes": [
        {
          "date": "2024-08-07",
          "rate": 3.96
        },
        {
          "date": "2024-09-04",
          "rate": 3.77
        }
      ],
      "lagged_treasury_quotes": [
        {
          "date": "2024-08-06",
          "rate": 3.9
        },
        {
          "date": "2024-09-03",
          "rate": 3.84
        }
      ],
      "releases": [
        {
          "date": "2024-09-12",
          "rate": 6.2
        },
        {
          "date": "2024-09-19",
          "rate": 6.09
        },
        {
          "date": "2024-09-26",
          "rate": 6.08
        },
        {
          "date": "2024-10-03",
          "rate": 6.12
        }
      ]
    },
    {
      "date": "2024-09-19",
      "rate": 6.09,
      "target": 5.84,
      "treasury_change": -0.09,
      "treasury_quotes": [
        {
          "date": "2024-08-21",
          "rate": 3.79
        },
        {
          "date": "2024-09-18",
          "rate": 3.7
        }
      ],
      "lagged_treasury_quotes": [
        {
          "date": "2024-08-20",
          "rate": 3.82
        },
        {
          "date": "2024-09-17",
          "rate": 3.65
        }
      ],
      "releases": [
        {
          "date": "2024-09-26",
          "rate": 6.08
        },
        {
          "date": "2024-10-03",
          "rate": 6.12
        },
        {
          "date": "2024-10-10",
          "rate": 6.32
        },
        {
          "date": "2024-10-17",
          "rate": 6.44
        }
      ]
    }
  ],
  "pilot": {
    "earlier": {
      "falling": {
        "starts": 54,
        "hits": 11
      },
      "flat_or_rising": {
        "starts": 47,
        "hits": 1
      }
    },
    "later": {
      "year": 2026,
      "trained_on": {
        "starts": 156,
        "hits": 25
      },
      "starts": 43,
      "hits": 1,
      "first_origin": "2026-01-08",
      "last_origin": "2026-10-29",
      "observed_through": "2026-11-25",
      "base_brier": 0.042681,
      "mortgage_only_brier": 0.04261659,
      "with_treasury_brier": 0.04345301,
      "lagged_treasury_brier": 0.04091084,
      "disjoint_starts_by_offset": [
        {
          "offset": 1,
          "starts": 9,
          "hits": 1,
          "brier_difference": 0.00109561
        },
        {
          "offset": 2,
          "starts": 9,
          "hits": 0,
          "brier_difference": -0.00234458
        },
        {
          "offset": 3,
          "starts": 9,
          "hits": 0,
          "brier_difference": 0.00304781
        },
        {
          "offset": 4,
          "starts": 8,
          "hits": 0,
          "brier_difference": 0.00328394
        },
        {
          "offset": 5,
          "starts": 8,
          "hits": 0,
          "brier_difference": -0.00081188
        }
      ]
    },
    "previous_tests": [
      {
        "year": 2024,
        "trained_on": {
          "starts": 51,
          "hits": 11
        },
        "starts": 48,
        "hits": 9,
        "first_origin": "2024-01-04",
        "last_origin": "2024-11-27",
        "observed_through": "2024-12-26",
        "base_brier": 0.15385813,
        "mortgage_only_brier": 0.149375,
        "with_treasury_brier": 0.14820106,
        "lagged_treasury_brier": 0.15185221,
        "disjoint_starts_by_offset": [
          {
            "offset": 1,
            "starts": 10,
            "hits": 2,
            "brier_difference": -0.0015034
          },
          {
            "offset": 2,
            "starts": 10,
            "hits": 0,
            "brier_difference": 0.00677098
          },
          {
            "offset": 3,
            "starts": 10,
            "hits": 3,
            "brier_difference": -0.00361451
          },
          {
            "offset": 4,
            "starts": 9,
            "hits": 2,
            "brier_difference": -0.00173595
          },
          {
            "offset": 5,
            "starts": 9,
            "hits": 2,
            "brier_difference": -0.0063618
          }
        ]
      },
      {
        "year": 2025,
        "trained_on": {
          "starts": 103,
          "hits": 22
        },
        "starts": 49,
        "hits": 3,
        "first_origin": "2025-01-02",
        "last_origin": "2025-12-04",
        "observed_through": "2025-12-31",
        "base_brier": 0.08238419,
        "mortgage_only_brier": 0.08997848,
        "with_treasury_brier": 0.09196921,
        "lagged_treasury_brier": 0.09785596,
        "disjoint_starts_by_offset": [
          {
            "offset": 1,
            "starts": 10,
            "hits": 1,
            "brier_difference": -0.0206389
          },
          {
            "offset": 2,
            "starts": 10,
            "hits": 0,
            "brier_difference": 0.0219907
          },
          {
            "offset": 3,
            "starts": 10,
            "hits": 0,
            "brier_difference": 0.01531205
          },
          {
            "offset": 4,
            "starts": 10,
            "hits": 1,
            "brier_difference": 0.01250737
          },
          {
            "offset": 5,
            "starts": 9,
            "hits": 1,
            "brier_difference": -0.02157405
          }
        ]
      }
    ]
  },
  "inputs": {
    "through": "2026-11-25",
    "MORTGAGE30US": {
      "observations": 211,
      "sha256": "41cff6d7d9403518c87fdab58947b781b90e1a37104984e9cca6756df14a0058"
    },
    "DGS10": {
      "observations": 1036,
      "sha256": "6e9c2dcc13c0fa7f3655630bfb7e38e7317fe4e64ec70d85766a29e78475548a"
    }
  }
};
