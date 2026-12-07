# Survival Strategy Framework

## Forecast time to payoff, failure or churn.

Estimate the chance of an event by a chosen deadline while retaining subjects whose outcomes are still unobserved. Compare forecasts on held-out cases, inspect calibration, and reproduce the complete device study in Python.

The retained day-30 model with the lowest individual probability error among the compared methods forecast about **1,872 payoffs** across **3,157 held-out financing paths still open at day 30**, representing **2,464 simulated merchants**; **1,576** paid off by day 60. Inspect the aggregate calibration gap, then follow the separate, fully included **180-device study**. The historical merchant refit requires private daily inputs that are not in this kit.

[Forecast and recorded outcome](docs/showcase/index.html#model-judgment) · [Observation time, holdout and calibration](docs/showcase/methods.html#merchant-study) · [Complete device-study reproduction](docs/showcase/methods.html#reproduce)

The two simulated businesses remain a supporting case. On day 30, they each owe about **$4,440**. One has paid **$292 a day** and the other **$73**. [Make your forecast, then see what happened](docs/showcase/index.html#day30).

## Apply the framework to other decisions

| At the moment of the choice | What you can try |
| --- | --- |
| **Pittsburgh has one challenge left. Use it on strike three?** | Compare the chance of winning the challenge with the chance of a more valuable call later, even when the team is on defense. [Decide with Nick Gonzales](docs/showcase/abs-replay.html) |
| **If Green Bay kicks a field goal, will it get the ball back with a minute left?** | Move the game clock or take away a timeout before deciding whether to kick or go for a touchdown. [Take the fourth-down call](docs/showcase/fourth-down.html) |
| **Your home closes in four weeks. Lock the rate or wait for a quarter-point drop?** | Try two real dates. Choose before seeing the next weekly mortgage rates, then change the deadline and see what it means for the monthly payment. [Replay the mortgage decision](docs/showcase/mortgage-lock.html) |

## Use your own data

Start with four support tickets. One was last seen open on day six. Those six days still count, even though you never saw its closing date. The guide turns the dated updates into a spreadsheet you can use with the same framework. [Use your own data](docs/showcase/input-guide.html)

For a larger example, compare four forecasts for 180 simulated devices. Each method predicts what will happen to devices it has never trained on. Or try a team decision with only 250 customer calls to give out. [Compare the device forecasts](docs/showcase/index.html#portable-models) · [Choose whom to call](docs/showcase/index.html#pilot) · [Run your first Python study](RUNBOOK.md)

## Run or configure a study

Open **index.html** from the extracted release to read the stories offline. To analyze a spreadsheet, start with the [software and setup instructions](RUNBOOK.md), then use the [input and parameter reference](docs/PARAMETERS.md) to choose the event, time units and forecast deadline. For an overview of the downloadable files, see the [release notes](release/RELEASE_NOTES.md).

## Review the evidence

[Business requirements](BUSINESS_REQUIREMENTS.md) · [Validation record](VALIDATION.md) · [Change log](CHANGELOG.md) · [Files and study guides](PROJECT_ARTIFACT_MAP.md)
