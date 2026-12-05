# Run the Survival Strategy Framework

After extracting the kit, open [the interactive portfolio](docs/showcase/index.html) in a browser. Start with the framework’s purpose: forecast an event by a chosen deadline while retaining incomplete observations. Inspect the [held-out forecast and calibration evidence](docs/showcase/index.html#model-judgment), then [reproduce the complete 180-device study](docs/showcase/methods.html#reproduce). The two-business case remains a supporting example: make a forecast from day-30 measurements before revealing later outcomes. You can also try Pittsburgh’s last challenge, Green Bay’s fourth down or two historical mortgage decisions. The examples and CSV workbench run offline.

## Start here

Download the release ZIP and extract it to a folder you can write to. Open **index.html** from that folder for all four stories and the CSV workbench. A current browser with JavaScript enabled is enough. To run the code, open a terminal in the extracted folder that contains **Run-Showcase.ps1**, **requirements.txt** and **tools/**. These instructions use relative paths from that folder.

| What you want to do | What to install |
| --- | --- |
| Read the stories, use the browser workbench or view its saved examples | Browser only |
| Rebuild a curve in Python or run the included MSBF comparison of merchant payoffs | Python 3.10 or later, standard library only |
| Compare four forecasts for your own question or refit the retained customer model comparison | 64-bit CPython 3.12 and [requirements-models.txt](requirements-models.txt) |
| Fit the full Cox reports, generate a new retention study or run the test suite | 64-bit CPython 3.12 and [requirements.txt](requirements.txt), which includes the comparison libraries |
| Use the PowerShell launcher | PowerShell 7 or later alongside the Python installation for your task |

### Windows setup

1. Install 64-bit CPython 3.12 with the [official Python installer or install manager](https://www.python.org/downloads/windows/). If using the install manager, run `pymanager install 3.12`. Open a new terminal and check that `py -3.12 --version` prints a Python 3.12 version. [Python’s Windows instructions](https://docs.python.org/3/using/windows.html)
2. For the PowerShell launcher, install [PowerShell 7](https://learn.microsoft.com/en-us/powershell/scripting/install/install-powershell-on-windows). On a Windows machine with WinGet, the installation command is `winget install --id Microsoft.PowerShell --source winget`. Open **PowerShell 7** in the extracted folder. Run `$PSVersionTable.PSVersion` and check that the major version is at least 7. The Python commands below also work if you do not install this launcher.
3. From the extracted folder, run the commands below. The first checks the distributed files. The second creates an isolated Python environment. The third saves the full path to its interpreter, including when the folder name contains spaces.

```powershell
py -3.12 tools/verify_package.py .
py -3.12 -m venv .venv
$py = (Resolve-Path './.venv/Scripts/python.exe').Path
& $py --version
```

Use the same terminal for the examples. In a new terminal, repeat the **$py =** line from the extracted folder. Calling the interpreter by its path also works when environment activation scripts are restricted. Installing the optional libraries needs internet access or a prepared package mirror. The supplied studies and saved exhibits then run locally. These workflows run on a local CPU using the files inside the kit.

### Run your first study

The bundled device example asks how long a new device runs before its first service interruption.

```powershell
./Run-Showcase.ps1 -Lab YourQuestion -Python $py -OutputDirectory ./runs/first-study
```

Alternatively, from the same Windows terminal, use `& $py tools/run_showcase.py --lab YourQuestion --output-directory ./runs/first-study` in place of the launcher command. Each run needs a **new output directory**. If you already ran one command, pick a different name before trying another.

Open **runs/first-study/curve.svg** to see the estimated share of devices still running over time. **curve.csv** gives the counts behind the curve. **result.json** records 180 devices, 96 observed interruptions and 84 devices last seen operating. The estimated share still operating at day 30 is about 68%.

### Linux and macOS

From the extracted folder, use a Python 3.12 installation that includes the standard `venv` module. These commands make a separate environment, verify the kit and run the same device example.

```sh
python3.12 -m venv .venv
./.venv/bin/python tools/verify_package.py .
./.venv/bin/python tools/run_showcase.py --lab YourQuestion --output-directory ./runs/first-study
```

For the fitting examples below, use `./.venv/bin/python -m pip install -r requirements-models.txt` or `requirements.txt` as shown in the table. Use the Python command-line options listed below when following a PowerShell example. Each operating system needs its own environment.

### Use your own CSV

Give each subject one row with an ID, elapsed time greater than zero and an event flag. Use **1** if you saw the event and **0** if the subject was still waiting the last time you checked. Follow the [ticket example](labs/your_question/INPUT_GUIDE.md) if your file has several dated records per subject.

In [the browser workbench](docs/showcase/index.html#apply), select your file and match its columns. Save **cohort.csv** and **question.json** together in a local working folder. Use their actual paths in place of the sample paths below. Use pseudonymous IDs when sharing examples. Model predictions and some output tables retain subject-level IDs. Choose a new output folder for each run.

When editing **question.json** by hand, give each property one value. To compare day 5 with day 10, save two question files with one `horizon` each and run them in separate output folders. If a property is repeated, the runner names it so you can correct the file before it creates results.

```powershell
./Run-Showcase.ps1 -Lab YourQuestion -Python $py -Config ./question.json -Data ./cohort.csv -OutputDirectory ./runs/my-study
```

The browser starts with 12 devices so you can check the curve by hand. The command-line starter uses 180 simulated devices with measurements taken at entry, enough to try fitting models. To repeat the browser example exactly, use its two downloaded files.

### Compare models on your own data

With the Python 3.12 environment from setup, install the model libraries and check for dependency conflicts. The first comparison uses bundled device data. The second uses your two exported files. The requirements files pin the direct packages to exact versions. Pip resolves their dependencies during installation.

```powershell
& $py -m pip install -r requirements-models.txt
& $py -m pip check
./Run-Showcase.ps1 -Lab YourQuestion -Python $py -CompareModels -OutputDirectory ./runs/device-comparison
./Run-Showcase.ps1 -Lab YourQuestion -Python $py -CompareModels -Config ./question.json -Data ./cohort.csv -OutputDirectory ./runs/my-comparison
```

The Python equivalent in the same Windows terminal is `& $py tools/run_showcase.py --lab YourQuestion --compare-models --config ./question.json --data ./cohort.csv --output-directory ./runs/my-comparison`. Open **comparison.html** for the offline report. Each of the four models predicts for the same subjects at the same time point. Check how closely its forecasts match the outcome and how well it identifies people or devices likely to experience the event sooner. The report shows how many subjects were still being followed. **predictions.csv** contains each subject’s ID and forecast. **result.json** contains the results for each test group. [How to read the report](labs/your_question/README.md#compare-models-on-your-own-data)

### Generate the native Cox study reports

For the full Cox model reports, first run `& $py -m pip install -r requirements.txt` and `& $py -m pip check`. In your CSV, identify numeric measurements you knew at the start for each subject. Include those columns in the file and list their names under **predictors** in the configuration. Run `./Run-Showcase.ps1 -Lab YourQuestion -Python $py -Fit -Config ./question.json -Data ./cohort.csv -OutputDirectory ./runs/my-cox`. Each subject needs a comparable starting point. If another outcome can prevent the event entirely, consider a competing-risks model that tracks both outcomes. [Custom CSV and fitting guide](labs/your_question/README.md)

See all four methods on the same held-out devices, or use the 250-call customer exercise to explore what happens when a team can help only part of a group. [Compare the device forecasts](docs/showcase/index.html#portable-models) · [Choose the contact list](docs/showcase/index.html#pilot)

### Launcher options

Use `& $py tools/run_showcase.py --help` to list all Python options. Paths with spaces must be quoted. Start with [the input guide](labs/your_question/INPUT_GUIDE.md) for event definitions and the [modeling guide](labs/your_question/README.md) for how predictors and forecast horizons affect eligibility and interpretation.

| PowerShell | Python CLI | What to provide |
| --- | --- | --- |
| `-Lab` | `--lab` | One of the four names in the experiment table below. Default **YourQuestion**. |
| `-OutputDirectory` | `--output-directory` | Required for every run. Choose a folder that does not exist yet. |
| `-Config` and `-Data` | `--config` and `--data` | **YourQuestion** only. Supply both a question JSON and a one-row-per-subject CSV, or omit both for the bundled data. |
| `-Fit` | `--fit` | **YourQuestion** only. Run the native Cox reports. Omit both fit switches for a descriptive curve. |
| `-CompareModels` | `--compare-models` | **YourQuestion** only. Compare four methods. Choose one fit switch per run. |
| `-Records` | `--records` | **Retention** only. Number of synthetic records. Default 7,500. Minimum 500. Large values increase time and memory. |
| `-Seed` | `--seed` | **Retention** only. Nonnegative integer for cohort generation. Default 42. Keep it fixed to reproduce a cohort. |
| `-Python` | Invoke the chosen interpreter | Path to the Python executable, e.g. `$py`. The launcher defaults to `python` on PATH. |

## Choose an experiment

| Mode | Input | Result |
| --- | --- | --- |
| YourQuestion (default) | Your CSV and event definition, or the bundled device example | A curve and a table showing how many subjects were still being followed. **-CompareModels** produces a four-model held-out comparison. **-Fit** runs the native Cox reporting pipeline. |
| MSBF | Six verified data files from Andrew’s public merchant financing simulator (MSBF) | How many merchants still owed on day 120, payoff times for merchants with matching terms, and two daily payment histories |
| Retention | A newly generated customer cohort with your choice of size and seed | Simulated customer histories, personas, Cox risk and scenario scores, support-checked validation, PowerPoint and PDF |
| ModelComparison | The original July customer snapshot, predictors and holdout assignments | A fresh matched comparison of KM, published and lightly penalized Cox, Weibull AFT and a random survival forest, including customer-level examples and a crossing-risk experiment |

The day-120 merchant balances come from the 25,000-merchant study. The repayment histories come from the separate 750-merchant study labeled Local GUI Take 4. The original retention comparison retains its published fold assignments. The corrected live engine creates a stable ID-based assignment for a new input, so use the comparison command when reproducing the original model experiment.

## Replay the football forecast

The NFL study includes each eligible decision and its later-possession outcomes. Install **requirements-models.txt** and run the following from the kit root. The script refits on 2015–19 seasons and scores 2020–25, keeping every game in one split. Use a new output directory. Compare the row-level predictions and results with the [source data and reported metrics](labs/fourth_down/README.md).

```powershell
& $py labs/fourth_down/forecast.py --output ./runs/fourth-down
```

The MLB replay starts with Pittsburgh’s last challenge. Use the case and forecasts offline. For a season refit, the data guide shows how to obtain the source files, rebuild the two ledgers in a local research folder, and test the forecasts on later games. [Play the decision](docs/showcase/abs-replay.html) · [Study methods](labs/abs_challenges/forecast_study/README.md) · [Get the data and rebuild](labs/abs_challenges/forecast_study/DATA_ACCESS.md)

## Replay the mortgage lock

Start with a $350,000 mortgage and a four-week closing deadline. Decide whether to lock on September 5, 2024, then make a fresh choice on September 19. Switch to a one-release deadline and check what changed. The figures use the published national average for a 30-year fixed mortgage. Monthly dollars represent principal and interest. [Try the historical replay](docs/showcase/mortgage-lock.html) · [Check the observations and calculations](labs/mortgage_lock/README.md)

## Replay a public field study

Each public study defines who or what can experience its event. The guides give the data sources, dates, commands and rules for counting outcomes.

| Input | Reader exercise |
| --- | --- |
| Paired two-year and ten-year U.S. Treasury yields | Rebuild inversion episodes and compare a 2023 cutoff with the later snapshot. A day with no publication contributes zero quote intervals. [Treasury replay commands](labs/treasury/README.md) |
| Formal Supreme Court nominations submitted from 1981 through 2022 | Follow pending nominations to a recorded disposition, then inspect an earlier cutoff when the final outcome was unknown. [Senate study](labs/politics/README.md) |
| NFL Thanksgiving scoring records | Use game-clock time since kickoff. Compare the end-of-first-quarter snapshot with the full-game first-score record. [Football study](labs/sports/README.md) |
| World Series linescores from 2015 through 2026 | Identify the first scoring half-inning and replay a five-inning cutoff. [Baseball study](labs/baseball/README.md) |

To see the Treasury market as it looked in 2023, rebuild the episodes and open the bundled 2023 data with the same command that reads your own CSV.

```powershell
& $py labs/treasury/build_study.py --output ./runs/treasury-rebuild
./Run-Showcase.ps1 -Lab YourQuestion -Python $py -Config ./labs/treasury/question_2023.json -Data ./labs/treasury/episodes_2023.csv -OutputDirectory ./runs/treasury-2023
```

Twenty-five completed Treasury spells belong to one historical market series. Repeated market regimes, political eras and games involving the same teams deserve attention when designing a forecast. These exhibits support descriptive questions about recorded waits.

## Replay a television study

| Data | Clock and exercise |
| --- | --- |
| **Grey’s Anatomy** U.S. broadcast dates | One row per season break, measured in calendar days from an ABC regular-season finale to the following regular-season premiere. Rebuild the September 30, 2023 snapshot and the March 14, 2024 reveal for the same 19 breaks. [Source and replay instructions](labs/television/README.md) |
| **Dexter** original-series narrative (*data contain spoilers*) | One row per eligible pilot regular alive in the present-day story. Count numbered episodes through first confirmed in-story death, or through the last verified event-free observation at the chosen cutoff. Use the study’s two cutoff files to reproduce the change in available evidence. [Source definitions and replay instructions](labs/dexter/README.md) |

Air dates describe publication in the real world. The episode-level study describes observations within a scripted story. Both use the same first-event CSV format. Repeated production seasons and characters from a shared script make these descriptive teaching examples.

## Reproduce the financing application

From PowerShell 7 in the extracted folder, using the interpreter selected during setup, run

```powershell
./Run-Showcase.ps1 -Lab MSBF -Python $py -OutputDirectory ./runs/payoff
```

For the Linux or macOS environment described above, the equivalent command is

```shell
./.venv/bin/python tools/run_showcase.py --lab MSBF --output-directory ./runs/payoff
```

Open **reference-result.json** for the calculated balances, counts and payoff dates. **msbf-data.js** supplies the same results to the offline viewer. Use a new output folder for each run. The script checks that the source files match the published copies. [Source fields and definitions](labs/msbf/README.md)

## Refit the retention models

Use the Python environment from setup. Install the full reporting stack for both commands below.

```powershell
& $py -m pip install -r requirements.txt
& $py -m pip check
./Run-Showcase.ps1 -Lab ModelComparison -Python $py -OutputDirectory ./runs/matched-models
./Run-Showcase.ps1 -Lab Retention -Python $py -Records 7500 -Seed 42 -OutputDirectory ./runs/new-retention
```

On Linux or macOS, create the environment with **python3.12 -m venv .venv** and use **./.venv/bin/python** as the interpreter. Call **tools/run_showcase.py** directly with **--lab**, **--output-directory**, and optionally **--records** and **--seed** for the Retention mode. For a shorter first run, use `-Records 500` and a new output folder. For a repeatable experiment, keep the seed, cohort, settings, and environment with the results.

**ModelComparison** writes **reference-result.json**, **reference-result.js** and **run-evidence.json**. Compare per-horizon probability error and event capture in the fixed outreach list. **Retention** writes a time-stamped study directory with a run receipt, tables, figures, workbook-style CSVs, executive deck, technical PDF and manifest. A supported horizon can still have a review finding. Consult both the run status and horizon-level evidence.

## Use a notebook

For the notebook route, install the full reporting stack first. Install [JupyterLab](https://jupyter.org/install) in that environment using `& $py -m pip install jupyterlab`. Run `& $py -m jupyterlab notebooks/retention_lab.ipynb` from the kit root. Alternatively, upload [retention_lab.ipynb](notebooks/retention_lab.ipynb) to Google Colab with the bundled teaching data. In Colab the first cell can accept the same candidate ZIP you downloaded. The default path reads the retained study and charts the archived held-out comparison. The final cell can refit all five model specifications when you enable it. The original model inputs are included. The notebook distinguishes the saved model evidence from a fresh fit.

## Verify the package or a new run

```powershell
& $py tools/verify_package.py .
& $py -m unittest discover -s tests -p 'test_*.py'
```

The package verifier checks files against **PACKAGE_MANIFEST.json**. Use it on a clean extraction. It checks the distributed files and reports any missing or altered bytes. Generated run folders are independent of the sealed file list. Obtain the ZIP SHA-256 from the accompanying review brief when checking the transferred package itself. A fresh native run has a separate verifier:

```powershell
$manifest = Get-ChildItem ./runs/new-retention -File -Recurse -Filter artifact_manifest.json | Select-Object -First 1
& $py src/verify_run.py $manifest.DirectoryName
```

Use a separate output folder for each experiment and keep the comparator population and reporting cutoff fixed when interpreting a change. Synthetic scenario differences describe what the configured simulator does. Estimating effects of real interventions requires assignment and outcome data.

## Forecast payoff using a servicing study

The day-30 forecast uses only advances that still had a balance after the first month. Two bundled reports give the results for the test portfolios. To fit the forecast again, supply daily payment records from compatible studies or the original private files. The [forecast guide](labs/msbf_forecast/README.md) gives the fields and commands. To run the merchant example using only files in the kit, use the **MSBF** command above.


## If a command stops

| What you see | What to check |
| --- | --- |
| Cannot find a script, CSV, interpreter or requirements file | In PowerShell, run `Get-Location` and `Get-ChildItem`. The root contains **Run-Showcase.ps1**. Check your **$py** path and quote any file paths with spaces. |
| PowerShell reports the launcher is blocked | Invoke the equivalent Python CLI directly with `& $py tools/run_showcase.py` and the Python options in the launcher table. |
| Pip reports a missing package or no matching distribution | Check the interpreter with `& $py --version`. Use 64-bit CPython 3.12 for fitting. Install the requirements for your selected mode through that same interpreter and run `& $py -m pip check`. |
| Output directory already exists | Choose a new directory. Keep the earlier study for comparison. |
| The custom study rejects a row or forecast horizon | Check for duplicated IDs, missing or non-positive elapsed times, and event values outside 0/1. For fitted studies, confirm the predictor values were observable at entry and inspect follow-up support at your chosen time. The validation message identifies the next check. |

For a reproducible fit, save the input files, settings, Python version and resolved environment beside the generated output. For example, after a successful run use `& $py -m pip freeze | Set-Content ./runs/first-study/environment.txt` to record installed versions. Work with private data locally. Share only outputs you intend others to see.

## Prepare the GitHub Pages edition

Follow [the publication procedure](release/PUBLISH.md) for the repository, page deployment, release asset and checks after publication.

The extracted ZIP is the offline edition. Its README opens the local page. For the repository front page, use [the Pages-ready README](release/README.github.md) as the root README in the publication checkout. Its first link targets the interactive case on Andrew’s project site. The ZIP keeps its own relative links.

From the extracted kit, stage the web files in a new folder. Supply the SHA-256 from the publication receipt that accompanied the approved archive.

```powershell
$approvedHash = Read-Host 'SHA-256 from the publication receipt'
& $py tools/stage_pages.py --archive ../Survival_Strategy_Four_Stories.zip --sha256 $approvedHash --output ../pages-ready
```

The command verifies the archive and its file list, stages the project tree at its original paths, and places the approved ZIP under the homepage’s download button. Publish the contents of **pages-ready** as the Pages artifact at the project root; the homepage loads its payment records and model results from **labs/**. The same ZIP works from the private preview. The download button appears on a web server that supplies the archive. Opening a file locally or serving the extracted kit alone keeps the study and its run guide available offline.

After publication, follow the first link in the rendered repository README, try both businesses, follow the portfolio result to the three public-data decisions and fetch the kit. Compare the downloaded archive to the same approved SHA-256, then extract it and open the homepage offline.
