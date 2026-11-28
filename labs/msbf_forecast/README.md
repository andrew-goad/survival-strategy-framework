# Which advances will pay off after day 30?

A month after a business receives funding, you know what it still owes and what it has paid each day. How much can those two facts tell you about the next month? Start with two simulated businesses that each owe about $4,440, choose which will finish sooner, then see their later payments. [Try the two-business case](../../docs/showcase/index.html#day30)

The larger test asks whether the same idea works across thousands of cases. The forecasting methods learn from the 750-application simulation and predict for businesses in two other simulations. A business can appear under two sets of sales conditions. Each version counts as one repayment history.

## What the comparison found

| Held-out study and payoff horizon | Paid off / open at day 30 | Training KM Brier | Pace-only Cox Brier | Pace + trend + variability Cox Brier | Calibrated pace Brier | Calibrated pace forecast |
|---|---:|---:|---:|---:|---:|---:|
| 2,500 · day 60 | 163 / 327 (49.8%) | 0.2500 | 0.1235 | 0.0838 | **0.0786** | 58.0% |
| 2,500 · day 90 | 255 / 327 (78.0%) | 0.1766 | 0.1474 | 0.0924 | **0.0921** | 85.7% |
| 25,000 · day 60 | 1,576 / 3,157 (49.9%) | 0.2500 | 0.1211 | 0.0881 | **0.0733** | 59.3% |
| 25,000 · day 90 | 2,523 / 3,157 (79.9%) | 0.1631 | 0.1189 | 0.0831 | **0.0757** | 87.5% |

A lower Brier score means less squared probability error. One variable, the day-30 contractual receivable divided by the average daily remittance, contained most of the useful signal. Calibrating that variable on the training cohort gave the lowest measured error in both held-out studies. The forecasts still put payoff too early. At day 60 in the larger study, the calibrated pace model predicted 59.3% against 49.9% observed. The portfolio-wide Kaplan–Meier forecast was 50.0%. This matters to anyone planning collections from predicted cash flow. A lower individual prediction error can coexist with an overestimate of portfolio payoff.

**Uncertainty.** The paired 95% merchant-bootstrap intervals for expanded Cox Brier minus calibrated pace Brier were [−0.0142, 0.0227] and [−0.0101, 0.0101] for the 2,500 study at days 60 and 90. In the 25,000 study they were [0.0088, 0.0206] and [0.0037, 0.0109]. These resample holdout merchants with all their paths attached and keep fitted models fixed. They do not capture training uncertainty. An independent check reproduced the grid with a separate Cox implementation. The isotonic comparator arose during this independent review after the initial Cox-versus-Cox result. It uses only training labels and was applied to both holdouts without tuning, but this is an exploratory model comparison.

## Who enters the forecast

| Historical synthetic campaign | Funded paths / merchants | Verified daily rows | Open paths / merchants at day 30 | Paid off by day 120 / still owing among landmark paths |
|---|---:|---:|---:|---:|
| 750 · Local DBeaver · training | 130 / 103 | 15,600 | 100 / 82 | 96 / 4 |
| 2,500 · AWS PowerShell · holdout | 429 / 329 | 51,480 | 327 / 250 | 298 / 29 |
| 25,000 · AWS GUI · second holdout | 4,342 / 3,337 | 521,040 | 3,157 / 2,464 | 2,938 / 219 |

A path is a funded advance under one scenario. Earlier payoffs leave the risk set. First zero **contractual receivable** after day 30 is the payoff event. An advance with a positive balance through day 120 is administratively right-censored at that point. The data have a record for every day through day 120 for each funded path, including rows after payoff; those rows never extend its event time. Every landmark path has an observed yes/no status at days 60 and 90, so ordinary horizon Brier scores are appropriate here. This adapter rejects gaps instead of silently treating unobserved follow-up as nonpayoff.

The unit for scoring is the advance path. A merchant can have a Baseline path and a Recession Energy path. Complete populations were held apart, with zero merchant overlap across the training and evaluation studies. Study identifiers differ, while the synthetic campaigns share a simulation family and overlapping calendar dates. These results test portability between synthetic populations. They do not establish later-vintage calibration, loan default risk or actual collections. The native 25,000 campaign marks itself `CANDIDATE_ONLY_PENDING_INDEPENDENT_AUDIT`. All 4,342 contractual day-120 balances in its retained daily extract reconciled by merchant, scenario and cent to the published endpoint file, including 176 positive Baseline and 43 positive Recession Energy balances. The historical DBeaver certification metric in the public study summary is a separate measure. [Published study definitions](https://github.com/andrew-goad/merchant-sales-based-financing-strategy-simulator/blob/d89a9ae1d0ecb3aaa655862e7e343532e33c773d/research-site/evidence/STUDY_SOURCES.md) · [Published 25,000 funded endpoints](https://github.com/andrew-goad/merchant-sales-based-financing-strategy-simulator/blob/d89a9ae1d0ecb3aaa655862e7e343532e33c773d/research-site/evidence/funded_paths_25000.csv)

## Reproduce or run compatible studies

From the repository root, install its Python requirements. The aggregate reference receipts are [2,500](receipt.json) and [25,000](receipt_25000.json). The unpublished daily records used for fitting remain in their original studies. The public endpoint CSV alone cannot reconstruct day-30 features. The scripts take local files and return an aggregate JSON report.

**Run your own.** Export two independent, completed synthetic MSBF campaigns with [the read-only query](export_day30.sql) against `msbf_m2.advance_daily_remittance_monitoring`. DBeaver prompts for the chosen `module1_run_id`. Save the results as `training.csv` and `holdout.csv`. Give the report its own filename. Both forecast commands check the destination against every input before fitting, including source archives, linked paths and the larger study’s endpoint CSV.

```powershell
python labs/msbf_forecast/day30.py --new-studies --training training.csv --holdout holdout.csv --output my-day30-results.json
```

Each UTF-8 CSV needs the ten fields selected in the query, one row per `(module1_run_id, scenario_code, merchant_application_id, synthetic_advance_id, monitoring_day_index)`. An application ID carries the native population prefix and merchant/application suffix such as `_M000006_A01`. Use one source run and one population per file. Preserve days 1–120, consecutive calendar dates, nonnegative monetary amounts, and the payoff flag as `t` or `f`. Different populations must have distinct namespace prefixes. To provide informative training evidence, include both payoff and nonpayoff at each horizon and variation in model predictors. Inputs must be synthetic. [Reference schema](https://github.com/andrew-goad/merchant-sales-based-financing-strategy-simulator/blob/d89a9ae1d0ecb3aaa655862e7e343532e33c773d/successor_candidates/m2-g3-v2.1.0-rc2/source/wave_a/m2_5/successor/M2_5_SCHEMA.sql#L413)

**Reproduce the historical calculations** with the original private study ZIPs, or use the named daily CSV inside each ZIP. Both routes verify the exact CSV SHA-256 recorded in the receipt. The 25,000 replay additionally verifies every published contractual endpoint. These are read-only inputs.

```powershell
python labs/msbf_forecast/day30.py --training MSBF_POWER_BI_R26_PARALLEL_HANDOFF_20260902.zip --holdout MSBF_2500_REVIEW_PREP_R1_20261114.zip --output my-2500.json
python labs/msbf_forecast/day30_25k.py --training MSBF_POWER_BI_R26_PARALLEL_HANDOFF_20260902.zip --holdout MSBF_25K_Capture_Inputs_20261120_120618.zip --public-endpoints labs/msbf/data/funded_paths_25000.csv --output my-25000.json
```

**Model detail.** The first model is the training risk set’s Kaplan–Meier payoff estimate. The second uses a ridge-penalized Cox model (`penalizer=0.1`) with `log1p(remaining balance / mean daily remittance)` over days 1–30. The third adds the log ratio of mean remittance in the last 7 days to the previous 23 days, plus the coefficient of variation in first-30-day eligible sales. Monetary floors of one dollar stabilize ratios near zero. The fourth fits one decreasing isotonic regression per horizon to **raw days of remaining pace** in the training sample. Values outside the training range get the nearest boundary prediction. All individual holdout estimates were ordered at the two evaluated horizons. Per-horizon calibration supplies two probability forecasts; a continuous interpolated survival curve is outside this analysis. Paid-off flags and future balances provide outcome labels only.

The RC4 original-archive refit reproduced both historical reports byte for byte. The [fresh replay receipt](../../review/rc4/fresh-msbf-refits.json) identifies the source ZIPs, ledger members, public endpoint and generated reports by SHA-256.
