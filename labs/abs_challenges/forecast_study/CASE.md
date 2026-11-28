# One challenge left at Wrigley Field

Nick Gonzales is batting for Pittsburgh on April 10, 2026. The Pirates lead the Cubs 2–0 in the top of the seventh. One out, nobody on, count 0–2. Home-plate umpire Roberto Ortiz calls Caleb Thielbar’s four-seamer strike three. Pittsburgh has one challenge left. The catcher, Joey Bart, had won a challenge against Alex Bregman and lost one against Matt Shaw in the sixth. A successful challenge keeps the resource available to either Pittsburgh’s batters or its defense later in this game. [Official Gameday](https://www.mlb.com/gameday/824695/final/play-by-play)

With the strikeout, the next hitter would come up with two outs and the bases empty, a state worth **0.10 expected runs** for the rest of the half-inning in the historical table. A reversal takes Gonzales to 1–2 with one out, worth **0.22 expected runs**. The potential gain is **0.12 expected runs**. This average measures the value of the count and out change. It is available before the review and uses no knowledge of the eventual at-bat. [Historical run-expectancy table](https://tangotiger.com/images/uploads/re288_recursive.png)

## What happened

Gonzales started to signal, tried to withdraw the request, and Ortiz proceeded with the review. MLB reported the pitch **1.3 inches outside**. The call was overturned. Gonzales saw four more pitches, then flied out to Ian Happ. Pittsburgh kept its last challenge throughout the game and won 2–0. The official pitch is game 824695, plate appearance 49, pitch 4. [MLB account of the decision](https://www.mlb.com/pirates/news/nick-gonzales-tries-to-take-back-abs-challenge-but-wins-anyway) · [Official game feed](https://statsapi.mlb.com/api/v1.1/game/824695/feed/live)

What became of the saved challenge? Of **87 later pitches**, 27 were called against Pittsburgh with the resource available. Its players passed on all 27. Twelve would have been worth more than 0.12 runs **if the call had been wrong**. The tracking estimate supported all 27 original calls. The largest potential swing arose on a full-count pitch to Carson Kelly, with two outs and a runner on first in the bottom of the eighth. Its ball call carried 0.44 runs of potential, but the tracking estimate put it 2.21 inches outside the zone. Pittsburgh made no later official challenge. This replay found zero higher-value, apparently correctable pitches on the observed path. A pass on the original strike three would have ended Gonzales’s at-bat immediately, so the unchosen path remains unknown. [Pitch evidence](case-evidence.csv.gz) · [Case result](case.json)

## What supports the reconstruction

- The official game feed supplies the pitch sequence, initial and final calls as reconstructed from ABS rulings, the batter and pitcher, and end-of-game challenge counts. Chicago threw 151 pitches and Pittsburgh threw 147. All 298 matched their Statcast game, plate-appearance and pitch-number keys. Both teams’ final challenge counts reconciled.
- Baseball Savant defines the 2026 pitch coordinates at the middle of the plate, from the catcher’s perspective. The featured ball’s center was 0.9344 feet horizontally from center and 2.2109 feet high. The recorded lower and upper edges were 1.5396 and 3.0506 feet. A 17-inch-wide zone and an assumed 1.45-inch ball radius give **1.262 inches outside**, consistent with MLB’s rounded measurement. This location belongs to the retrospective replay. The pitcher or batter could not consult it before deciding. [Statcast field definitions](https://baseballsavant.mlb.com/csv-docs)
- A passed pitch has no official replay verdict. The nearest of the 27 later Pittsburgh pitches was 1.39 inches from the model’s zone boundary. Shifting the boundary 0.10 or 0.25 inch in either direction leaves the case result unchanged. The model treats greater value as strictly greater at the historical table’s published hundredth-of-a-run precision. Two later calls tied at 0.12. [Value function](value.py) · [Outcome definition](targets.py)

## Replay the case

The first command reconstructs the published result from the bundled game ledger and checks every field in the JSON. It requires Python 3.12 and its standard library. For a fresh source rebuild, save the official game feed as `824695.json` and download the cited 2026 Statcast file. The second command checks the pitch joins against the source and writes the ledger and case to a new directory. [Game feed](https://statsapi.mlb.com/api/v1.1/game/824695/feed/live) · [Statcast season archive](https://github.com/sportsdataverse/sportsdataverse-data/releases/download/mlb_statcast/mlb_statcast_2026.csv.gz)

```powershell
python labs/abs_challenges/forecast_study/replay_case.py
python labs/abs_challenges/forecast_study/replay_case.py --feed 824695.json --tracking mlb_statcast_2026.csv.gz --output gonzales-source-replay
```

The reviewed Gameday response SHA-256 was `40f272c61d75006700ba794df212f993a30da81b1fb67acd955b95829f5a44c1`. The season Statcast archive SHA-256 was `aca948e85c7daa0759d0b2e119fd913dd2cc89e8b78323a4727a252cabbf702a`. The uncompressed joined CSV SHA-256 was `19bca4748122ba50104e8f2a6e6a4235f37337954e397c2d9c7b50a4650308e9`.
