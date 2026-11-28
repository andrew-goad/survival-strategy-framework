# How long does a World Series game stay scoreless?

Imagine preparing for the sixth inning of a broadcast with the score still 0–0. How often have World Series viewers seen this? Five of 71 games in the 2015–2026 World Series reached that point scoreless. In those five games, opening runs arrived in the top of the sixth (one game), bottom of the sixth (two) and top of the seventh (two). Keeping that five-game denominator visible matters when interpreting what a viewer could anticipate next. [Explore the chart](../../docs/showcase/baseball.html) · [Open these games in the modeling workbench](../../docs/showcase/index.html?study=baseball#apply)

## Choose the clock

One game enters at first pitch, when both clubs have zero runs. The event is the half-inning containing the first run, measured at half-inning resolution. Either team can score. A run in the top of the first is recorded at 1 and a run in the bottom at 2. Walk-offs can shorten a played half. An unplayed bottom half adds no time. This clock cannot tell you how many pitches or minutes passed.

| Observation window | Games | First runs seen | Censored | Still scoreless through five innings |
| --- | ---: | ---: | ---: | ---: |
| Stop after five complete innings | 71 | 66 | 5 | 5/71 (7.0%) |
| Follow to the final out or a walk-off | 71 | 71 | 0 | 5/71 (7.0%) |

Both views describe the same games. Thirty-seven games had a run in the first inning. The median first-scoring half-inning was 2, the bottom of the first. Six games entered half-inning 10 scoreless. One recorded a run during that half, leaving the five censored games. On October 28, 2016, Cleveland and Chicago were still scoreless at that cutoff. Cleveland scored in the top of the seventh and won 1–0. [MLB Game 3 scoring account](https://www.mlb.com/news/indians-score-first-run-of-game-3-in-7th-c207471612)

## Reproduce the two views

From the extracted framework directory in PowerShell, use a fresh directory for each run.

```powershell
./Run-Showcase.ps1 -Lab YourQuestion -Config ./labs/baseball/question.json -Data ./labs/baseball/cohort.csv -OutputDirectory ./runs/baseball-five
./Run-Showcase.ps1 -Lab YourQuestion -Config ./labs/baseball/full-game-question.json -Data ./labs/baseball/full-game.csv -OutputDirectory ./runs/baseball-final
python labs/baseball/build_study.py --output runs/baseball-rebuilt
```

The first two commands create the standard curve, risk table and result. The third reconstructs both cohorts from the bundled factual line scores. It checks the input fingerprint first. The final scores and subsequent scoring halves are withheld from the first-five model inputs.

## Trace the evidence

The complete scope is all 12 World Series from the 2015 through 2026 seasons. The last game was played October 28, 2026. The refresh checks consecutive series game numbers, the clinching fourth win, unique games, chronological innings and totals by team. It excludes unused games on the schedule. [World Series history](https://www.mlb.com/postseason/history/world-series) · [2026 championship result](https://www.mlb.com/news/brewers-beat-rays-game-5-win-2026-world-series)

[Normalized line scores](games.csv) contain the MLB game ID, date, clubs, final score and runs in every played half, visiting club first. The [source inventory](sources.json) records each official MLB Stats API request and the SHA-256 of the response received. Live feeds may change metadata. To check the frozen scope against the current feed, compare the normalized ledger digest.

```powershell
python labs/baseball/prepare_linescores.py --output runs/baseball-source
python labs/baseball/build_study.py --games runs/baseball-source/games.csv --sources runs/baseball-source/sources.json --output runs/baseball-refreshed
```

Series games share teams, pitchers and parks. This exhibit describes championship-game timing in the stated era. A forecasting study would need features known before the forecast and holdouts that respect seasons or entire series.
