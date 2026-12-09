# Survival Strategy Framework

## Forecast time to payoff, failure or churn.

Andrew R. Goad built this Python framework to forecast time to an event while retaining incomplete follow-up, and to test whether the forecast supports the intended decision. Define the event and deadline, compare methods on held-out subjects, and reproduce the complete 180-device study from its included data.

[Investigate the forecast and recorded outcome](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#model-judgment).

The retained day-30 model with the smallest individual probability error forecast about **1,872 payoffs** across **3,157 held-out financing paths still open at day 30**, representing **2,464 simulated merchants**. Only **1,576** paid off by day 60. Its **0.0733 Brier score** was better than the training baseline’s **0.2500**, but the aggregate forecast overstated payoff by about **296**. That is a count gap, not an established dollar cash shortfall. The method selector reads the same saved day-60 receipt for all four methods; it does not refit them. This project asks which definition, validation design and calibration evidence makes a forecast useful for a decision.

[Inspect the model judgment](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#model-judgment) · [All six portfolios and the full career story](https://andrew-goad.github.io/)

The two merchants with day-30 balances 42 cents apart remain a supporting example: inspect their measurements before revealing later outcomes. [Open the paired case](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#day30). The portfolio study extends that clue into a held-out prediction problem, separate from the [merchant financing simulator’s](https://andrew-goad.github.io/merchant-sales-based-financing-strategy-simulator/#25000/outcomes) underwriting and pricing decisions.

## Inspect the method and reproduce the complete example

This independent portfolio project presents Andrew’s data-science work alongside the OCC experience described in his [full career story](https://andrew-goad.github.io/). It is separate from his OCC employment.

[Forecast and recorded outcome](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#model-judgment) · [Observation time, holdout and calibration](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/methods.html#merchant-study) · [Methods and complete reproduction](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/methods.html#reproduce)

The bundled **180-device study** includes its inputs, event/censoring contract, Python curve calculation, four-model fitting procedure, pinned dependencies and held-out reference results. Start with the [methods guide](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/methods.html) to see how the risk set, leakage checks, censoring weights and calibration affect interpretation. The historical 25,000-application day-30 model results remain separately identified: refitting those requires private daily ledgers that are not in this repository.

## Apply the framework to other decisions

| At the moment of the choice | What you can try |
| --- | --- |
| **Pittsburgh has one challenge left. Use it on strike three?** | Compare the chance of winning the challenge with the chance of a more valuable call later, even when the team is on defense. [Decide with Nick Gonzales](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/abs-replay.html) |
| **If Green Bay kicks a field goal, will it get the ball back with a minute left?** | Move the game clock or take away a timeout before deciding whether to kick or go for a touchdown. [Take the fourth-down call](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/fourth-down.html) |
| **Your home closes in four weeks. Lock the rate or wait for a quarter-point drop?** | Try two real dates. Choose before seeing the next weekly mortgage rates, then change the deadline and see what it means for the monthly payment. [Replay the mortgage decision](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/mortgage-lock.html) |

## Use your own data

Start with four support tickets. One was last seen open on day six. Those six days still count, even though you never saw its closing date. The guide turns the dated updates into a spreadsheet you can use with the same framework. [Use your own data](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/input-guide.html)

For a larger example, compare four forecasts for 180 simulated devices. Each method predicts what will happen to devices it has never trained on. Or try a team decision with only 250 customer calls to give out. [Compare the device forecasts](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#portable-models) · [Choose whom to call](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#pilot) · [Run your first Python study](RUNBOOK.md)

## Choose the right edition

| What you need | Start here | Scope |
| --- | --- | --- |
| Read the current presentation | [Forecast investigation](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#model-judgment) and [methods and limits](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/methods.html) | Current browser presentation. It is separate from the historical release below. |
| Inspect the Python framework and reproduce the complete device example | [180-device study and model guide](labs/your_question/README.md), [runbook](RUNBOOK.md), and [input and parameter reference](docs/PARAMETERS.md) | Current repository source and supported workflows. The device inputs and procedure are included; historical merchant-model refits require private daily ledgers. |
| Reproduce the original offline operator | [Historical v1.0.1 release and assets](https://github.com/andrew-goad/survival-strategy-framework/releases/tag/v1.0.1) and its [version-specific runbook](https://github.com/andrew-goad/survival-strategy-framework/blob/v1.0.1/RUNBOOK.md) | The original four-story interface and question-file patch. This is not an offline copy of every later presentation change. |

For the historical operator, download the named **Survival_Strategy_Four_Stories.zip**, verify it against that release's **SHA256SUMS.txt**, extract it to a new folder, and open **index.html**. GitHub's automatic source archives are tagged source snapshots; they are not the named operator package. See the [edition and release index](release/RELEASE_NOTES.md) before choosing a download.

## Review the evidence

[Business requirements](BUSINESS_REQUIREMENTS.md) · [Validation record](VALIDATION.md) · [Change log](CHANGELOG.md) · [Files and study guides](PROJECT_ARTIFACT_MAP.md) · [Selected AI collaboration excerpts](docs/AI_COLLABORATION.md) · [Public disclosure scope](PUBLIC_DISCLOSURE_POLICY.md)

## License and data sources

Andrew’s original code and documentation are available under the [MIT License](LICENSE). Upstream datasets and materials remain subject to their own terms. See the [baseball data guide](labs/abs_challenges/forecast_study/DATA_ACCESS.md) and the [merchant data source notes](labs/msbf/data/SOURCES.md) for examples.
