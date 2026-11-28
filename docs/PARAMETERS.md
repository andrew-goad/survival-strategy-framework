# Choose your inputs and settings

Suppose your team asks, “What share of newly opened support tickets will be resolved within ten days?” You need the day each ticket opened, the time until its first resolution or its last verified open observation, and a way to distinguish those two endings. The same setup works for a first equipment failure. To predict which device might fail sooner, also supply measurements taken when each device entered the study.

## Make the two input files

Start by copying the [four-ticket CSV](../labs/your_question/input-example/tickets.csv) and its [question file](../labs/your_question/input-example/question.json). Save both as UTF-8. Use one row per independent subject. Each subject starts eligible and event-free at the same kind of starting point. Calendar entry dates may differ.

| Input | What to supply |
| --- | --- |
| CSV identifier | A nonblank, unique ID. The reader treats IDs as text. Column names must be unique and nonblank. |
| CSV elapsed time | A finite number greater than zero, measured from entry to the first event or last verified event-free observation. Use one unit throughout. A fraction such as 0.5 days is valid. |
| CSV event indicator | Literal `1` for an observed first event, including one occurring after the decision horizon. Use `0` when follow-up ended while the subject was known to be event-free. An absent status requires investigation. |
| JSON `question`, `entry`, `event`, `censor` | Required text. State the decision, when the clock starts, what counts as an event, and how the last observation is determined. Include the data cutoff where relevant. |
| JSON `id_col`, `duration_col`, `event_col` | Required text. Map three distinct roles to the exact CSV headers, for example `ticket_id`, `elapsed_days`, `resolved`. Extra CSV columns are ignored unless mapped. |
| JSON `unit`, `horizon` | Required. Give the elapsed-time unit and a finite positive decision horizon in that unit. For the tickets use `"days"` and `10`. Choose it from the decision your team faces. |
| JSON `predictors` | Optional list, default `[]`. For either fitted path, name at least one distinct numeric measurement known at entry. Supply a finite value on every row. Inspect how and when each field was produced. A renamed copy of the outcome can be caught automatically, but a later business measurement can still look like a valid number. |

The question file accepts only these keys. For a real history with repeated updates, first derive a single record per subject. The [input walkthrough](../labs/your_question/INPUT_GUIDE.md) follows a ticket last seen open, including what to do when a later resolution falls outside the cutoff. Competing outcomes, repeated events, or entry after someone was already at risk call for a different study design.

## Run the first example

From the extracted project root, after [setup](../RUNBOOK.md), run this command in PowerShell 7. The runbook sets `$py` to the Python executable in your project environment. The output folder must be new.

```powershell
./Run-Showcase.ps1 -Python $py -Lab YourQuestion -Config labs/your_question/input-example/question.json -Data labs/your_question/input-example/tickets.csv -OutputDirectory runs/ticket-curve
```

The portable command below uses `python` from the selected project environment. In the runbook’s PowerShell session, use `& $py` in place of `python`.

```shell
python tools/run_showcase.py --lab YourQuestion --config labs/your_question/input-example/question.json --data labs/your_question/input-example/tickets.csv --output-directory runs/ticket-python
```

Open `curve.svg`. At day 10, three tickets were still being followed just before one resolved and one left observation. The estimated share resolved by day 10 is one third. The share still unresolved is two thirds. Inspect `curve.csv` for the counts and `result.json` for the horizon, estimates, and fingerprints of your input files. When follow-up ends before your horizon, the curve still runs and reports the horizon estimate as unavailable. The median is unavailable if the curve never reaches 50%.

## Choose a run

| Your question | Launcher arguments | Result to open |
| --- | --- | --- |
| How often has the event happened by my deadline? | `-Lab YourQuestion` (default). Supply `-Config` and `-Data` together. Omit both to use the 180-device, day-30 study. | `curve.svg` and `result.json` |
| Which forecast works best at that deadline? | Add `-CompareModels` to YourQuestion. The four methods share the same held-out people or devices. | `comparison.html` for the comparison, `predictions.csv` for individual held-out forecasts, `result.json` for settings and fold evidence |
| Who is at higher risk, and what should I review before using scores? | Add `-Fit` to YourQuestion. Runs a Cox model with two descriptive clusters, a no-change control, and evaluation at half the horizon and at the horizon. | `result.json` lists the verified native run folder in `native_model.directory`. Read its `run_metadata.json` and review findings. |
| Can I repeat the retention pilot with a fresh set of customers? | `-Lab Retention -Records 7500 -Seed 42`. Both flags are optional. `Records` is a whole number of at least 500. `Seed` is a nonnegative whole number. PowerShell caps both at 2,147,483,647. Record the seed to reproduce the synthetic inputs. | The dated run folder's `run_metadata.json` and reports |
| Can I replay a packaged comparison? | `-Lab ModelComparison` refits the retained customer study. `-Lab MSBF` rebuilds the matched-payoff exhibit. | `reference-result.json` in the chosen directory. The [day-30 merchant forecast](../labs/msbf_forecast/README.md) has a separate command and daily-ledger contract. |

Every launcher run requires `-OutputDirectory`. Optional `-Python` selects the Python executable and defaults to `python`. The portable flags are `--lab`, `--output-directory`, `--config`, `--data`, `--records`, `--seed`, `--fit`, and `--compare-models`. Choose one fitted path per run. The records and seed flags apply only to fresh retention simulations.

### When there is enough evidence to fit

For the four-way comparison, a useful starting point is the [device cohort and its working results](../labs/your_question/README.md). The software uses five shuffled folds of distinct subjects (seed 42). Each training fold needs variation in every predictor and events at two or more distinct times. Each training and held-out fold needs follow-up strictly beyond the horizon. The training data must also support estimating censoring at the required times. A fold with no observed event by the horizon makes the overall time-specific AUC unavailable. A small dataset can therefore support a curve well before it can support a model comparison.

For the native Cox route, the default five stratified folds need at least five observed events and five censored subjects. These are minimum checks. They do not guarantee a stable fit. Choose a supported horizon and inspect the calibration and acceptance findings.

```powershell
./Run-Showcase.ps1 -Python $py -CompareModels -OutputDirectory runs/device-models
./Run-Showcase.ps1 -Python $py -Fit -OutputDirectory runs/device-native
```

For repeatable studies, the comparison fixes the Cox penalty at 0.10, Weibull penalty at 0.001, and forest at 64 trees with maximum depth 6, minimum leaf size 5, and at most 1,800 sampled subjects per tree. It writes the full design to `result.json`. For custom capacity, scenarios and scoring rules, use the [Python framework](../src/survival_strategy_framework.py). Its `FrameworkConfig` accepts `target_capacity` from 1 through the number of subjects, or uses `risk_quantile` (default 0.75) when capacity is unspecified. These are Python API settings. The ticket and device JSON files accept only the study fields above.

### Set a fixed pilot size in Python

Suppose the retention team can contact 25 customers. The native API can select exactly 25 from a new simulated cohort, even when scores tie. Run this Python example from the project root using the full report environment in the runbook.

```python
from dataclasses import replace
from pathlib import Path

from src import survival_strategy_framework as framework
from src.verify_run import verify_run

customers = framework.generate_synthetic_retention_data(n_records=500, seed=42)
settings = framework.build_default_retention_config(Path("runs/pilot-25"))
settings = replace(settings, target_capacity=25)
scenarios = framework.build_default_retention_scenarios()
run = framework.run_survival_strategy_framework(customers, settings, scenarios)
receipt = verify_run(run.run_directory)
print(run.run_directory, receipt["acceptance_status"], receipt["target_count"])
```

The example returned 25 selected customers and `PASS_WITH_REVIEW`. Its largest group calibration error was 10.65 percentage points, and the run flagged its 24-month horizon and proportional-hazards assumptions for review. The scores identify people for a pilot. To measure whether contact helps, the team would need to compare actual outcomes under a suitable pilot design.

The direct demo CLI also accepts `--demo retention` (default) or `--demo rossi`, `--output-root` (default `outputs`), and the optional `--self-test` switch. `--records` and `--seed` control synthetic retention generation. Rossi uses the included-library example dataset. The `YourQuestion` launcher above is the path for a custom CSV.

### If a run stops

| Message or symptom | What to check |
| --- | --- |
| Output directory already exists | Choose another new directory. The launcher preserves the previous run. |
| Missing column, duplicate ID, invalid elapsed time, or invalid event | Match header spelling and case in the JSON. Inspect the flagged row and its source history. Dates must be converted to elapsed time before loading. |
| No predictors, copied outcome, or unvarying predictor | Use the curve for a study without entry measurements. For fitting, choose varying measurements available when the decision was made. |
| A fold has too little follow-up | Inspect follow-up at the decision horizon and event counts. Use an earlier horizon only if it still answers the decision, or collect more follow-up. |

The exhibits each define a different decision clock and source format. Use the source-specific instructions for [merchant payoff](../labs/msbf_forecast/README.md), [Pittsburgh's challenge](../labs/abs_challenges/forecast_study/README.md), [Green Bay's fourth down](../labs/fourth_down/README.md), and [mortgage locks](../labs/mortgage_lock/README.md).
