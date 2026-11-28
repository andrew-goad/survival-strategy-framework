# If I pass on this pitch, how likely am I to see a more valuable correctable call later?

You are Pittsburgh’s Nick Gonzales in the top of the seventh at Wrigley Field. The Pirates lead 2–0, one out, nobody on. The 0–2 pitch gets called strike three. Pittsburgh has one challenge left. A successful review keeps the at-bat alive and preserves the challenge for the entire team. [Make your choice before seeing the ruling](../../docs/showcase/abs-replay.html) · [Get the data for a season refit](forecast_study/DATA_ACCESS.md)

## Two probabilities for one choice

The first forecast asks how often a batter in a comparable situation wins an **attempted** last challenge. Only pitches that a player elected to challenge have an official verdict. The second starts with a pitch the team actually passed up. It estimates how often a later call offers **more expected runs** and is correctable before the last challenge is spent or regulation ends. Either a later Pittsburgh batter or a Pittsburgh player on defense can find that opportunity.

The weighting of an at-bat comes from the change in expected runs over the remainder of its half-inning. A ball here would take the count to 1–2, worth 0.22 expected runs with one out and nobody on. A strikeout would leave two outs and nobody on, worth 0.10. The potential swing is **0.12 runs**. A later call worth exactly 0.12 fails the strict “more valuable” test. [Frozen study definitions](forecast_study/PROTOCOL.md)

The two percentages are inputs to a decision. A win preserves the team’s option to challenge again. A loss spends it. The value of a later chance also depends on its size, whether someone recognizes it, and whether that challenge succeeds. The reader can compare those tradeoffs without pretending to know how the game would have unfolded after an unchosen action.

## What the forecasts earned

Using games completed before April 10, the fitted estimates were **42.3% for winning a chosen challenge** and **39.3% for finding a later, strictly more valuable correctable call after passing**. The first estimate drew on 12 wins in 33 comparable attempts. In 120 comparable attempts in later games, 48 won, or **40.0%**.

The forecast about waiting tells a different story. Among 479 comparable passes tested April 11–May 31, 139 led to a better opportunity, or **29.0%**. Its 39.3% forecast was 10.3 percentage points high. The simpler inning-only model predicted 36.5% and had less error in this group even though the displayed model performed better across the full holdout. This is an example of why a portfolio-wide improvement can fail at the decision a reader actually faces. [Scorecard, sources and runnable PowerShell](forecast_study/README.md)

## Evidence and replay

This study reconstructs the April decision retrospectively from final public records. Games used for the April estimates ended before April 10, 2026. Later games test those frozen estimates. Tracking geometry helps label missed calls after the fact. Score, inning, count, base occupancy and challenge inventory belong to the information available at the call.

[Study protocol](forecast_study/PROTOCOL.md) · [Pitch-feed reconciliation and the Tampa Bay example](PITCH_DATA_CHECKS.md) · [Independent audit instructions](../../review/rc5/AUDIT.md) · [MLB rules](https://www.mlb.com/news/ball-strike-challenge-system-2026) · [Baseball Savant opportunity definitions](https://baseballsavant.mlb.com/abs-metrics-documentation)
