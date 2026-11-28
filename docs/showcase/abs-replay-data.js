/* Generated from the study receipts by build_abs_replay.py. */
window.ABS_REPLAY_DATA = {
  "laterCounts": [
    {
      "label": "Later calls against Pittsburgh",
      "count": 27
    },
    {
      "label": "More runs at stake",
      "count": 12
    },
    {
      "label": "More at stake and likely wrong",
      "count": 0
    }
  ],
  "tracking": {
    "xFeet": 0.9343551437273276,
    "zFeet": 2.2109007514644103,
    "lowFeet": 1.539566929,
    "highFeet": 3.05062336,
    "radiusInches": 1.45,
    "halfWidthInches": 8.5,
    "clearanceInches": 1.262262
  },
  "laterReplay": "In 87 later regulation pitches, Pittsburgh issued 0 more challenges. The most runs were at stake in the eighth against Carson Kelly (0.44 expected runs). Tracking put the called ball 2.2 inches outside. A review would have been valuable if the umpire had missed. Here, tracking agrees with the call. This sequence followed the overturn. Passing on strike three would have ended Gonzales\u2019s at-bat immediately.",
  "caseEvidence": "../../labs/abs_challenges/forecast_study/case.json",
  "waitBreakdown": {
    "events": 139,
    "waits": 479,
    "games": 262,
    "official": 57,
    "inferred": 82,
    "defense": 61,
    "uniquePitches": 99
  },
  "estimates": {
    "current": {
      "asOf": "2026-04-09",
      "probability": 0.42314713263314435,
      "n": 33,
      "meaning": "How often did hitters win when they asked for a review in a similar situation? Those hitters chose to challenge. Only Gonzales knew how this pitch looked from the plate.",
      "support": "Hitters had two strikes and their team had one challenge left. 12 overturns in 33 decisions across 33 games through 2026-04-09.",
      "uncertainty": "The estimate combines close matches with a larger group of earlier games. When we repeated the calculation with different samples of whole games, the middle 95% of estimates ranged from 29.8% to 55.9%.",
      "limitation": "The simpler comparison gave 52.1%. Only an actual challenge gets an official ruling.",
      "laterCheck": "These games gave too little evidence to say which forecast was more accurate for this group.",
      "heldout": {
        "rate": 0.4,
        "events": 48,
        "decisions": 120,
        "games": 113,
        "testStart": "2026-04-11",
        "testEnd": "2026-05-31"
      }
    },
    "later": {
      "asOf": "2026-04-09",
      "probability": 0.3932695092167417,
      "n": 113,
      "meaning": "When hitters let a similar call stand, how often did their team see a costlier missed call before its last challenge or the game ran out?",
      "support": "Seventh-inning hitters let a call stand with one team challenge left. A reversal was worth at least 0.10 but less than 0.20 runs. 45 better calls in 113 decisions across 60 games through 2026-04-09.",
      "uncertainty": "The estimate combines close matches with a larger group of earlier games. When we repeated the calculation with different samples of whole games, the middle 95% of estimates ranged from 27.5% to 51.1%.",
      "limitation": "The simpler comparison gave 36.5%. For pitches that teams let stand, we used tracking to judge the calls. Moving the edge of the strike zone slightly changed the forecast to between 34.5% and 40.6%.",
      "laterCheck": "The simpler forecast was more accurate for this group.",
      "heldout": {
        "rate": 0.29018789144050106,
        "events": 139,
        "decisions": 479,
        "games": 262,
        "testStart": "2026-04-11",
        "testEnd": "2026-05-31"
      }
    }
  },
  "validation": [
    {
      "title": "Case-day estimates",
      "description": "We built these forecasts from games through 2026-04-09 and checked them against games from 2026-04-11 through 2026-05-31. These are the forecasts shown for Gonzales.",
      "headers": [
        "Question",
        "Simple forecast",
        "Similar plays",
        "Full game details"
      ],
      "rows": [
        [
          "Win this challenge",
          "0.2555",
          "0.2566",
          "0.2587"
        ],
        [
          "Find a better call",
          "0.2075",
          "0.1876",
          "0.1833"
        ]
      ],
      "caption": "Forecast error in later games (Brier score). Lower is better.",
      "note": "Win this challenge: 120 later comparable decisions in 113 games. Average forecast 42.3%, observed 40.0%. Find a better call: 479 later comparable decisions in 262 games. Average forecast 39.3%, observed 29.0%."
    },
    {
      "title": "Forecasts updated in August",
      "description": "We built these forecasts from games through 2026-07-31 and checked them against games from 2026-08-01 through 2026-09-27. The August update includes games played after Gonzales had to decide.",
      "headers": [
        "Question",
        "Simple forecast",
        "Similar plays",
        "Full game details"
      ],
      "rows": [
        [
          "Win this challenge",
          "0.2453",
          "0.2438",
          "0.2400"
        ],
        [
          "Find a better call",
          "0.2131",
          "0.1845",
          "0.1819"
        ]
      ],
      "caption": "Forecast error in later games (Brier score). Lower is better.",
      "note": "Win this challenge: 148 later comparable decisions in 140 games. Average forecast 39.7%, observed 38.5%. Find a better call: 578 later comparable decisions in 309 games. Average forecast 29.7%, observed 32.4%."
    }
  ],
  "sourceSHA256": {
    "case.json": "a80a65cf972c07ec1882fac77e6350f934ed2e62695413955983c924e72771e6",
    "forecast_result.json": "9ad600d9d952625e07260e631628e4fc8c69917d0dd2c9afb82060fcb018c97b",
    "comparable-waits.json": "b8cabd877468a4306e252bb527b21f8de3ded0067e66d6eae815a1a76f7545a4"
  },
  "researchLinks": [
    {
      "label": "Forecast results and validation (JSON)",
      "url": "../../labs/abs_challenges/forecast_study/forecast_result.json"
    },
    {
      "label": "Study design and source rules",
      "url": "../../labs/abs_challenges/forecast_study/PROTOCOL.md"
    },
    {
      "label": "Get the source data and rebuild locally",
      "url": "../../labs/abs_challenges/forecast_study/DATA_ACCESS.md"
    }
  ]
};
