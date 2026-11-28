# When does a funded advance pay off?

A business receives money up front and pays back a share of its sales. Two businesses can agree to the same terms and finish paying on different days. This study follows the money until the balance reaches zero. It also asks why a tougher economy can look better on paper when fewer businesses qualify for financing.

## Run the exhibit

From the repository root with Python 3.10 or later, run this PowerShell command. The six pinned inputs are included. The calculation uses the Python standard library and runs offline.

```powershell
python labs/msbf/payoff_lab.py --output-dir msbf-run
```

Open `msbf-run/reference-result.json` for the full tables. `msbf-run/msbf-data.js` carries the identical object into the offline browser exhibit. Compare your result with the [reference receipt](reference-receipt.json). To repeat the data checks and counterexamples, run:

```powershell
python -B -m unittest discover -s tests -p test_payoff_lab.py -v
```

## Start with the denominator

| 25,000-merchant study at day 120 | Baseline still outstanding | Recession Energy still outstanding |
|---|---:|---:|
| Every financed merchant in each scenario | 176 / 3,337 (5.27%) | 43 / 1,005 (4.28%) |
| Same merchants financed in both scenarios | 36 / 1,005 (3.58%) | 43 / 1,005 (4.28%) |

The first row describes the two portfolios actually financed. The second compares the same merchants across paths. The direction reverses when the denominator is held constant. The endpoint extract contains a blank when a scenario supplied no financing. Those applicants contribute to the acquisition story and have no repayment history in that scenario. Open balances on day 120 remain outstanding at that cutoff.

## Follow two repayment paths

The smaller **750 · Local GUI Take 4** study publishes exact payoff days for its 35 jointly financed merchants. Of 115 Baseline and 35 Recession Energy funded merchants, 34 had identical principal, total contractual repayment, remittance rate, payback multiple and collection horizon across both scenarios.

| On the 34 matching contracts | Baseline | Recession Energy |
|---|---:|---:|
| Paid by days 30 / 60 / 90 / 120 | 11 / 25 / 32 / 34 | 11 / 25 / 31 / 33 |
| Median payoff day | 47 | 47 |
| Mean days outstanding, restricted to 120 | 47.35 | 48.09 |

M000462 started with $146,600 in principal and a contractual receivable of $184,463.41. It reached zero on day 111 in Baseline. In Recession Energy it still owed $3,743.44 on day 120. M000499 repaid on day 63 in Baseline and day 62 in Recession Energy. Visitors can follow those two published daily balance ledgers; the other 33 paired merchants have payoff-day and day-120 balance records. The 25,000 study supports its endpoint comparison. The supplied population extract does not contain every payoff day for that study.

## Read the output

| Element | Definition |
|---|---|
| Time zero and risk set | Opening contractual receivable just before monitoring day 1. Each funded advance enters once per scenario. In this export the merchant key pairs a single funded advance across scenarios within a study. |
| Payoff | First observed zero closing contractual receivable. An advance with a positive balance on day 120 is administratively right-censored after day 120 closes. A post-payoff row supplies zero additional events. Payoff is favorable. |
| Curves | Each group has 121 daily points. `atRisk` means still open as the day begins, `payoffs` counts cumulative first payoffs through the day's close, and `paidFraction` is the cumulative fraction paid. All remaining open advances share the same censoring date, so that fraction equals one minus Kaplan–Meier survival through that date. |
| Restricted mean | Mean of the first payoff day, capped at 120; a censored advance contributes 120. It is the area under the outstanding-probability curve from zero to day 120. It measures days with an open receivable. No amount-weighting or extrapolation enters the calculation. |
| Cohort choice | `jointlyFunded` contains all 35 common financed merchants. `matchingTerms` contains the 34 with all five terms equal. Changing cohorts changes the question. |
| Case records | `merchants` holds 35 paired event-or-censor timelines, funding principal and closing balances. `traces` holds 121 beginning/ending-day points only for the two published complete daily ledgers. M000499’s day-zero snapshot uses its observed day-one opening balance. |

To extend this analysis to a fresh synthetic MSBF run, export the same study identifier, financed-advance keys, financing dates, scenario and five terms, daily opening/closing balances, remittances and cutoff. Reconcile missing financing against the application table and identify first payoff from the daily ledger. A recurring alert requires its own definition of entry, recovery and re-entry. If the question is time to first severe shortfall, payoff is a competing event. Keep scenario copies and repeated observations of a merchant together when validating a model, and restrict any day-30 forecast to evidence available through day 30. The packaged CLI deliberately reproduces the named cohorts and verifies their input hashes.

[Source inventory and MIT license](data/SOURCES.md) · [Upstream study guide](https://github.com/andrew-goad/merchant-sales-based-financing-strategy-simulator/blob/d89a9ae1d0ecb3aaa655862e7e343532e33c773d/research-site/evidence/STUDY_SOURCES.md)
