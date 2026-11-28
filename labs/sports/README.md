# The scoreless clock

How long does a Thanksgiving NFL game stay 0–0? This lab follows all 35 completed NFL regular-season games played on U.S. Thanksgiving Thursday from 2015 through 2026. Thirty-one recorded their first score in the first quarter. Four were still scoreless at the whistle. The median time to the first score was 5 minutes 34 seconds of game time.

### One game, two views

Buffalo and Kansas City ended the first quarter 0–0 on November 26, 2026. In the first-quarter analysis this game contributes 900 seconds of observation and an event indicator of zero. In the full record, James Cook's five-yard rushing touchdown put Buffalo ahead with 14:32 left in the second quarter. That makes 928 seconds to an observed first score. Buffalo won 13–10. The full scoring record resolves all four censored games in the second quarter. [NFL gamebook](https://static.www.nfl.com/image/upload/v1795753954/gamecenter/abbf321b-4feb-11f1-abca-2c54536568a9.pdf) · [Buffalo Bills scoring summary](https://www.buffalobills.com/game-day/2026/reg-week12/chiefs-at-bills/scoring-summary)

### Use the framework

From the repository root, run the following commands in PowerShell or a terminal. Each command creates a new output directory.

```powershell
python labs/sports/build_study.py --output football-rebuild
./Run-Showcase.ps1 -Lab YourQuestion -Config ./labs/sports/question.json -Data ./labs/sports/cohort.csv -OutputDirectory ./runs/football-q1
./Run-Showcase.ps1 -Lab YourQuestion -Config ./labs/sports/full-game-question.json -Data ./labs/sports/full_game_reveal.csv -OutputDirectory ./runs/football-final
```

The analysis CSV has three columns. `game_id` identifies one game, `seconds_observed` measures elapsed game-clock seconds, and `scored` is 1 when either team scored within the observed period. The chart displays minutes. The endpoint counts any official first score, including defensive touchdowns. The Carolina–Dallas game in 2015 began with an interception return for a touchdown. The elapsed time uses the scoring-summary clock at the awarded score. Reversed plays do not qualify. A score entered at Q1 0:00 belongs to the first quarter; a score at Q2 15:00 belongs to the second, even though their elapsed seconds coincide. NFL regulation quarters run 15 minutes. [NFL rulebook, Rule 4](https://operations.nfl.com/the-rules/nfl-rulebook/)

Read `full_game_reveal.csv` to inspect the separate full-game outcomes. Keep those later observations out of the first-quarter input. The second PowerShell command pairs the full record with its full-game observation rule. Both questions inspect the same 900-second horizon. All 35 games get an event in the complete record, while the scoreless share at 900 seconds stays 4/35. The public study includes no pregame model predictors.

### Source and scope

`game_facts.csv` is the compact evidence table. Each row carries the matchup, final and first-quarter scores, first scoring quarter, scoring-summary clock, scoring team and score type. `sources.json` lists 12 ESPN day scoreboards, 35 game summaries and independent NFL references. November 26, 2026 is the latest game date. The cohort includes two games in 2020, when Baltimore–Pittsburgh moved off Thanksgiving Day, and three in each other covered year. The date filter uses the U.S. Eastern date of kickoff, including evening games whose UTC date falls on Friday. [NFL schedule](https://www.nfl.com/schedules/2026/by-week/week-12) · [NFL’s 2020 schedule update](https://www.nfl.com/news/ravens-steelers-game-on-wednesday-maurkice-pouncey-on-covid-list)

Fetch the same Thanksgiving dates from ESPN and recheck game identity, completed status, scoring order, quarter scores and final totals before writing a new directory. Compare the normalized source digest in `receipt.json` against the bundled digest before interpreting changes.

```powershell
python labs/sports/build_study.py --fetch --output football-refreshed
python -m unittest discover -s tests -p test_sports.py
```

Holiday scheduling and recurring teams affect the mix of games. The result describes this twelve-season cohort. A different scheduling population, event definition or observation window asks a different question.
