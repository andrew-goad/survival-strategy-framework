# Independent review of the private successor

For RC5, start with the [Gonzales replay audit](rc5/AUDIT.md). Rebuild both April forecasts and the later-game comparison, trace the team’s inventory through the actual game, and test the reveal on phone and desktop. The current handoff includes a patch from the sealed RC4 candidate.

## Retained RC4 acceptance tests

Start from a fresh extraction. Verify the operator ZIP against the external SHA-256 and run `python tools/verify_package.py .`. The companion handoff contains the patch against the sealed RC3, result receipts and phone/desktop captures. The five original reproductions and their provenance are in Andrew’s independent RC3 audit packet. Work on disposable copies and record environment, commands, input digests and actual outputs. Andrew retains the publication decision.

## Review 1 · Numerical accuracy and safe reuse

Install the pinned analytical dependencies from [the run guide](../RUNBOOK.md). Run the full test suite, then repeat the supplied counterexamples through ordinary entry points. Compare the result to an independent implementation or hand calculation. Report a finding if a successful command can install an incorrect result.

| Counterexample | Acceptance test |
| --- | --- |
| Predictors containing the answer | Add a renamed duplicate of eventual follow-up, the event flag, or a numeric ID to the 180-device input. Try both `-Fit` and `-CompareModels`. Both reject it before installing output. A legitimate predictive feature, descriptive mode and existing successful results still work. Check the actual input with its supplied ID spelling. |
| Events and censorings at the same time | With training times (2,2,2,2,5), event flags (1,1,0,0,1), and test observations event at 2, followed beyond 3, censored at 2, the weights at horizon 3 are (1,3,0). Constant survival predictions .50 and .75 score 1/3 and 1/4. Check the held-out device Brier score, dynamic AUC, and retention weights against the independent sources. Distinguish changed scores from changed predictions. |
| Median at 50% | Run both supplied 24-subject fixtures and a close control that stays genuinely above one half. The exact crossings give 12. The close control keeps its later crossing. Reconcile the displayed and native results and all retained study medians. |
| Output filename aliases an input | On disposable ledgers, target each input with the output path in both optional day-30 commands, including the larger command’s endpoint CSV. Check the exit code and SHA-256 of **every original**. Repeat with equivalent paths and a valid separate report. |
| Treasury cutoff handoff | Select December 2023, open the workbench and export both downloads. Rerun through PowerShell. Check 23 spells, 22 observed exits, the long spell censored at 372 quote intervals, and 4/23 still inverted at interval 20. Repeat for November 2026, with 25 completed spells, the long spell ending at 537, and 4/25 at 20. Change the horizon and use the browser’s Back/Forward buttons. Replace the dated preset with the four-ticket CSV and matching question. Check the address stops identifying the Treasury preset, the exports match the ticket inputs, and refresh cannot resurrect a stale Treasury cutoff. |

## Review 2 · Decision evidence and readability

Open the home page at 390 pixels wide and on a desktop. Start without opening the methods. Identify the decision, the person making it, the information available, the benchmark, and what is still unknown. Try each choice, reveal the outcome, and repeat without refreshing. Use keyboard navigation, the offline package and the reader’s own input path.

- In the held-out synthetic merchant study, reconcile 1,576 payoffs among 3,157 paths at day 60. Rebuild predicted totals, calibration and probability error from the saved receipts. Compare the simple and expanded forecasts at both horizons and in the smaller holdout. Check that outcomes are concealed until requested and measured units are paths rather than dollars. The three original daily source ledgers are needed for a full refit.
- In the original synthetic retention demonstration, independently select 250 of the 1,875 eligible customers under each rule. Reconcile overlap and scenario means. A list produced by a model can be piloted. Additional retention caused by outreach requires treatment and comparison outcomes.
- Verify that the matched merchant denominator changes the direction of the day-120 comparison and that the short Dexter example can be understood without revealing names. Confirm that optional timing exercises do not crowd the two decisions off the opening screen.

## Review 3 · New sports research

For football, verify source seasons, eligible fourth downs, regulation cutoff and play-by-play reconstruction in the research guide. Trace the example game from snap to final possession. Score the prespecified clock-and-timeouts benchmark alongside the challenger on games in later seasons. Check calibration, uncertainty and support in relevant late-game subsets. The observed action supplies one outcome per play. A return-possession probability alone cannot establish the best win-probability decision.

For baseball, verify the scope and inventory reconstruction against official game and pitch records. Distinguish a player’s eligible take, an attempted challenge, original versus final call, and the opportunity cost of a lost challenge. Only a later-game evaluation with complete opportunities can support a claim about saving the last challenge for a better future pitch. State which labels are authoritative, which are approximations and which remain missing.

Return **ready**, **hold**, or **inconclusive** for a named dependency. For each exception, include the smallest reproducing input, expected result, actual result and affected claim. Record each independent rerun separately from inspecting a previously generated receipt.
