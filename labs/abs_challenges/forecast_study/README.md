# Forecasting the value of a team’s last ABS challenge

On April 10, 2026, Pittsburgh’s Nick Gonzales faced a called third strike with one team challenge left. A reversal would be worth 0.12 expected runs and leave the challenge available for the next play. The framework estimates two separate probabilities, then tests each on later games. Try the at-bat before reading the scorecard. [Interactive replay](../../../docs/showcase/abs-replay.html) · [Reconstruct the actual game](CASE.md) · [Get the study data and rebuild locally](DATA_ACCESS.md)

| April 10 decision | Estimate using games through April 9 | Support before the decision | What happened in comparable later games |
| --- | ---: | --- | --- |
| Would an **attempted challenge** overturn the call? | **42.3%**, game-bootstrap interval 29.8–55.9% | 12 wins in 33 batting challenges with two strikes, across 33 games | 48 of 120 comparable attempts won, **40.0%**, across 113 games |
| After a **pass**, would the club encounter a more valuable, apparently correctable call before losing the challenge or reaching regulation’s end? | **39.3%**, game-bootstrap interval 27.5–51.1% | 45 of 113 comparable seventh-inning batting passes, across 60 games | 139 of 479 qualifying passes led to that opportunity, **29.0%**, across 262 games |

The second estimate was **10.3 percentage points high** in the group a reader would use for Gonzales. An inning-only benchmark predicted 36.5% and made smaller probability errors for this group. The displayed model improved on that benchmark across the full early holdout. This local miss is why the replay belongs in the teaching collection. Of the 139 first opportunities in that group, 61 came on defense. A club can benefit from preserving its last challenge in either half of the inning. [Held-out forecasts](forecast_result.json) · [Observed waiting by inning](data/waiting.json)

## What enters each forecast

For an attempted review, the outcome is MLB’s official ruling. Players chose which pitches to challenge. The 42.3% is a smoothed rate among similar chosen attempts. It does not measure the individual pitch’s probability of being wrong conditional on where Gonzales personally saw it.

For a pass, follow the **same team** after an adverse taken pitch with exactly one challenge remaining. An event is the first later eligible pitch with a strictly larger run swing and evidence the original call could be reversed. An official overturn settles a challenged pitch. On a passed pitch, approximate the ABS ruling from Statcast’s 2026 middle-plane coordinates. The team can also spend its last challenge on an unsuccessful review, or regulation can end without a better opportunity. Both are observed endings. Missing tracking on a potentially decisive pitch can make the outcome indeterminate. [Outcome construction](targets.py) · [Study protocol](PROTOCOL.md)

The expected-run swing uses the legal ball and strike alternatives at the pre-pitch count, runner positions and outs. The 2018 historical table is fixed across the season. In this case the ball branch is worth 0.22 runs and the strike branch 0.10. Values exactly equal to the current 0.12 do not qualify. An incorrect original strike offers runs gained for the offense. An incorrect original ball offers runs prevented for the defense. [Historical table and transition rules](value.py) · [288 run-expectancy states](re288.csv)

Both estimates can be high or low together. Choosing to challenge can change the later plate appearances. The expected benefit of keeping a challenge depends on the value of a future call, whether a player recognizes it, and whether it can be overturned. These probabilities alone do not determine the team’s best strategy.

## How the estimates held up

The April estimators use March 25–April 9 games, then score April 11–May 31. A second fit uses games through July 31 and scores August 1–September 27. The Gonzales game is excluded from all fits and holdouts. Related pitches from a game travel together. The early training set contained 202 official final-challenge attempts in 107 games and 7,682 passes with known outcomes in 162 games. The reported 95% percentile intervals resample whole games 1,000 times. Each input at the decision is observable, including whether the original call went against the offense or defense. Tracking, subsequent actions and official rulings are reserved for outcomes. [Fit, split and features](model.py)

| Holdout and reference group | Known decisions | Observed | Displayed mean forecast | Brier, simple benchmark | Brier, displayed model | Brier, game-state logistic model |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Apr 11–May 31 · challenges | 724 | 51.4% | 61.2% | .25546 | .25656 | .25870 |
| Apr 11–May 31 · Gonzales challenge group | 120 | 40.0% | 42.3% | .25472 | .24054 | .26456 |
| Apr 11–May 31 · passes | 26,267 | 36.9% | 41.4% | .20747 | .18762 | .18326 |
| Apr 11–May 31 · Gonzales pass group | 479 | 29.0% | 39.3% | .21161 | .21660 | .21061 |
| Aug 1–Sep 27 · challenges | 941 | 52.7% | 52.8% | .24528 | .24384 | .24002 |
| Aug 1–Sep 27 · passes | 31,223 | 38.3% | 38.1% | .21313 | .18450 | .18195 |

Lower Brier scores mean smaller average squared probability error. For challenges, the simple benchmark pools by batting or fielding and the displayed model adds whether the count had two strikes. For later opportunities, the benchmark uses the inning and the displayed model adds batting or fielding and the current run-value band. The 0.12-run case falls in the 0.10–0.19 band. The displayed rates borrow strength from the broader groups with 20 pseudo-observations at each level. The logistic model also uses count, outs, runners, score margin and home/away state. It was fitted as a separate challenger. [Model specification and per-game losses](data/heldout_by_game.csv.gz)

For the comparable early pass group, the paired 95% interval for the benchmark’s Brier error minus the displayed model’s error was **−0.00768 to −0.00171**. Across all early passes the interval was **+0.01703 to +0.02275**. These answer different operating questions. Changing tolerance for inferred pitches also changes the target. At a 0.25-inch boundary perturbation, requiring agreement under both zones versus accepting either yields a case estimate ranging from **34.5% to 40.6%**. Official rulings remain fixed. The reference estimate uses the nominal zone. [Central and sensitivity labels](data/labels.json) · [Forecast and sensitivity results](forecast_result.json)

## Try the replay offline

Open the replay in a browser, choose **Challenge** or **Let it stand**, then reveal what happened. For a check in Python, this command uses the evidence from Gonzales’s game and compares the reconstructed decision with the saved case. From the extracted kit root, use the interpreter established in the [runbook](../../../RUNBOOK.md).

```powershell
& $py ./labs/abs_challenges/forecast_study/replay_case.py
```

The release includes the forecasts, the waiting chart, small game examples and results summarized by game. You can review the [forecasts](forecast_result.json), [holdout scores by game](data/heldout_by_game.csv.gz), and [counts of each ending](data/labels.json) offline.

## Rebuild the season with your own inputs

For a full refit, follow the [upstream data and local rebuild guide](DATA_ACCESS.md). It identifies the Statcast snapshot and the authorized Gameday inputs, verifies the tracking file, and runs the source, labels, waiting and model commands against files in your separate research folder. The optional source-parser mode `--mode download --cache <research-cache>` retrieves the game feeds when your data agreement permits it. The guide also covers the existing-cache route.

Of 2,430 regular-season games, 2,422 passed the source checks and supplied **366,426 regulation takes**. Four games lacked ABS at the venue. The remaining exclusions were one resumed game, one game with inconsistent final review counters, one empty regulation ledger and one inconsistent pre-pitch count. The resulting **95,251** passed last-challenge landmarks included 36,005 later qualifying events, 20,536 last-challenge losses and 38,690 regulation-end closures. Another 20 had uncertain tracking outcomes. Six were in the August–September test and are omitted from its primary score. [Game inventory](data/game-audit.csv) · [Source counts](data/source-summary.json) · [Source parser](source.py)

With the two local ledgers from the guide, the [independent audit procedure](../../../review/rc5/AUDIT.md) checks which call first qualified for every comparable spring pass. Of 479 starting passes, 33 had found a better opportunity by the end of the seventh, 103 by the end of the eighth and 139 by the end of regulation. Several waits can end on the same later pitch. [Reference waiting chart](data/waiting.json) · [First three-game source qualification](../PITCH_DATA_CHECKS.md)
