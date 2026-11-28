# Which customers should get a retention pilot?

A team can help only 250 customers get started. Should it call the people most likely to leave, or the people the model thinks the extra help might benefit most? Try both lists on the same customers. Then compare five forecasting methods on the original 7,500 simulated customers. For that separate comparison, each round sets aside 1,500 customers and puts 375 on a review list. [Make the outreach decision](../../docs/showcase/index.html#pilot)

[Open the two-study showcase](../../docs/showcase/index.html) · [Inspect the complete numerical result](reference-result.json)

## Reproduce the study

From the root of the full repository or extracted kit, use a Python 3.12 environment with the packages below. The model extra uses scikit-survival and the pinned release set in the repository. The first command installs the modeling tools. The second writes the exhibit and validation evidence under a directory you choose.

```powershell
python -m pip install -r requirements-models.txt
python labs/retention/run_retention_lab.py --out-dir my-retention-results
```

Open the included Pages exhibit to read the saved comparison offline. A fresh run writes three files.

| Output | What it contains |
|---|---|
| `reference-result.json` | Compact study data, outcome support, calibration groups, outreach overlap, selected disagreements, and both additional exercises. |
| `reference-result.js` | The same data assigned to a browser variable for offline viewing. To view your rerun, point the showcase at this file in a working copy. |
| `run-evidence.json` | Input hashes, installed versions, features, fitted AFT diagnostics, every fold’s scores and details of the separate stress test. |

By default the runner reads the six digest-verified input artifacts in the root `outputs` directory. If necessary, download the [July 22, 2026 archive](https://github.com/andrew-goad/survival-strategy-framework/tree/620991e428942b0cc09faaafc111670ad35deca2) and add `--archive PATH_TO_JULY_OUTPUTS`. The same synthetic ID, event flag, observation time and saved validation fold are required for every forecast. The replay intentionally stops on an altered input digest. The project’s [core framework](../../README.md) is the separate entry point for new cohorts or changed validation designs.

## Forecasting and outreach

These are the July archive’s saved fold assignments, mapped by customer ID. New runs of the corrected core engine assign folds after sorting by governed ID. Each of the five archived test folds contains 1,500 customers absent from its 6,000-customer training set. Twelve baseline features cover onboarding, activity, product usage, service history, tenure, renewal and account type, including two interactions and one square. The marginal Kaplan–Meier curve uses no covariates. The Cox, Weibull accelerated failure time and forest models all use the same 12 features. We train each scaler on the training fold. We fit the 64-tree forest with fixed settings and the Cox models with fixed ridge penalties of .1 and .001. The AFT model uses .001. The published Cox model is independently matched to archived held-out predictions within 1e-8 at each supported reporting horizon.

| Model | 12-month Brier ↓ | Integrated Brier, months 6–18 ↓ | Estimated share of 12-month events in top quarter |
|---|---:|---:|---:|
| Kaplan–Meier | .22863 | .22339 | No individual ranking |
| Published Cox | .13024 | .12806 | 59.17% |
| Weibull AFT | .12946 | .12749 | 59.14% |
| Random survival forest | .13958 | .13724 | 57.39% |
| Lightly penalized Cox | .12950 | .12752 | 59.15% |

Scores average the five held-out folds. Brier scores measure squared forecast error with inverse-probability-of-censoring weights. Training failures leave the risk set before tied censorings. An observed failure receives 1/G(T−), while survival beyond the horizon receives 1/G(h). Early censors contribute zero loss and stay in the denominator. Integrated Brier averages over 13 monthly evaluation points. The 18-month Uno concordance uses its fixed 18-month risk score and squared inverse censoring weights at the earlier failure. The fixed lab groups nearly equal forecast risks within its archived tolerance of 1e−8 for dynamic AUC. The number of customers still at risk is 5,678 at six months, 3,603 at twelve and 1,550 at eighteen. No one remains at risk at 24 months. Neither example reports a verified 24-month outcome.

Each model ranks customers by ascending survival at 12 months within each held-out fold, breaking ties at twelve decimal places by synthetic customer ID. The top 375 per fold fill 1,875 slots. The event-capture fraction weights observed first-year events by the inverse probability of remaining uncensored, estimated on the corresponding training fold. The numerator is the weighted event total among selected customers. The denominator is the same weighted total across all held-out customers. The case cards show the largest rank changes that cross the cutoff in each direction. Their selection depends only on forecast rankings. Calibration bins order each fold’s forecasts into five equal groups, then compare pooled mean predicted survival to the group’s Kaplan–Meier survival. The Kaplan–Meier reference receives a single group.

The AFT model supplies a business-readable quantity. With the other baseline predictors fixed, one additional service incident in the prior 90 days corresponded to 0.755–0.783 times the modeled time to the same attrition percentile across the five fits. Its 12-month loss was close to that of lightly penalized Cox. The 95% paired intervals in the output resample customers within folds and hold the fitted models fixed. They omit refitting and between-cohort variation.

## Two decisions that change the answer

**Assign an onboarding pilot.** In the archived full-cohort scenario, raise onboarding completion by ten percentage points, capped at 100%. Among 1,875 eligible synthetic customers, filling 250 slots by highest modeled baseline risk and filling them by largest modeled 12-month survival change yield zero names in common. Their average projected changes are 0.37 and 14.56 percentage points. The arithmetic reproduces the archived scenario’s baseline and scenario averages before ranking. This exercise uses full-fit scenario projections. The measured treatment effect remains unknown. A prospective controlled pilot could test the proposed policy.

**Detect changing risk.** A separate synthetic generator uses a 6,000-customer training cohort and an independent 2,000-customer test cohort. Customers with high initial friction face elevated early risk that falls after month six, while other customers face rising risk. The true survival curves cross around month 13.5. The forest’s integrated Brier of .22577 improves on the published-penalty Cox result of .23130. A two-phase exponential model reached .22518 with the breakpoint and subgroup definition supplied from the design. It estimates each phase’s rates from training events and observed person-time. The three horizon-specific results show which group’s survival is higher at each supported date.

[IPCW scoring definition, Eq. 4](https://www.jmlr.org/papers/volume24/19-1030/19-1030.pdf) · [Weibull AFT in lifelines](https://lifelines.readthedocs.io/en/latest/fitters/regression/WeibullAFTFitter.html) · [Random survival forests](https://scikit-survival.readthedocs.io/en/stable/user_guide/random-survival-forest.html) · [Censoring-adjusted evaluation](https://scikit-survival.readthedocs.io/en/stable/user_guide/evaluating-survival-models.html)
