# RC4 review record

The five corrections below address the exact cases supplied with Andrew’s RC3 handoff. The companion ZIP contains the original auditor’s evidence, the source patch, rerun receipts and desktop and phone captures. Run the checks on a clean extraction. Use the [review prompt](../AUDIT_PROMPTS.md) to challenge each claim independently.

| RC3 observation | What RC4 must demonstrate | How to repeat it |
| --- | --- | --- |
| Single-model fitting accepted a renamed copy of follow-up. Held-out concordance rose from 0.6051 to 0.9689. | Both predictive entry points reject outcome copies. Fitting with legitimate entry measurements succeeds. The rejection preserves earlier output. | Use the two PowerShell routes in [the input regression driver](replay_input_controls.py). |
| Failures tied with censoring received the post-jump weight. | Hand calculation gives weights 1, 3, 0 and Brier error 1/3 at 0.50 versus 1/4 at 0.75. Fresh day-30 Brier scores for KM, Cox, AFT and forest are 0.22253, 0.21444, 0.21454 and 0.23644. | Run [the numerical check](check_ipcw.py) and compare the [device estimates](../../labs/your_question/example-results/result.json) with the independent audit. |
| A cohort that reached one-half at day 12 had a reported median of 300 or an unavailable median. | Both 24-ticket fixtures return 12. In the 25-ticket controls the first 12 events leave 13 still event-free, so a later crossing or an unavailable median is correct. | Replay both source fixtures and the above-half controls with [the input regression driver](replay_input_controls.py). |
| A forecast report could overwrite a source ledger. | Both forecast helpers reject a destination that aliases a source. The successful original-archive replays reproduced both reference JSON files byte for byte. | Run the alias tests, then check the [original ZIP and member identities](fresh-msbf-refits.json). Full historical refits require the three owner-held synthetic ledger archives. |
| The earlier Treasury cutoff picked up a later exit en route to the workbench. | The 2023 path preserves 23 spells, 22 exits and a 372-interval censored spell. The later path preserves 25 exits in 25 spells and that spell’s 537-interval exit. At interval 20 the respective estimates are 4/23 and 4/25. | Select each cutoff, export both files and run the [Treasury guide](../../labs/treasury/README.md). Compare the resulting native risk tables against the independent dates. |

A separate phone-width check opened the 2023 Treasury study and loaded a local ticket file. The workbench removed the Treasury identity from the address, exported the uploaded four-ticket cohort and its March 2025 definition, and showed two thirds still unresolved at day 10. Reloading starts the default workbench because local files are held only in the current page.

## Opening exhibits

The [independent opening check](check_leads.py) derives both outreach lists from customer-level inputs and reconciles the merchant figures to the frozen holdout receipts. Run `python review/rc4/check_leads.py` from the kit root and compare with [the recorded output](lead-evidence.json). Running `python review/check_forecast_receipts.py labs/msbf_forecast` checks another 76 aggregate relationships.

- On day 30 the manager knows the financed advance is still outstanding and can see the posted repayments. The calibrated pace model projects 1,872 payoffs, against 1,576 observed by day 60. The historical 50% forecast comes closer to the aggregate count but gives every advance the same score. Calibrated pace reduces the account-level probability error from 0.2500 for that benchmark to 0.0733. The 3,157 scenario paths represent 2,464 synthetic merchants.
- The 250 customers with highest attrition risk and the 250 with largest modeled onboarding improvement share no IDs. The two lists have projected average changes of +0.37 and +14.56 percentage points in 12-month retention. A prospective pilot needs randomized outreach and comparison customers to measure the actual effect.

The independent NFL parser recovered the earliest later offensive snap, clock and field position for all 6,012 eligible decisions. The [held-out reconciliation](football-reconciliation.json) checks both outcomes and all three benchmarks/specifications from the exported rows. The MLB pitch check estimates passed calls from tracking. Its three-game sample and a difference of one confirmation between two official season summaries explain why the last-challenge forecast remains a research question.

[Fourth-down study](../../labs/fourth_down/README.md) · [MLB feasibility study](../../labs/abs_challenges/README.md) · [Validation record](../../VALIDATION.md)
