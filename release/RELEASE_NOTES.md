# Survival Strategy Framework v1.0.1

A question file can specify one forecast deadline. If a hand-edited `question.json` repeats a property, the Python and PowerShell entry points now stop and name that property. A file containing both five and ten days will ask you to fix `horizon` before creating a report. Browser exports already use unique names.

[Download the corrected operator](https://github.com/andrew-goad/survival-strategy-framework/releases/download/v1.0.1/Survival_Strategy_Four_Stories.zip) · [Use your own CSV](https://github.com/andrew-goad/survival-strategy-framework/blob/v1.0.1/RUNBOOK.md#use-your-own-csv)

Two businesses each owe about $4,440. One has been paying $292 a day and the other $73. Which will finish paying in the next month? Make your pick, then see whether the same clue would have helped a finance team plan for 3,157 repayment histories.

This edition of Andrew Goad’s **Survival Strategy Framework** lets you explore how long it takes for something to happen, even when some people or businesses are still waiting when the records end. The merchant study uses simulated businesses. The historical replays follow Pittsburgh’s last ball-strike challenge, Green Bay’s fourth-down call and two homebuyers deciding whether to lock a mortgage rate. Each lets you choose before revealing what happened.

[Open the four-story website](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#day30)

## Take the website offline

Under **Assets**, download **Survival_Strategy_Four_Stories.zip**. Extract the entire ZIP to a new folder and open the top-level **index.html** in a current desktop browser. The exhibits run offline with JavaScript enabled. GitHub’s automatic **Source code** archives are snapshots of the tagged repository. The named ZIP is the packaged and tested website with its study data and run guides.

Both Pittsburgh choices, the forecasts and the pitch reveal work offline. To rebuild the baseball analysis, use the data guide to obtain the upstream Statcast snapshot and supply your authorized MLB Gameday inputs. The kit includes the estimates, code and small examples. The offline guide is at **labs/abs_challenges/forecast_study/DATA_ACCESS.md**. [Read the baseball data guide](https://github.com/andrew-goad/survival-strategy-framework/blob/v1.0.1/labs/abs_challenges/forecast_study/DATA_ACCESS.md)

## Try your own question

Choose **Use your own data** for the four-ticket example. Record one row per subject, how long you followed it, and whether you observed the event. A ticket last seen open contributes the time you actually saw it. Export the CSV and its question settings when you are ready to run the analysis.

For the Python route, start with **RUNBOOK.md** in the ZIP. It explains what to install, how to check the installation and how to run from the extracted folder. This first command uses the supplied device data and Python’s standard library.

```powershell
python tools/run_showcase.py --lab YourQuestion --output-directory runs/first-study
```

Open **runs/first-study/curve.svg** for the chart. To repeat the study with your data, follow [Use your own CSV](https://github.com/andrew-goad/survival-strategy-framework/blob/v1.0.1/RUNBOOK.md#use-your-own-csv). The [browser workbench](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#apply) exports **cohort.csv** and **question.json** for the command in that section.

**docs/PARAMETERS.md** explains how to set the event, units, time horizon and predictors. The optional model comparison uses additional Python packages and tests four approaches, including a random survival forest, on the same held-out subjects.

## Other downloads

| Asset | When to use it |
| --- | --- |
| **Survival_Strategy_Four_Stories_Preview.pdf** | Original two-page preview from v1.0.0. The four stories continue in this release. |
| **Survival_Strategy_Four_Stories_Validation.zip** | Inspect the v1.0.1 question-file replay, regression results and package identity. The [v1.0.0 release](https://github.com/andrew-goad/survival-strategy-framework/releases/tag/v1.0.0) retains the original study and browser audit. |
| **SHA256SUMS.txt** | Verify the asset you received. In PowerShell, run `Get-FileHash .\Survival_Strategy_Four_Stories.zip -Algorithm SHA256` and match its hash to the line with that filename. |

The main ZIP includes **BUSINESS_REQUIREMENTS.md**, **CHANGELOG.md** and **VALIDATION.md** for reviewers. Testing covered the extracted website and a staged site at phone and desktop widths in Chromium on Linux. Phone widths were emulated. Native Windows execution and physical-device testing remain open. The sports forecasts describe later opportunities in comparable games. The mortgage replay uses weekly national averages and illustrative monthly principal and interest.
