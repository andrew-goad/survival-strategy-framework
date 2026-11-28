# Apply the framework to your question

How long will a device run before its first interruption? Start each device’s clock when it goes into service. Stop at the first interruption or at the last day you know it was working. A device still working when the records end tells you how long it lasted so far. The same setup works for other questions: how long a customer stays, when a second purchase happens, or when a business finishes paying. Use a single definition of the starting point and outcome for everyone in a study.

## Try the equipment study

Run from the extracted project root. The descriptive curve requires Python 3.10+ and its standard library.

```powershell
python labs/your_question/run_question.py --config labs/your_question/question.json --data labs/your_question/equipment.csv --output runs/equipment-curve
```

Open **curve.svg** for the Kaplan–Meier curve. Inspect **curve.csv** for the time, number at risk immediately before that time, events, censorings and resulting event-free probability at every observed exit time. **result.json** records the question, exact input digests, horizon estimate, observed counts and first time the estimate reaches 50%. Each run creates a new output directory.

Among the 180 synthetic devices, 56 first interruptions and 17 censorings occurred by day 30. Immediately before day 30, 111 devices remained under observation without an interruption. The estimated probability of operating uninterrupted through day 30 was **67.71%**. Its complement, **32.29%**, answers the question “what proportion experienced a first interruption by day 30?” The median time to a first interruption was **47 days**. The data include two commissioning-time measurements, load as a fraction of rated capacity and equipment age at installation in months. Follow-up times and interruptions were simulated.

## Define your study

| Decision | How to fill it in |
| --- | --- |
| Unit and entry | Specify who is eligible, what counts as one independent entity, and the observable moment its clock starts. Use one row per entity starting event-free at elapsed time zero. |
| First event | Set `event_col` to 1 when the event is observed. Measure elapsed time through that first event. Decide what a larger event probability means for your decision. Payoff and interruption have different business meanings. |
| Right censoring | Set `event_col` to 0 when observation ends with the entity still known to be event-free as of that time. A missing outcome or unexamined record alone cannot establish this. |
| Scale and horizon | Choose a single elapsed-time unit and a positive horizon in that same unit. Events at the horizon count. A horizon later than every observed duration returns an unavailable estimate. |
| Predictors | For a fitted comparison or native Cox study, list numeric columns already known at entry. Review the source timestamp of each field and any derived inputs. Omit post-entry totals, future exposures and fields that reveal an outcome. |

Both fitting commands check for an exact numeric copy of the subject ID, duration or event flag, including a copy with a different column name. They also reject named squares and interactions built from those fields. For every other predictor, document what was measured, when it became available and who could have seen it at entry. An innocently named total can still contain future activity.

The [input guide](INPUT_GUIDE.md) traces a ticket activity log into one row per eligible ticket as of a stated cutoff. It includes a blank CSV, a filled example, the matching JSON, and examples of information to exclude from entry predictors.

**Start with the files you have.** Make a copy of [question.json](question.json). Set `id_col`, `duration_col` and `event_col` to the corresponding CSV headings. Edit `question`, `entry`, `event`, `censor`, `unit` and `horizon`. Use `predictors: []` for a descriptive curve with just ID, elapsed time and event. The [equipment CSV](equipment.csv) shows a complete example. The browser workbench exports the same question contract and a CSV for this command.

```powershell
python labs/your_question/run_question.py --config question.json --data cohort.csv --output runs/my-question
```

Supply unique, nonblank identifiers and strictly positive finite durations. The event column accepts literal 0 or 1. CSV headers must be unique; unused columns are excluded from the analysis. At a tied time, both event and censor records are in the denominator before the event. The event-free estimate drops only on observed events. A horizon before all exits has event-free estimate 1. If follow-up ends before the median is reached, the result records a null median.

This entry point studies one first event from a common elapsed-time origin under right censoring. Kaplan–Meier interpretation depends on follow-up ending independently of the underlying event time in the population being summarized. Consider planned inspections versus devices removed because they are deteriorating. Related or repeated observations require a design that keeps them together during validation. Delayed entry, interval-censored event times and competing events require other risk sets or estimators. For example, a terminal event precluding payoff changes the question and calls for a competing-risk analysis. [Introduction to event times and censoring](https://lifelines.readthedocs.io/en/latest/Survival%20Analysis%20intro.html)

## Compare models on your own data

Use this path when you want a forecast at one decision horizon and have entry-time numeric predictors for independent subjects. Install the pinned modeling libraries in a Python 3.12 environment. The example below fits all four methods on the included devices. Substitute your own two input paths and a fresh output directory to run a different study.

```powershell
python -m pip install -r requirements-models.txt
./Run-Showcase.ps1 -Lab YourQuestion -CompareModels -Config labs/your_question/question.json -Data labs/your_question/equipment.csv -OutputDirectory runs/device-comparison
```

For Python alone, use `python labs/your_question/compare_models.py --config question.json --data cohort.csv --output runs/my-comparison`. Open **comparison.html** for aggregate results. **result.json** records the design, model settings, software versions, input and output hashes, and each fold’s scores. **predictions.csv** holds one row per subject with a fold, outcome, censoring weight and four held-out probabilities. This file contains the source identifiers. Numerical libraries may round the last digits differently across environments. Use hashes to identify the files from a particular run.

| Method | What its prediction adds |
| --- | --- |
| Kaplan–Meier | Every held-out subject receives the training cohort’s event-free estimate at the horizon. This gives the other models a baseline to improve on. |
| Penalized Cox | Predictors scale the event hazard under a proportional-hazards assumption. |
| Weibull accelerated failure time | Predictors stretch or shorten the modeled time to the event under a Weibull distribution. |
| Random survival forest | Tree splits can capture nonlinear associations and interactions. Compare the added flexibility with its measured error. |

Each fit uses the same five seeded subject folds, the same horizon and one held-out prediction for every subject. Scaling for Cox and AFT and estimates of censoring come from the training fold. Model settings are fixed before scoring. The Brier score measures probability error at the horizon. At tied times, training failures precede censoring. An observed failure receives the inverse probability of remaining uncensored up to its event, 1/G(T−). A horizon survivor receives 1/G(h). A subject censored by the horizon contributes zero loss and stays in the denominator. A lower score is better. Dynamic AUC measures discrimination between a case observed by the horizon and a subject followed beyond it. A higher AUC indicates better ranking. The report gives AUC as unavailable if any held-out fold lacks cases. The calibration gap is the mean predicted event-free probability minus the held-out Kaplan–Meier estimate. A small average gap can still conceal offsetting errors across groups.

On the **180-device** example at day 30, mean held-out Brier scores were **0.2225** for the baseline, **0.2144** for Cox, **0.2145** for Weibull AFT and **0.2364** for the forest. The baseline and the forest help interpret the two middle estimates. Both regression models improved on the baseline in this sample. Their difference was about 0.0001. [Machine-readable reference](equipment-comparison.json)

Five-fold comparison requires variation in each declared predictor and at least two distinct observed event times in every training fold. Each training and held-out fold needs follow-up strictly beyond the horizon. Training censoring support must remain positive at times used for scoring. The four-ticket teaching file supports a curve only. If future dates, repeat customers, or products from the same organization can influence validation, design a chronological or group-held-out experiment for that setting.

## Fit the original framework on your CSV

Use the pinned scientific environment described in the [runbook](../../RUNBOOK.md). Add `--fit` and choose another new directory.

```powershell
python labs/your_question/run_question.py --config labs/your_question/question.json --data labs/your_question/equipment.csv --output runs/equipment-model --fit
```

This route passes the declared columns directly to **FrameworkConfig** and **run_survival_strategy_framework**. It uses two descriptive clusters, a regularized Cox model, five stratified validation folds, the highest-risk quarter and a no-change scenario. It validates predictions at half the chosen horizon and at the horizon. Native modeling requires variation in the declared predictors, adequate data for its folds, and both events and censorings. The generated package contains row-level evidence. Use a local workspace appropriate for the input. A change to the operating environment, an association in a model, or a high-risk rank alone does not establish an intervention effect.

Open the native run directory recorded under `native_model.directory` in **result.json**. The adapter verifies its manifest, acceptance checks, reports and scored cohort before returning. The example produced a five-fold mean concordance of **0.6051** and selected **45** devices. Its status was **PASS_WITH_REVIEW**. The no-change scenario supplies a technical control, and the native checker flags the absence of a business stress scenario. A second review item reports a maximum group calibration error of 23.21 percentage points. Teams can use such a finding to decide whether predicted probabilities are sufficiently reliable for their application.

For a domain-specific operating policy, configure target capacity, validation horizons and scenario changes explicitly in the [Python framework](../../src/survival_strategy_framework.py). Use only feasible, dated changes to inputs that the modeled decision can actually affect.
