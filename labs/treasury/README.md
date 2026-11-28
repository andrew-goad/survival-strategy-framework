# How long does a Treasury yield-curve inversion last?

This study compares the interest rates on two-year and ten-year U.S. government debt. When the shorter-term debt pays a higher rate, how long does that stretch last? Each date with both published rates gives us another observation.

On November 27, 2026 the U.S. Treasury reported a **4.69% two-year par yield** and a **4.94% ten-year par yield**. The ten-year rate was 25 basis points higher. There was no open two-to-ten-year inversion on that observation. The figures are a dated snapshot. Treasury’s annual and monthly XML feeds and its November CSV all contained that row. [Treasury annual table](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve&field_tdr_date_value=2026) · [November CSV](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/all/202611?type=daily_treasury_yield_curve&field_tdr_date_value_month=202611&page&_format=csv)

A bank designing an interest-rate stress scenario has to choose how long to hold an inverted curve. In the observed sample the median duration was **5 paired quote intervals**. **3 of the 25 episodes** stayed inverted through 120 intervals, and one lasted 537. An analyst can use those durations to test how assumptions about persistence change the bank's projected income or economic value. To estimate dollars the bank must supply its own balance sheet, pricing and repricing assumptions. These 25 historical episodes describe a single market series. [OCC interest-rate risk handbook](https://www.occ.gov/publications-and-resources/publications/comptrollers-handbook/files/interest-rate-risk/index-interest-rate-risk.html)

## Define the study

| Component | Definition |
| --- | --- |
| Source and coverage | Official daily Treasury par yields, January 2, 1990 through November 27, 2026. The combined source has 9,233 dated rows and 9,232 with both rates. The single missing pair is October 11, 2010. |
| Spread | Ten-year yield minus two-year yield. One percentage point equals 100 basis points. A negative spread is inverted. A zero spread is flat. |
| Subject and entry | One observed inversion spell. The entry quote is the first negative paired quote following a known nonnegative paired quote. A window beginning with negative quotes cannot establish the spell’s start. Those initial negatives are excluded until the prior sign becomes observable. |
| Clock | Entry is time zero. Duration counts subsequent paired quotes to exit or censoring. A next-quote exit has duration one even after a weekend. The case table also gives elapsed calendar days. A source row missing a yield ends observation at the last usable quote and resets sign continuity. Days when Treasury publishes no row add no quote intervals. |
| Event | The first subsequent published paired quote with spread greater than or equal to zero. A single flat quote ends the spell; later negative quotes can start another. Intraday movements and movements between publications are outside this definition. |
| Censoring | At the study cutoff a spell still inverted receives a zero event flag and the duration observed so far. A cutoff on the entry quote gives zero follow-up; the audit counts that entry separately and the positive-duration starter omits it. |
| Estimator | Kaplan–Meier describes the fraction of entered spells still inverted through a stated interval. The full snapshot observed all 25 endings. The earlier cutoff observed 22 endings among 23 spells, with one still open. The same risk-set and censoring rules work at both dates. |

### Trace the long spell without borrowing the answer

| When | Two-year | Ten-year | Spread | Evidence then available in the replay |
| --- | ---: | ---: | ---: | --- |
| July 5, 2022 | 2.82% | 2.82% | 0 bp | Baseline sign known; the curve is flat. |
| July 6, 2022 | 2.97% | 2.93% | −4 bp | Negative on the next paired quote. Start this episode at zero elapsed intervals. |
| December 29, 2023 | 4.23% | 3.88% | −35 bp | Censor at interval 372 in the dated replay; its eventual duration is unknown at this cutoff. |
| August 26, 2024 | 3.91% | 3.82% | −9 bp | Still inverted. |
| August 27, 2024 | 3.83% | 3.83% | 0 bp | The first nonnegative paired quote ends the episode at interval 537, **783 calendar days** after entry. |

A stricter rule such as requiring two positive readings would answer a different question. Back-to-back episodes can occur around zero. The long spell sits in a cluster of macroeconomic observations, and adjacent spells share policy and market conditions. Daily quote count does not establish a population of thousands of independent market events. Use this application for descriptive timing and scenario design. Estimating recession odds or predicting the end of the next inversion needs a separate outcome, a prespecified model and genuinely later evaluation data.

## Run it offline

Use Python 3.10 or later. From the extracted framework root:

```powershell
python labs/treasury/build_study.py --output runs/treasury-rebuild
python labs/your_question/run_question.py --config labs/treasury/question_2023.json --data labs/treasury/episodes_2023.csv --output runs/treasury-as-of-2023
python labs/your_question/run_question.py --config labs/treasury/question.json --data labs/treasury/episodes.csv --output runs/treasury-all-observed
```

On the Treasury exhibit choose **Stop at 2023** or **Follow to exit**. The workbench link and both direct downloads carry the selected date. The CSV saved in the workbench records that cutoff in `as_of_date` on every row. The downloaded study definition and the native result's censoring rule identify the same date. The 2022 spell is open at interval 372 in the 2023 view and ends at interval 537 in the later view. [December 2023 workbench](../../docs/showcase/index.html?study=treasury&asof=2023-12-29#apply) · [November 2026 workbench](../../docs/showcase/index.html?study=treasury&asof=2026-11-27#apply)

For a manual import of the later snapshot, load **episodes.csv**, map **episode_id**, **elapsed_quotes** and **ended**, and use 20 paired quote intervals for the horizon. The event is normalization to a nonnegative spread. At 20 intervals the full study estimates 16% still inverted, and the earlier study estimates 17.4%. The CSV includes exit dates and end reasons so a reader can trace each outcome. These columns describe what happened after entry; keep them out of predictors. This study deliberately leaves the predictor list empty.

[December 2023 question](question_2023.json) · [November 2026 question](question.json) · [Episode ledger](episodes.csv) · [December 2023 ledger](episodes_2023.csv) · [Compact source rates](daily_rates.csv) · [Dated result](reference-result.json)

### Refresh from Treasury

```powershell
python labs/treasury/prepare_quotes.py --through 2026-11-27 --output runs/new-quotes
python labs/treasury/build_study.py --quotes runs/new-quotes/daily_rates.csv --output runs/replayed-quotes
```

Change the ISO cutoff and use another new directory to request a later snapshot. Supply **--new-snapshot** to the second command to analyze a deliberately updated source. The downloader records the last included source date and raw source hashes. The default builder checks the pinned normalized date-and-rates file before calculating the shipped result. Raw annual XML can acquire new rows or service timestamps. A rebuild through the frozen date compares the normalized paired rates rather than expecting a permanently byte-identical live XML response. The historical worked example requires the archive and all subsequent annual data.

### Provenance and independent checks

The Treasury archive supplies 1990–2024 and annual XML supplies 2025 and 2026 through the stated cutoff. The archived historical CSV is in reverse date order; the compact export sorts dates and retains only its date and two required maturities. Rates are percentages with two decimal places. The calculation uses exact decimal subtraction. November 27's row also appeared in the separate official monthly CSV. One monthly HTML rendering still stopped at November 25. The dated replay uses retrospective published data filtered by observation date. All 8,507 date/two-/ten-year records through 2023 matched the separately frozen 1990–2023 Treasury archive; this check does not reconstruct real-time release vintages. Treasury changed its curve-fitting method on December 6, 2021. [Treasury source inventory and checksums](sources.json) · [Treasury archive](https://home.treasury.gov/interest-rates-data-csv-archive/) · [Earlier archive](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives) · [Curve methodology](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology)

A separate calculation using the Federal Reserve Bank of St. Louis' spread series reproduced each eligible episode through its common November 25 cutoff. Three early positive spreads differed by one or two basis points, with no change in the sign test. The comparison uses the individual agencies’ data as released; the bundled rows come from Treasury. U.S. government-produced rate data are public domain in the United States. [FRED T10Y2Y](https://fred.stlouisfed.org/series/T10Y2Y/) · [U.S. government works, 17 USC §105](https://www.copyright.gov/title17/92chap1.html)
