# Would you spend Tampa Bay’s last challenge?

**Observed game, retrospective qualification.** Tampa Bay and the Athletics were tied 1–1 in the top of the seventh on September 15, 2026. One out, bases empty, first pitch to pinch-hitter Tommy White. The umpire called a ball. Catcher Liam Hicks and pitcher Cam Booser had one team challenge left. A successful challenge would preserve it. A failed challenge would spend it. [MLB game record](https://statsapi.mlb.com/api/v1.1/game/822925/feed/live)

**What was at stake?** A reversal changes the count from 1–0 to 0–1. In Tom Tango’s published historical run-expectancy table, those states are worth 0.30 and 0.24 expected runs to the offense with one out and nobody on. The difference is about **0.06 runs**. Applying Savant’s illustrative 0.20-run cost of a lost challenge puts the break-even confidence near **77%**, calculated as 0.20 ÷ (0.20 + 0.06). The values are rounded historical estimates. An analyst estimating winning chances in a tied seventh inning would also account for score, home field and inning. [RE288 table](https://tangotiger.com/images/uploads/re288_recursive.png) · [MLB challenge valuation](https://baseballsavant.mlb.com/abs-metrics-documentation)

**What happened?** Tampa Bay passed. The tracking estimate puts the baseball’s nearest edge about 2.86 inches outside the zone. The ball call stood, and White grounded out on the next pitch. In the bottom of the ninth, the game was still tied. Junior Caminero led off with the bases empty and Tampa Bay still had one challenge. The first pitch was called a strike. Its estimated edge was 2.06 inches outside the zone. Changing 0–1 to 1–0 with *nobody out* is worth approximately **0.08 runs** on the same historical table (0.55 minus 0.47). Tampa Bay also passed on this call. Caminero homered on the third pitch. No ABS review took place on either pitch. The projected 0.08 runs measures the value of changing the count at that instant. The home run belongs to the sequence that actually occurred. [MLB game record](https://statsapi.mlb.com/api/v1.1/game/822925/feed/live) · [Statcast field definitions](https://baseballsavant.mlb.com/csv-docs)

The sample thus contains one observed sequence in which the team kept its last challenge and later encountered a **higher-value, apparently correctable** call. Both the later batter’s opportunity and the earlier catcher’s opportunity belonged to Tampa Bay. A model predicting the wait would need to follow the team across both halves of an inning. The later pitch’s location and result became available after Hicks’s decision.

## What the feeds support

The first three games listed in the September 15 MLB schedule supplied six team-games. Each ended in regulation. The count of pitches thrown by **each team** matches its official box score. Both teams’ successful and unsuccessful challenges, and their remaining inventory, match the final game feed in every game. An ABS review can appear on a pitch or on the enclosing plate appearance when a review ends it. An overturn requires reversing the *final* pitch code to recover the initial adverse call. [MLB schedule](https://statsapi.mlb.com/api/v1/schedule?sportId=1&date=09/15/2026)

| Game | Pitches | Overturned / confirmed | Presumed passes with inventory |
| --- | ---: | ---: | ---: |
| LAD at CIN | 281 | 0 / 3 | 127 |
| ATH at TB | 225 | 1 / 1 | 111 |
| CWS at CLE | 319 | 7 / 3 | 169 |
| **Total** | **825** | **8 / 7** | **407** |

Of the 451 called balls and strikes, 29 went against a team already out of challenges and 15 were challenged. The other 407 are presumed passes. All participating pitchers were listed as pitchers. A time-stamped feed of ABS technical outages would be needed to certify eligibility on each pass. A generic on-field delay in LAD–CIN did not identify an ABS outage. The 374 remaining pitches, including swings and balls put in play, are retained in the export. [MLB eligibility rules](https://baseballsavant.mlb.com/abs-metrics-documentation)

**Challenge verdicts and tracking estimates.** The Gameday location fields with a 17-inch zone and a 1.45-inch ball-radius approximation agree with 11 of the 15 reviewed calls. Using the separately sourced 2026 Statcast Search middle-of-plate coordinates and ABS batter bounds agrees with **15 of 15**. All 825 rows joined on game, plate appearance and pitch, with batter, pitcher, inning and pre-pitch count checked. The Statcast geometry flags **13 of 407** presumed passes as potentially correctable, including **six of 123** with exactly one challenge left. A ±0.10-inch sensitivity band around the boundary contains none of the 407 presumed passes. Precision on 15 selected attempts leaves uncertainty for passed pitches and for other parks, dates, players and equipment conditions. The live player did not see the retrospective tracking estimate before choosing. [Statcast CSV dictionary](https://baseballsavant.mlb.com/csv-docs)

**League context.** MLB’s 2026 regular-season leaderboard reports **10,557 attempts** and **5,686 overturns** (53.9%). Batters won 2,328 of 4,765 attempts. Fielders won 3,358 of 5,792. That percentage answers what happened when a player *did* challenge. The prospective question also needs the opportunities both sides declined. [2026 MLB leaderboard](https://baseballsavant.mlb.com/leaderboard/abs-challenges?challengeType=league&level=mlb&season%5B%5D=2026&gameType%5B%5D=R)

**Season reconciliation.** We separately retrieved all 2,430 final MLB regular-season game records. The 2,426 games with challenge counters sum to **10,558 attempts, 5,686 overturns and 4,872 confirmed calls**. The four without counters were the two Mexico City games, the Field of Dreams game and the Little League Classic. MLB identifies all four as venues without ABS. One additional confirmed call remains in the summed game counters relative to the leaderboard. The cause is unresolved. Both source totals are preserved for the next audit. [Game-level CSV](sample/season/season-game-totals.csv) · [Reconciliation](sample/season/season-reconciliation.json) · [MLB venue guidance](https://www.mlb.com/news/abs-challenge-system-mlb-2026)


## What would qualify a forecast

Define a landmark as an adverse called pitch with exactly one challenge available. Use the count, outs, occupied bases, inning and score as known at the call. Challenger role and the team’s preceding inventory are observable. Exact tracked location, the ultimate ruling and later team actions are reserved for building and checking outcome labels.

Define the event as the first later presumed-eligible pitch to the same team, in either half, with an inferred incorrect call and a strictly higher predeclared ball-versus-strike run value. A failed challenge spends the last resource and competes with reaching that event in the observed game. Regulation ending without a later event is a distinct observed outcome. Conditioning on games where a later challenge happened would exclude precisely the cases the catcher needs to consider. Earlier challenges can change the count or subsequent play. A replay under the observed strategy cannot establish what would have followed a different strategy.

A forecast needs broader validation of per-pitch eligibility, tracking estimates against actual rulings across park/date strata, and consistent run values for all count/base/out states. Develop a simple inning-and-inventory benchmark on early games, then evaluate predictions on untouched later **games** with counts, uncertainty and calibration. Verify that timing or other covariates improve on that benchmark before featuring a probability. This case remains in the research collection.

## Reproduce the sample

All commands use Python’s standard library. Run from the repository root. The first command checks the archived pitch-level joins offline. The second rebuilds the Gameday data from MLB into a fresh directory. Each output directory must be new or empty.

```powershell
python labs/abs_challenges/check_tracking.py
python labs/abs_challenges/qualify.py --output abs-game-check
```

For a fresh tracking join, download the 2026 sportsdataverse mirror of Statcast Search to a working directory and use the following command. The archive contains multiple competition types. The three regular-season game IDs determine this extract. The archived season CSV.gz used here has SHA-256 `aca948e85c7daa0759d0b2e119fd913dd2cc89e8b78323a4727a252cabbf702a`. The 21 selected fields retain pre-pitch state and tracking inputs. [Mirror and source description](https://py.sportsdataverse.org/docs/mlb/reference/loaders/other) · [2026 CSV.gz](https://github.com/sportsdataverse/sportsdataverse-data/releases/download/mlb_statcast/mlb_statcast_2026.csv.gz)

```powershell
python labs/abs_challenges/check_tracking.py --source mlb_statcast_2026.csv.gz --pitches abs-game-check/pitches.csv.gz --output abs-tracking-check
```

The season counter check requests a small final-counter record for each completed regular-season game, including extra innings, and caches those records to resume a run. It reports differences from the published leaderboard explicitly. The three-game pitch reconstruction above covers regulation only.

```powershell
python labs/abs_challenges/check_season.py --cache abs-season-cache --output abs-season-check
```
