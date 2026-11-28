# Independent review of the last-challenge study

The historical RC5 handoff identifies the archive used for the original study audit. To review this public-edition candidate, record its ZIP checksum and start with the replay as a reader. Andrew retains the publication decision.

## Start with the at-bat

Before opening the result, identify the score, inning/half, outs, runners, count, original call, and Pittsburgh’s remaining challenge. Select each answer on a fresh page using a keyboard and a narrow viewport. Check that choosing a hypothetical response reveals the forecasts, and that a separate action reveals Gonzales’s actual choice and the umpire’s ruling. A source title, link label, location plot or quoted account can spoil the ruling as readily as the result text can.

Trace the Gameday row and prior challenge inventory independently. Verify the actual result, what the remaining at-bat produced and what Pittsburgh subsequently observed. Any estimate of an alternative game path must be identified as such.

## Reproduce the two estimators

1. Rebuild game membership from the published sources and match the raw checksums. Split by whole game and official completion date. Confirm the case-day training rows all predate the case and that neither Pittsburgh’s ruling nor its later pitches entered a case-day feature, model or smoothing prior.
2. For the immediate decision, distinguish official reviewed attempts with one challenge left from all called pitches. Reconcile wins, losses, denominators, status at the current pitch, and the comparable hitter/count group. A rate among elected challenges is conditional on players’ decisions to request review.
3. For the alternative, begin only from an unchallenged adverse take when the affected team still had its last challenge. Check that the current pitch and any earlier pitch cannot count as a later event. Include both halves of the inning, later innings through the end of regulation, and games with no opportunity. A final failed challenge before a better opportunity matters. Check missing/inferred labels and games without ABS.
4. Independently value ball versus strike at the current count and pitch state. A third strike costs an out and can end the inning. Ball four can force home a runner. Compare values from the same club’s perspective in either role. A tied published run swing is insufficient for a strictly better opportunity.
5. Freeze estimates using the information cutoff displayed on the card. Recalculate predicted and observed rates, Brier score, calibration and grouped uncertainty on the later-game holdout. Separately examine forecasts near the actual case. An excellent summer fit cannot retroactively establish the performance of an April estimate.
6. Perturb only the model-dependent labels on unchallenged pitches. Check the probable-event rates, eligible denominators, score ranges, and no-opportunity endings under at least two alternative border assumptions. Preserve adjudicated outcomes on official attempts.
7. Open the operator kit offline. Check the home and research-directory treatment against the evidence. Payoff, retention and football should still open and work.

Distinguish three questions in the review verdict. Is the historical replay accurate? Are the two reported probabilities supported for their stated reference groups? Does the available evidence support a recommendation for a specific player? Give each underlying reason and the smallest input that reproduces any discrepancy. Record whether the evidence came from a refit, a raw-source reconstruction, or recalculation from compact frozen rows.

## Commands and checkpoints

**Checks in the public kit.** From the extracted root, use the Python 3.12 environment from the [runbook](../../RUNBOOK.md). The first command verifies the package. The second reconstructs Gonzales’s game using its bounded case evidence. The ordinary code suite includes the case, the three-game qualification sample and small model and outcome fixtures. These checks run without the season ledgers.

```powershell
& $py tools/verify_package.py .
& $py labs/abs_challenges/forecast_study/replay_case.py
& $py -m unittest discover -s tests -p 'test_abs_*.py' -v
```

**Optional season checks.** Follow the [upstream data and local rebuild guide](../../labs/abs_challenges/forecast_study/DATA_ACCESS.md) to obtain authorized inputs and build the two ledgers in your separate research folder. In the same PowerShell session, `$takes` and `$landmarks` are the two file paths from that guide. The following independent check reconciles every eligible spring pass against its endpoint and compares the resulting counts with the saved reference. For the full refit, use the model command in that guide.

```powershell
& $py review/rc5/replay_comparable_waits.py --takes $takes --landmarks $landmarks --check
```

| Independent question | Expected checkpoint |
| --- | --- |
| Were the source observations or labels lost? | 2,422 retained games, 366,426 takes, 95,251 passed last-challenge landmarks. The independent reconstruction matched every landmark key, nominal target and sensitivity label. |
| Were both decision estimates reproduced with the right clock? | 42.315% for an elected challenge and 39.327% for a later qualifying call after a pass. The independent reconstruction matched both case estimates and April sensitivity estimates. Across 2,276 game-by-split-by-question aggregates the largest difference for displayed forecast sums or losses was less than 0.000000001. |
| How much evidence supports Gonzales’s comparison? | April challenge cell 12/33, future-comparison cell 45/113 from 60 games. On the later test, 48/120 official attempts won and 139/479 comparable passes led to the modeled opportunity. The observed later opportunity rate is 10.3 points below the displayed case forecast. |
| Could a higher run value alone get counted? | On the observed game path 12 of 27 later Pittsburgh-adverse takes carried a larger swing than the original 0.12. Zero met the correctability condition. All 27 later calls were unchallenged, so their correctness is inferred. [Actual case trace](../../labs/abs_challenges/forecast_study/case.json) |
| Does the waiting chart follow the opportunity across roles? | Reconstruct 33, 103 and 139 cumulative qualifying events by the ends of innings 7, 8 and 9, all divided by 479. Among 139 first opportunities, 78 occurred while batting and 61 on defense. Another 138 passes ended at loss of the final challenge and 202 reached the end of regulation without a qualifying call. |
| Could unavailable measurements affect what the reader sees? | Alter only the featured ruling or location in a disposable copy. The forecast inputs must stay fixed; the historical reveal may change or the source reconciliation may reject the copy. Examine the page before choice, after choice and after revealing the result, including text alternatives and keyboard focus. |

Use the independent scripts under the audit handoff’s evidence directory to repeat the separate target reconstruction and group-level reconciliation. They do not import the production estimators. Record your runtime, input digests, units and any raw-source changes in the returned review. An independent numerical replay can establish that the estimates are reproducible while still finding inadequate evidence for using either estimate as individual action advice.
