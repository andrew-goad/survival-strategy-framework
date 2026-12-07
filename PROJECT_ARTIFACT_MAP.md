# Evidence navigation

| Reader question | Start here |
| --- | --- |
| Why did the lowest individual probability error still produce about 296 excess forecast payoffs? | [Forecast investigation and four-method comparison](docs/showcase/index.html#model-judgment) · [Unchanged day-60 source receipt](labs/msbf_forecast/receipt_25000.json) |
| Can I inspect the event definition, validation design and reproduce a complete example? | [Readable methods and reproduction guide](docs/showcase/methods.html) · [Bundled 180-device input](labs/your_question/equipment.csv) · [Study contract](labs/your_question/question.json) |
| Can I recompute the reported device scores from held-out rows without fitting models? | [All 180 predictions](labs/your_question/example-results/predictions.csv) · [Standard-library score replay](tools/reconcile_device_predictions.py) · [Interpret the rows](docs/showcase/methods.html#row-evidence) |
| Two businesses each owe about $4,440. Who pays off sooner? | [Make your pick](docs/showcase/index.html#day30) · [Check the payment records and selection rule](labs/msbf_forecast/two_merchants/README.md) |
| Which payoff forecast should a portfolio manager adopt at day 30? | [Forecast design, holdout limits and two receipts](labs/msbf_forecast/README.md) |
| Which customers should fill the 250-slot onboarding pilot? | [Retention methods and target groups](labs/retention/README.md) |
| How do I define the event, clock and last follow-up? | [Framework and interactive lessons](docs/showcase/index.html) |
| How do I estimate a curve from my own data? | [Local CSV workbench](docs/showcase/index.html#apply), [question template and fitting guide](labs/your_question/README.md) |
| How should I turn source histories into one baseline row per subject? | [Input guide and completed four-ticket example](labs/your_question/INPUT_GUIDE.md), [blank CSV](labs/your_question/input-example/blank-template.csv), [visual guide](docs/showcase/input-guide.html) |
| Which model fits my question and how can I check it? | [Four-model operator guide](labs/your_question/README.md#compare-models-on-your-own-data), [comparison implementation](labs/your_question/compare_models.py), [device reference receipt](labs/your_question/equipment-comparison.json) |
| If the coach kicks, will the offense get the ball back with a minute to play? | [Fourth-down decision and later-game test](docs/showcase/fourth-down.html), [observations and model](labs/fourth_down/README.md) · [Scorecard for kicks with no return snap](https://andrew-goad.github.io/forensic-data-integrity/#case-football) |
| If Pittsburgh lets strike three stand, how often could a better call come later? | [Make the MLB decision](docs/showcase/abs-replay.html), [two forecasts and reproducible evidence](labs/abs_challenges/README.md) · [Scorecard for tracked calls and official rulings](https://andrew-goad.github.io/forensic-data-integrity/#case-baseball) |
| When you close in four weeks, should you lock a mortgage rate or wait? | [Replay two real decisions](docs/showcase/mortgage-lock.html) · [Rate history, assumptions and calculations](labs/mortgage_lock/README.md) · [Scorecard for waits at the deadline](https://andrew-goad.github.io/forensic-data-integrity/#case-mortgage) |
| How long did Treasury yield-curve inversions persist? | [Official quotes, historical episodes and cutoff replay](labs/treasury/README.md) |
| How long did Supreme Court nominations remain pending? | [Senate dispositions, event definition and as-of replay](labs/politics/README.md) |
| How much game time elapsed before the first score on Thanksgiving? | [NFL scoring records and first-quarter freeze](labs/sports/README.md) |
| How often did World Series games stay scoreless through five innings? | [Linescores and half-inning risk sets](labs/baseball/README.md) |
| How long did the Grey’s Anatomy audience wait for the next season? | [U.S. air dates, offseason cohorts and cutoff replay](labs/television/README.md) |
| How does the answer change as a viewer progresses through Dexter? | [Episode-based exhibit](docs/showcase/dexter.html), [original-series cohort and sources, with spoilers](labs/dexter/README.md) |
| How does stress change payoff on the same merchants? | [Underlying merchant-financing methods, source files and reproducible calculations](labs/msbf/README.md) · [Original 25,000-merchant study](https://andrew-goad.github.io/merchant-sales-based-financing-strategy-simulator/#25000/outcomes) |
| How does the original synthetic demo work? | [Synthetic generator and governed Cox pipeline](src/survival_strategy_framework.py) and [historical scenario results](outputs/scenario_results.csv) |
| Which models predicted attrition better on the archived retention folds? | [Model comparison and its reference receipt](labs/retention/) |
| Where do I find the software, input format and settings? | [Setup and first run](RUNBOOK.md) · [Input and parameter reference](docs/PARAMETERS.md) · [Release notes and downloads](release/RELEASE_NOTES.md) |
| Can I generate another cohort? | [Operator guide](RUNBOOK.md) and [notebook](notebooks/retention_lab.ipynb) |
| What is the evidence behind this candidate? | [Validation record](VALIDATION.md), [business requirements](BUSINESS_REQUIREMENTS.md), [change log](CHANGELOG.md), [regression tests](tests/) |
| How do I review it independently? | [Independent audit briefs](review/AUDIT_PROMPTS.md) |
| How was the 2026 July engine originally documented? | [Original artifact map at its pinned GitHub revision](https://github.com/andrew-goad/survival-strategy-framework/blob/620991e428942b0cc09faaafc111670ad35deca2/PROJECT_ARTIFACT_MAP.md) |

The previously published architecture graphic, executive deck, model evidence, business requirements PDF and validation-summary PDF document the July version. They remain historical records. Use the candidate's validation record for the corrected engine.
