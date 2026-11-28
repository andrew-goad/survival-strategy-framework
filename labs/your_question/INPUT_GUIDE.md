# Prepare a first-event study

Think of a ticket that opened on Monday. If it closed on Friday, you saw how long it took. If it was still open when you checked on Friday, you know it took at least that long. Give each ticket one row. Record how long you followed it and whether you saw it close.

[Interactive input guide](../../docs/showcase/input-guide.html) · [Open the local CSV workbench](../../docs/showcase/index.html#apply)

## The CSV

| Column role | Required content | Support-ticket example |
| --- | --- | --- |
| Subject ID | Give each ticket or person a unique ID. Keep one row per ID and store it as text. | `ticket_id` |
| Elapsed time | Enter a number greater than zero. Count from the start until the event or the last time you knew it had not happened. Use the same unit (such as days) in every row. | `elapsed_days` |
| Event flag | Enter `1` if you saw the event. Enter `0` if the record ended first. | `resolved` |
| Optional baseline predictors | For a forecast, you can add numbers you knew at the start. Write down when they were measured and what their units are. For a simple curve, the first three columns are enough. | Workload when a ticket opens. In the larger device study, load and age at installation. |

Save UTF-8 comma-separated data with one header row and distinct, nonblank names. Keep each role in its own column. The question JSON maps your headers to roles; your file can keep its original names. Declare the question, eligibility/start, event, censoring rule, unit, and decision horizon. Use a stable pseudonymous ID and exclude unused sensitive fields before sharing an export. The web workbench reads the CSV locally and its CSV download can retain extra columns.

## Work through four tickets

All dates below are in 2025. Freeze the source history at **March 31**. Use calendar-day differences, with the opening date at day zero. Retain each eligible ticket once.

| Ticket | Opened | Evidence through cutoff | Observation ends | Elapsed | Flag |
| --- | --- | --- | --- | ---: | ---: |
| T01 | Mar 1 | Resolved Mar 11 | First resolution, Mar 11 | 10 | 1 |
| T02 | Mar 17 | Verified open on Mar 31 | Study cutoff, Mar 31 | 14 | 0 |
| T03 | Mar 10 | Last verified open on Mar 16 | Last contact, Mar 16 | 6 | 0 |
| T04 | Mar 21 | Verified open on Mar 31. An Apr 2 resolution belongs to later follow-up. | Study cutoff, Mar 31 | 10 | 0 |

If a system writes one record per day or status change, start from the [dated source history](input-example/ticket-history.csv). Identify the opening and first eligible event per ID. With no observed event, choose the last date the source establishes that the subject is still event-free, capped at the study cutoff. Follow-up can end on a different date for each subject. Verify that your source actually observes events throughout the counted period. Where evidence is insufficient, resolve the record from the source or document the exclusion.

The resulting [four-row study CSV](input-example/tickets.csv) and [question definition](input-example/question.json) run directly:

```powershell
python labs/your_question/run_question.py --config labs/your_question/input-example/question.json --data labs/your_question/input-example/tickets.csv --output runs/ticket-curve
```

Open `curve.svg` and `result.json`. At day 6, T03 leaves follow-up without a resolution. At day 10, three tickets remain at risk immediately beforehand. One resolves and one leaves observation. The estimated probability of still being unresolved through day 10 is **2/3**. The probability of first resolution by day 10 is **1/3**. The two tickets leaving at the same moment both contribute to the denominator. Median resolution time remains unknown at the end of the study.

## Design decisions before fitting

- **Availability.** A task’s initial workload is eligible as a predictor. Its final handling time, number of later escalations, days to closure, and final disposition use information unavailable at entry. Selecting any of them would leak future information into the forecast.
- **Dates and horizon.** Choose a stable timezone and an elapsed-time unit with enough resolution for the event. A true same-day event can have a positive duration in hours. If precise timing is unavailable, document the sampling scheme and choose an appropriate estimator. Adding an invented day changes the risk set. An event after the decision horizon still has flag 1 when it occurs during observed follow-up. Only the horizon reading stops at the chosen horizon.
- **Censoring.** A zero flag requires an actual last verified event-free observation. A blank outcome, missing extract row or unobserved status change needs investigation. If rapidly worsening cases disappear from follow-up, Kaplan–Meier can give a biased picture. A permanent exit that prevents the event may call for a competing-risk analysis.
- **Eligibility and dependence.** Subjects enter event-free under a common definition of time zero. Put repeated updates for an ID into the same subject history. Recurrent events, observation beginning after risk has already started, interval-only event times, or related subjects across folds need an explicit study design.
- **Predictive modeling.** Declare entry-time numeric predictors in `predictors` and ensure sufficient subjects, events and follow-up around the chosen horizon in each training and test fold. Reserve later information for validation. Use the [180-device CSV](equipment.csv) and its [two-predictor question](question.json) for the fitting example.

## Compare fitted models on your own predictors

Use the Python environment in the [runbook](../../RUNBOOK.md). The equipment example uses `baseline_load` (fraction of rated capacity) and `age_at_install` (months) recorded at commissioning. Its [question file](question.json) lists both under `predictors`. From the extracted project's root:

```powershell
python labs/your_question/compare_models.py --config labs/your_question/question.json --data labs/your_question/equipment.csv --output runs/device-comparison
```

Open **comparison.html** from the results folder to see the held-out error chart, ranking estimates and predicted-versus-observed event-free probabilities for your study. The report uses aggregate measurements and works offline.

To apply the comparison elsewhere, replace the config and CSV paths with your files, select your entry-time predictors and choose a fresh output directory. The four-ticket teaching study supports inspection of its curve. Its single observed resolution provides too little evidence for a held-out model comparison.

[Blank three-column CSV](input-example/blank-template.csv) · [Model and run instructions](../../RUNBOOK.md) · [scikit-survival introduction](https://scikit-survival.readthedocs.io/en/stable/user_guide/00-introduction.html) · [Competing outcomes](https://scikit-survival.readthedocs.io/en/stable/user_guide/competing-risks.html)
