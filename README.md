# Survival Strategy Framework

Define an event, a time unit and a deadline for your own data. This Python framework uses the time observed for each subject, including cases still open at the cutoff. Estimate the share still waiting, compare forecasts on held-out cases, and see how a forecast changes a decision. [Prepare your own study](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/input-guide.html).

Two simulated businesses repay a share of their daily sales. On day 30, they each owe about **$4,440**. One has paid **$292 a day** and the other **$73**. Which will finish paying in the next month?

[Make your forecast, then see what happened](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#day30) · [All six portfolios](https://andrew-goad.github.io/)

After the reveal, check whether you would use the same clue to plan for 3,157 repayment histories from the [merchant financing study](https://andrew-goad.github.io/merchant-sales-based-financing-strategy-simulator/#25000/outcomes).

## Make three more decisions

| At the moment of the choice | What you can try |
| --- | --- |
| **Pittsburgh has one challenge left. Use it on strike three?** | Compare the chance of winning the challenge with the chance of a more valuable call later, even when the team is on defense. [Decide with Nick Gonzales](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/abs-replay.html) |
| **If Green Bay kicks a field goal, will it get the ball back with a minute left?** | Move the game clock or take away a timeout before deciding whether to kick or go for a touchdown. [Take the fourth-down call](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/fourth-down.html) |
| **Your home closes in four weeks. Lock the rate or wait for a quarter-point drop?** | Try two real dates. Choose before seeing the next weekly mortgage rates, then change the deadline and see what it means for the monthly payment. [Replay the mortgage decision](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/mortgage-lock.html) |

## Use your own data

Start with four support tickets. One was last seen open on day six. Those six days still count, even though you never saw its closing date. The guide turns the dated updates into a spreadsheet you can use with the same framework. [Use your own data](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/input-guide.html)

For a larger example, compare four forecasts for 180 simulated devices. Each method predicts what will happen to devices it has never trained on. Or try a team decision with only 250 customer calls to give out. [Compare the device forecasts](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#portable-models) · [Choose whom to call](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#pilot) · [Run your first Python study](RUNBOOK.md)

## Run or configure a study

[Download the verified v1.0.1 operator ZIP](https://github.com/andrew-goad/survival-strategy-framework/releases/download/v1.0.1/Survival_Strategy_Four_Stories.zip). Open **index.html** from the extracted release to read the stories offline. To analyze a spreadsheet, start with the [software and setup instructions](RUNBOOK.md), then use the [input and parameter reference](docs/PARAMETERS.md) to choose the event, time units and forecast deadline. For an overview of the downloadable files, see the [release notes](release/RELEASE_NOTES.md).

## Review the evidence

[Business requirements](BUSINESS_REQUIREMENTS.md) · [Validation record](VALIDATION.md) · [Change log](CHANGELOG.md) · [Files and study guides](PROJECT_ARTIFACT_MAP.md) · [Development history](docs/AI_COLLABORATION.md)

## License and data sources

Andrew’s original code and documentation are available under the [MIT License](LICENSE). Upstream datasets and materials remain subject to their own terms. See the [baseball data guide](labs/abs_challenges/forecast_study/DATA_ACCESS.md) and the [merchant data source notes](labs/msbf/data/SOURCES.md) for examples.
