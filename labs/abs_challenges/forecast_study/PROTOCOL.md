# Can a team find a better call later?

Nick Gonzales faces a called third strike on April 10, 2026. Pittsburgh has one ABS challenge left. A successful challenge can extend this at-bat and leave the challenge available. An unsuccessful challenge spends it. A later opportunity belongs to Pittsburgh whether its hitter, catcher or pitcher could challenge.

## What the page should estimate

| Question the reader sees | Observations that can answer it |
| --- | --- |
| How likely am I to win this challenge? | Prior official attempts with one challenge left. Compare a hitter in a similar count with a simple historical rate. Only an attempted challenge has an official verdict. A player’s own view of this particular pitch is additional information. |
| How likely is a better opportunity to come? | Start on an adverse called pitch the team passed with one challenge remaining. Follow that same club until a strictly more valuable, apparently correctable pitch, loss of the last challenge, or the end of regulation. A team that never finds a better opportunity contributes an observed zero. |

The two probabilities can both be high. They refer to different events, do not have to sum to one, and cannot by themselves decide which choice maximizes the chance of winning. After an observed challenge the pitch sequence can change. A later call on the observed game path cannot establish how the game would have unfolded after the unchosen action.

## Define value before fitting

For each adverse call, compare the two legal next states if it is ruled a ball or a strike. Use expected runs for the rest of that half-inning and count any immediate run forced home. A called third strike costs an out. With two outs it ends the half-inning. A change from ball four can affect the batter and forced runners. Express the swing from the challenging team’s perspective, including runs prevented on defense. A later call must have a **strictly larger** swing than the current pitch. Use the same frozen run-expectancy scale for earlier and later pitches. Ties at its published precision do not qualify.

## Keep the clock honest

- The case-day forecasts may use only games completed before April 10. The example game, its ruling and all later plays are reserved for the reveal. A separate model with more season history may be tested and labeled separately.
- Give the same held-out games to the simple benchmark and any more complex model. Keep both teams and every related landmark from a game in the same split. Quantify sampling differences by game.
- Show how many games and opportunities support the probabilities readers actually see. Score the **exact early estimators**, including the comparable count, late-inning or opportunity-value groups where data permit. Report observed rates, average predictions and Brier error. A benchmark earns a place when it holds up better than a more complex fit.
- Use original call and the state visible at the plate as predictors. Reserve final pitch classifications, Statcast coordinates, ABS verdicts, full-game totals and subsequent team actions for outcome construction and verification. A pitch whose player saw it as close is a selected opportunity. The model cannot recover that private perception.
- Keep official rulings on attempted challenges. An unchallenged pitch has an inferred label. Repeat the future-opportunity calculation under narrower and wider tracking boundaries while preserving official verdicts. Report how that changes the probabilities and observed outcomes.
- Record missing feeds, games without ABS, missing coordinates and incompletely observed games. A missing observation is different from a completed game in which no better call arrived.

## Decide where the case belongs

The replay can teach the decision even when a historical probability is too uncertain for a headline. Feature it on the homepage only if the later-game test supports both displayed estimates for their stated populations. Consider calibration near the example, improvement or parity with simple forecasts, sensitivity to inferred labels and the amount of comparable evidence. If one estimate falls short, show readers what failed and keep the replay in the study collection.

[MLB challenge rules](https://www.mlb.com/news/ball-strike-challenge-system-2026) · [Baseball Savant opportunity and run-value definitions](https://baseballsavant.mlb.com/abs-metrics-documentation)
