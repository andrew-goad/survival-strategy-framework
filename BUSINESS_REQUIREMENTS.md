# Business requirements

The business question is how long it takes for something to happen when observation can end before the answer is known. For each study, Andrew's framework identifies who enters, starts the clock at a stated decision date and follows each subject to an event or the end of available evidence. The practical test is whether a reader can explain an observed result, check a forecast on later or held-out observations, and reproduce the same analysis on their own eligible records.

## From a decision to its evidence

| Decision | Where the rule runs | What demonstrates acceptance |
| --- | --- | --- |
| Forecast merchant payoff from day 30 (BR-03, 24, 26) | [Day-30 forecast](labs/msbf_forecast/day30.py) and [larger evaluation](labs/msbf_forecast/day30_25k.py) | The [selected merchants](labs/msbf_forecast/two_merchants/README.md) use only information available by day 30. The [25,000-applicant study receipt](labs/msbf_forecast/receipt_25000.json) supports the check across 3,157 eligible repayment histories. |
| Decide whether to spend Pittsburgh’s last challenge (BR-21–23) | [Eligible future opportunities](labs/abs_challenges/forecast_study/targets.py) and [forecast model](labs/abs_challenges/forecast_study/model.py) | [Comparable waits](labs/abs_challenges/forecast_study/data/comparable-waits.json) separate official overturns from tracking-based labels. [Later-game evaluation](labs/abs_challenges/forecast_study/README.md) compares predictions with observed frequencies. |
| Decide whether a late field goal leaves Green Bay time to get the ball back (BR-20, 27) | [Construct fourth-down decisions](labs/fourth_down/build_cohort.py) and [score later games](labs/fourth_down/forecast.py) | [Decision-level checks](review/rc4/football-reconciliation.json) trace returns to subsequent snaps. Games stay together during testing. The result describes what followed observed decisions. |
| Lock a mortgage rate or wait (BR-27, 28) | [Mortgage replay](labs/mortgage_lock/build_replay.py) | [Rate reconstruction](review/four-stories/mortgage-check.json) checks 203 starting weeks. [Decision checks](review/four-stories/mortgage-render.json) cover two buyers, two choices and four deadlines. |
| Ask a new question (BR-09, 11, 12, 15–17, 29) | [Prepare first-event records](labs/your_question/INPUT_GUIDE.md), [estimate a curve](labs/your_question/run_question.py) and [compare four models](labs/your_question/compare_models.py) | [Curve tests](tests/test_own_question.py) and [model comparison tests](tests/test_portable_models.py) exercise the published input and output contract. The [runbook](RUNBOOK.md) gives the commands. |

## Four reader decisions

| Reader need | What the framework must do | Acceptance evidence |
| --- | --- | --- |
| **BR-26 · Turn a personal forecast into a plan.** | Put the two-business choice first. End that story by adding individual payoff chances and comparing the resulting total with 1,576 observed payoffs out of 3,157 simulated repayment histories. | The next action opens the portfolio result. Its three forecasts predict 1,579, 1,872 and 1,828 payoffs. |
| **BR-27 · Preserve the information available at each decision.** | Link directly to the Pittsburgh challenge, the Green Bay field goal and two historical mortgage choices. In the mortgage replay, stop at the first published weekly average at least a quarter percentage point below the starting rate, or the reader’s deadline. | Neither the mortgage choice nor an earlier replay reveals rates past its stopping point. The reader can choose again on September 19 and change the deadline to a single release. |
| **BR-28 · Test what the extra information buys.** | Freeze the mortgage-only and mortgage-plus-Treasury rules before each test year. Score the same later starting weeks. Use outcomes that had finished by the training deadline. | Show supporting data for both September starting dates, the 43 later starts and the sensitivity to which dated Treasury quote is used. [Reproduction guide](labs/mortgage_lock/README.md) |
| **BR-29 · Give readers a path to a question of their own.** | Feature the four-ticket input guide beside the four decisions. Link it to model comparison and the optional 250-call exercise. Support rendered Pages, an owner preview and a locally extracted kit. | The public README target opens a rendered decision. A served extraction can offer a ZIP only when one is available. The staged ZIP matches the intended checksum. |

## Start with a decision the reader can make

| Reader question | How the exhibit answers it |
| --- | --- |
| **BR-24 · Who will finish paying over the next month?** | Pick two businesses in the same synthetic sales scenario using facts recorded by day 30. Show equal-looking balances and average daily payments. Keep both later balances and payoff dates behind a reveal. Show how the same idea performed across every eligible repayment history in the larger study. [Selection and checks](labs/msbf_forecast/two_merchants/README.md) |
| **BR-25 · How do I use this on a different question?** | Each main exhibit identifies who or what is followed, what ends the wait and how far the records go. Let readers inspect what was known before revealing later evidence. The input guide works from support ticket dates to a downloadable example a reader can run offline. [Try it with four tickets](docs/showcase/input-guide.html) |

## The last-challenge decision

| Requirement | Observable outcome |
| --- | --- |
| **BR-21 · Reconstruct the reader’s choice.** | Show the original call, count, score, outs, bases and Pittsburgh’s inventory before the ruling. Each button opens the two estimates. Keep the historical result and pitch location behind a separate reveal. |
| **BR-22 · Follow the team and its resource.** | Start from an adverse call the team passed with one challenge left. Count a later correctable pitch with a strictly higher expected-run swing in either batting or fielding role. Preserve negative endings and compare results when ambiguous tracked pitches are classified differently. |
| **BR-23 · Respect the date of the case.** | Build both displayed estimates from games before April 10, separately validate the actual frozen estimators on later whole games, and state what is known about comparable situations. The current-pitch estimate uses official rulings on elected attempts. The later estimate can use retrospective tracking for outcome construction. |

[MLB definitions and evidence](labs/abs_challenges/README.md) · [Case review instructions](review/rc5/AUDIT.md)

## Evidence at the moment of decision

| Requirement | Operator path and expected outcome |
| --- | --- |
| **BR-15 · Fit on information available at entry.** | Check the actual predictor values selected by the CSV mapping before a single fit or model comparison. A renamed exact duplicate of the outcome or follow-up duration fails before model results are installed. Valid entry-time measurements still fit. Analysts document availability for other plausible proxies. |
| **BR-16 · Score tied follow-up consistently.** | Event-first IPCW gives observed failures weight 1/G(T−), controls observed past the horizon 1/G(h), and earlier censorings zero. Estimate G from the training fold. The three-subject example gives weights 1, 3 and 0. Constant survival forecasts 0.50 and 0.75 have respective Brier errors 1/3 and 1/4. Apply the same convention to native reporting, portable comparisons and the retention benchmark. |
| **BR-17 · Report the first median crossing.** | Evaluate survival after events at each time, including the exact 50% boundary. Both supplied ticket cohorts reach their median on day 12. A curve genuinely above 50% at that time remains eligible for a later crossing. |
| **BR-18 · Preserve forecast inputs.** | The two day-30 forecast helpers reject a report path that names the same file as a training ledger, holdout ledger or required endpoint extract. Validate this before report writing, including alternate names for the same file. |
| **BR-19 · Preserve the evidence cutoff across interfaces.** | The Treasury chart, workbench link, exported rows, question definition and native replay agree on the selected date. The 2023 replay retains a censored 372-interval spell and has 4/23 event-free at interval 20. The later view has 4/25. When a reader replaces the preset with a local file, remove the preset identity from the address. |
| **BR-20 · Give each public forecast a decision and a benchmark.** | For NFL fourth down define a return on a later possession, distinguish return with at least 60 seconds in regulation and test on later games. Count the observed action once, with all decisions from a game in one split. For MLB validate passed-up eligibility, inventory and comparative value before estimating the wait for a better challenge. |

[Regression controls and re-audit checks](review/rc4/closure.md) · [Portable tests](tests/)

## Original retention framework

The [original requirements](docs/Survival_Strategy_Framework_Business_Requirements_Document.pdf) and [July validation summary](tests/Survival_Strategy_Framework_Validation_Summary.pdf) define the governed synthetic customer-retention study. The July [source revision](https://github.com/andrew-goad/survival-strategy-framework/tree/620991e428942b0cc09faaafc111670ad35deca2) identifies that implementation. The [archived outputs](outputs/README.md) belong to that historical run. The kit includes the revised [native engine](src/survival_strategy_framework.py) for fresh runs.

| Original requirement family | What the engine does, in order | Evidence an operator can inspect in a run |
| --- | --- | --- |
| Data (`SSF-DATA`) | Generate or accept subject records. Validate identity, duration, event and baseline predictors before fitting. | `input_snapshot.csv` and `input_validation.csv` record who entered and what was checked. |
| Personas and forecast (`SSF-PER`, `SSF-MOD`) | Fit descriptive customer groups. Separately fit a penalized Cox model to entry-time predictors and measure performance on held-out subjects. | `persona_profiles.csv`, `cross_validated_predictions.csv`, `calibration_metrics.csv` and `proportional_hazards_test.csv` show the groups, estimates and model checks. |
| Target and scenarios (`SSF-RISK`, `SSF-SCN`) | Rank risk, select the target cohort and compare each configured change on the same customers. A projected change is a reason to design a pilot. Its treatment effect requires new evidence. | `target_cohort.csv`, `scenario_change_audit.csv`, `scenario_target_scores.csv` and `scenario_results.csv` connect each decision to the affected records. |
| Validation and governance (`SSF-VAL`, `SSF-GOV`) | Archive inputs, settings and reports, record acceptance checks and verify the completed run. | `acceptance_checks.csv` records the decision. `run_metadata.json` and `artifact_manifest.json` identify the run and its files. Use the [run verifier](src/verify_run.py) for a new archive. |

All customer-retention and merchant results in these exhibits come from synthetic studies.

## Applying the framework to a new domain

An analyst must be able to start with a question of their own. The framework first asks what counts as an event, who enters observation and how long each subject remains under observation. It then allows the analyst to read the same curve in the context of an operational decision. Attrition, first service interruption and full repayment each have a different meaning for the event.

| Requirement | Observable acceptance |
| --- | --- |
| **BR-08 · Teach a survival curve from identifiable observations.** | The first screen identifies the reusable framework and opens a dated decision. In the curve lesson a reader can change time, connect an event or a censoring mark to a subject, and reconcile the step height to the number at risk. |
| **BR-09 · Run an unfamiliar question.** | In the workbench a reader can map their own ID, duration and event fields and choose a unit and horizon. A downloaded config and CSV reproduce the same curve in the Python starter. The starter rejects invalid event flags and duplicate subjects. |
| **BR-10 · Transfer the method to two studies.** | Readers can move directly to the original retention study or the merchant-financing application and identify the event, time origin and meaning of an event-free outcome in each. Observed curves, modeled forecasts and the comparison horizon are identified where the results appear. |

## From the input file to a checked result

| Requirement | Implementation and observable acceptance |
| --- | --- |
| **BR-11 · Prepare a valid first-event cohort.** | A reader can collapse time-stamped ticket updates through a named cutoff, identify each subject’s first event or last confirmed follow-up, and name which numeric predictors were known at entry. The blank CSV, filled example and JSON agree on column roles and units. [Input guide](labs/your_question/INPUT_GUIDE.md) |
| **BR-12 · Evaluate four methods on a reader’s own data.** | Read the declared columns and horizon through the shared adapter. Fit a training-cohort Kaplan–Meier baseline, penalized Cox, Weibull AFT and a survival forest. Each eligible subject receives all four predictions in the same held-out fold. Estimate model scaling and censoring weights on training data. Check risk-set support, show probability error and calibration, and give a defined horizon AUC only when test folds contain the required outcomes. Emit a local row-level CSV, aggregate HTML and a receipt with input, implementation and output digests. [Comparison code](labs/your_question/compare_models.py) |
| **BR-13 · Show what a cutoff allows the analyst to know.** | Build Treasury spells from a negative ten-minus-two-year spread until the next observed nonnegative spread, nominations from formal submission to disposition, Thanksgiving NFL games from kickoff to the first score, and World Series games through the first scoring half-inning. Relate the clock, event, at-risk denominator and earlier cutoff to the source in each exhibit. Preserve the full synthetic retention experiment and MSBF use cases for predictive and strategy comparisons. [Treasury](labs/treasury/README.md) · [Senate](labs/politics/README.md) · [NFL](labs/sports/README.md) · [MLB](labs/baseball/README.md) |
| **BR-14 · Use the right clock for a cultural question.** | Freeze the same 19 Grey’s Anatomy season breaks on two calendar dates and reproduce the wait to the next U.S. premiere using dated broadcasts. For Dexter define eligibility from the original pilot, measure the first confirmed in-story death in numbered episodes, show aggregate results on the curve, and place character-specific outcomes inside a spoiler disclosure in the exhibit. Give the source, clock, cutoff and local rerun for each. [Broadcast study](labs/television/README.md) · [Episode study](docs/showcase/dexter.html) |

## From source evidence to a decision

BR-01 and BR-02 describe the supporting matched-merchant study. The visitor enters the four-story collection through the day-30 case in BR-24 and BR-26.

| Requirement | Implementation and observable acceptance |
| --- | --- |
| **BR-01 · Show who enters each funded book.** A financing decision determines who can contribute repayment time. | From 25,000 applicants, show 176 of 3,337 Baseline-funded merchants open on day 120 and 43 of 1,005 stress-funded merchants open. On the same 1,005 funded merchants, the open count increases from 36 to 43. Label the two denominators. Leave unfunded merchants outside the repayment risk set. |
| **BR-02 · Trace payoff through time on comparable contracts.** | In the separate 750-applicant Local GUI study, distinguish 35 merchants funded under both scenarios from the 34 whose five contract terms match. On matching terms, each median is day 47. By day 120, 34 Baseline paths and 33 stress paths have paid. Count the first contractual payoff once and carry an outstanding receivable through its final observed day. Show the paired paths for M000462, including its day-111 Baseline payoff and $3,743.44 stress balance at day 120. |
| **BR-03 · Forecast only with information available by day 30.** Among funded advances still outstanding after day 30, estimate payoff by calendar day 60 or 90. | Fit on the 750-applicant Local DBeaver campaign's 100 eligible scenario paths from 82 merchants. Evaluate on the separate 2,500- and 25,000-applicant campaigns, with 327 and 3,157 eligible paths, respectively. Preserve merchant grouping when resampling paired scenarios. Compare a training-only calibrated repayment-pace rule with cohort Kaplan–Meier and two Cox models. The calibrated rule has the lowest observed Brier error at both horizons in both holdouts. The smaller holdout's intervals for its advantage over expanded Cox include zero. |
| **BR-04 · Identify what a reader can reproduce from the release.** | The public payoff exhibit includes six source-checked extracts. The separate day-30 experiment supplies aggregate synthetic receipts and code for an operator with the matching daily ledgers. A clean checkout supports reading those forecast results. Rebuilding them requires supplying the relevant source campaigns. Reconcile the second holdout's day-120 outstanding balances to the corresponding public endpoints. |
| **BR-05 · Compare customer forecasts fairly.** | In the archived 7,500-customer retention study use the same five held-out folds and known-at-start predictors. Compare Kaplan–Meier, the original and lighter-penalty Cox specifications, Weibull accelerated failure time and a random survival forest. Show probability error, calibration and event capture at supported horizons. Explain why a ranking can change without changing an actual customer's outcome. |
| **BR-06 · Turn risk scores into a feasible outreach decision.** | Count individuals against a declared capacity. Break identical risk scores by ascending governed ID and disclose realized coverage. In the original cohort, compare the 250 highest-risk customers with the 250 largest projected onboarding gains among the same 1,875 candidates. The two lists share zero IDs. Prospective assignment and subsequent outcomes would be needed to estimate the intervention effect. |
| **BR-07 · Make a new run reviewable.** | Check scoring-time eligibility, source schema, outcome fields, scenario domains and the complete scenario-by-target grid. Make fold membership invariant to input row order. Capture generator and model seeds separately, config, file hashes, acceptance status and any failure. A relocated study with the same evidence verifies. An omitted scenario, altered file or failed acceptance gate stops verification. |

The [payoff definitions](labs/msbf/README.md), [day-30 holdout receipts](labs/msbf_forecast/), [retention specifications](labs/retention/README.md), [run instructions](RUNBOOK.md) and [validation record](VALIDATION.md) connect these requirements to data, implementation and tests.
