# Fourth down, 2:09 left

If Green Bay kicks with 2:09 left, can the offense get the ball back with time to score? This study counts whether the offense ran another drive before regulation ended and whether its first snap left at least a minute. The forecasts use five earlier seasons. The Packers–Buccaneers NFC Championship Game is one of the games used to test them.

## Reproduce it

The download includes the fourth-down plays, forecasts for later games and a record of the results. Use Python 3.11+ with the versions in `requirements-models.txt` at the project root. For the standalone study download, `requirements.txt` lists the three direct dependencies used here. Run the following from the directory containing `forecast.py`. It works offline once dependencies are installed.

```powershell
python forecast.py --output runs/first-fit
```

This rebuilds the forecasts using the 2015–19 seasons and tests them against 2020–25 games. The new folder contains `result.json` and `holdout_predictions.csv`. Using the frozen software version, compare the regenerated numbers with the supplied files. The command rejects an existing output path. For the raw reconstruction, run:

```powershell
python build_cohort.py --output runs/raw-rebuild
python forecast.py --data runs/raw-rebuild/decisions.csv --sources runs/raw-rebuild/sources.json --output runs/raw-fit
```

This downloads eleven public season archives, processes one season at a time and deletes temporary downloads. To use a local cache, add `--source-dir PATH` containing `2015.csv.gz` through `2025.csv.gz`. The reconstruction checks each original SHA-256 and the derived CSV digest against the bundled `sources.json` before installing its output. The upstream files are maintained releases. If any bytes change, the command stops and identifies the season.

## Who was eligible?

The eleven nflverse files held 532,376 play-by-play rows in 3,028 games. We used fourth-quarter fourth downs in completed regular season and playoff games. The team had possession with the score tied or within eight in either direction. Of 6,472 such live or administrative rows, 452 recorded no play, seven were kneels, and one had zero clock or an incomplete entry. The final cohort has 6,012 distinct decisions. Punts, field-goal attempts and offensive runs/passes enter whether successful or unsuccessful. Penalty-only and nullified decisions, spikes and kneels are outside the decision set. The cleaned play type describes the executed call; audibles and original intent are unobserved.

One row is one eligible fourth down. Games with multiple decisions contribute multiple rows. The clock begins just before the snap. We use `order_sequence` and `play_id` to order records and `fixed_drive` to identify later possessions. A qualifying return is the earliest official pass, run, spike or kneel by the same team on **any later** regulation possession. Kickoff and punt returns, defensive scores, administrative rows, try plays, and a new series within the original drive do not qualify. If a later possession has only special-teams activity, continue to the next qualifying offensive snap. At exactly 60 seconds the one-minute condition is met. We check a game-end marker and exclude overtime.

These are two probabilities at fixed deadlines. The fitted multinomial regression partitions every observed ending into three categories: no return in regulation, a return with under 60 seconds, or a return with at least 60. Every game has a terminal outcome. The final whistle closes the opportunity; censoring it would pretend a regulation return could still occur. This is one reason a reusable survival framework needs an explicit decision clock and event definition before choosing a model. The study estimates fixed-horizon occurrence and does not fit a continuous time-to-snap distribution.

## What the columns mean

| Columns | Interpretation |
|---|---|
| `season, game_id, game_date, game_type, play_id, drive, team` | Source identity; the season follows the NFL calendar. The postseason can extend into the next calendar year. |
| `seconds, off_timeouts, def_timeouts, score_margin` | Fourth-quarter seconds before the decision, remaining timeouts for each side, and possession-team lead (negative when trailing). |
| `yards_to_goal, yards_to_go, action` | Distance from opponent’s goal line, yards needed and executed call (go, field_goal, punt). A coach can condition a projection on a prospective call. |
| `return_play, return_drive, return_seconds, return_yards_to_goal, return_type` | Later realized first snap. Numeric fields are −1 when the offense never returns. A 74-yard distance means the offense starts at its own 26. Never use these as predictors. |
| `any_return, minute_return` | Realized binary outcomes. The latter requires a later qualifying snap with at least a minute remaining. |

## How the forecasts were tested

Fit 2,674 decisions in 797 games from the 2015–19 seasons. Freeze the design before evaluating the following six completed seasons, 2020–25: 3,338 decisions from 1,017 different games. The latest eligible decision in the frozen data occurred January 25, 2026. There are no shared games, team identity predictors, postseason outcome fields, test-set tuning or random row splits. The model reflects associations across coaching choices and eras. Temporal testing on these observed decisions does not identify either coach's potential outcomes under the unchosen action.

The simple benchmark uses earlier return rates by time band and offensive timeouts. Boundaries are 60, 120, 180, 300, 450 and 600 seconds. Timeout cells borrow ten observations’ worth of information from the time-band mean. A second benchmark adds the action and shrinks to the clock/timeout estimate using the same weight. The state model uses standardized pre-snap time and log-time, piecewise-linear clock terms, both timeout counts, score margin, field position, log yards to gain, the proposed action and selected late-game interactions. The L2 penalty is fixed (C=1). Only training data set the scale. Both forecast endpoints come from the same three-outcome model, so a return with a minute is always a subset of any return. All forecasts set the one-minute chance to zero when the clock already reads under a minute.

| Held-out group | Endpoint | Observed | Clock / timeouts Brier | Add action | Full state |
|---|---|---:|---:|---:|---:|
| All 3,338 decisions | Any return | 2,600 | .0756 | .0723 | .0676 |
| All 3,338 decisions | With at least one minute | 2,171 | .0811 | .0809 | .0763 |
| Trailing, five minutes or less (735) | With at least one minute | 171 | .1103 | .1066 | .1004 |
| Field goals in that late trailing group (170) | With at least one minute | 36 | .0942 | .0943 | .0880 |
| Same 170 field goals | Any return | 69 | .1284 | .1331 | .1340 |

Lower Brier scores indicate smaller mean squared probability error. The game-state model also had lower one-minute error than the simple benchmark in each individual held-out season. A paired bootstrap resamples 2,000 sets of whole games with replacement. The 95% percentile interval for state minus simple Brier is [−.0071, −.0025] overall and [−.0156, +.0035] for the late trailing kicks. Predictions in this last subgroup averaged 26.3% versus 21.2% observed. Its simpler clock model was more accurate on **any** return. Game clustering accounts for repeated decisions within games, while cross-season shifts and individual-game forecast uncertainty remain. The receipt includes calibration bins, per-season counts, action subsets, both outcomes, and the state comparison with the second benchmark. These are observational results on actual calls.

## Follow the raw plays

| Decision in nflverse | Next offensive snap on a fresh possession | Observed outcomes |
|---|---|---|
| 2020_20_TB_GB, play 3728, drive 21. Green Bay at the TB 8, 4th & goal, down eight, 2:09, three timeouts each. | No subsequent Green Bay offensive snap in regulation. Tampa Bay won 31–26. | No return; no full minute. [NFL game report](https://www.nfl.com/news/matt-lafleur-laments-kicking-late-field-goal-anytime-it-doesn-t-work-out-you-alw) |
| 2022_20_DAL_SF, play 3536, drive 16. San Francisco kicked at 3:08 from the Dallas 11. | Play 3659, drive 18: 2:05, pass from the SF 26. | Return, with a minute. [NFL gamebook](https://static.www.nfl.com/image/upload/v1677628102/gamecenter/6f445459-9556-11ed-b824-0d7028be3cee.pdf) |
| 2021_15_CIN_DEN, play 3618, drive 20. Denver punted with 3:50 left. | Play 3956, drive 22: a pass from the Denver 15 with exactly 1:00 left. | Return, with a minute at the boundary. |

The interactive case holds Tampa Bay's three timeouts, the eight-point deficit, and field position fixed. Its displayed support count comes from 2015–19 calls of the same type with the offense down 1–8 inside the opponent's 20 (including the 20), within 60 seconds and one offensive timeout of the displayed scenario. With the original clock/timeouts, only **10 field goals** qualify; three left a minute. **25 go-for-it calls** qualify; eight left a minute. These nearby red-zone plays cover multiple downs-to-gain/field positions and opponents. The displayed probabilities come from the broader model. The original field-goal profile gives 82% any return / 45% with a minute versus the clock/timeouts benchmark of 54% with a minute. Changing to 3:09 raises the full-minute kick estimate to 68%. With zero Green Bay timeouts at 3:09, it drops to 47%. An illustrative 50% minimum can help screen one coaching assumption; it is a policy choice.

The chance of getting the ball back measures only one part of the decision. The published nfl4th worked example for this snap favors the touchdown attempt on win probability. Its rendered table and surrounding prose give different field-goal percentages; both support the same direction. The current study does not fit a win model and cannot establish whether a call caused an increase in the chance of winning. [nfl4th worked example](https://www.nfl4th.com/articles/nfl4th.html) · [NFL Next Gen Stats decision methodology](https://www.nfl.com/news/introducing-the-next-gen-stats-decision-guide-a-new-analytics-tool-for-fourth-do)

Data are adapted from nflverse / nflfastR public NFL play-by-play under CC BY 4.0. The source receipt records the 11 release URLs and SHA-256 digests. The study adds scope, later-possession labels and fitted estimates. [Source releases](https://github.com/nflverse/nflverse-data/releases/tag/pbp) · [Source license](https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md)
