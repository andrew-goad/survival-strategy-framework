# How long does a Supreme Court nomination stay pending?

Sixty days after submission, 13 of 20 Supreme Court nominations were still pending. Five had been confirmed and two withdrawn. If you want to know how long the Senate has a nomination on its desk, both confirmation and withdrawal end the wait. If you want to know how long it takes to win confirmation, a withdrawal has a different meaning.

## Define the clock

| Field | Study definition |
|---|---|
| Cohort | All formal U.S. Supreme Court submissions dated January 1, 1981 through December 31, 2022. These bounds start with the first calendar year of the Reagan administration and end with the last calendar year of the 117th Congress. The completed calendar years give repeatable inclusion rules across administrations. |
| Unit | One formal submission identified by its presidential nomination number and Congress. Twenty submissions concern nineteen people. |
| Entry | The date on the president’s nomination letter to the Senate, the date convention in the historical table. |
| Exit | First definitive disposition of that submission, whether confirmation, rejection, withdrawal or return. Hearings and intermediate procedural votes keep the clock running. |
| Elapsed time | Calendar-date difference. The day on the letter is day zero. A disposition on the cutoff day is observable. |
| Censoring | An entered submission still pending when observation ends contributes its elapsed days with an event indicator of zero. A nomination dated after the cutoff has yet to enter. |
| Horizon | Day 60 after each individual nomination letter. |
| Inputs | `nomination_id` identifies the submission, `days_pending` gives elapsed time and `disposed` is the event flag. `status_as_of` explains the observed outcome. The model uses no predictors. |

The 20 outcomes comprise 16 confirmations, two withdrawals, one rejection and one return. The first time the estimated pending share reaches one half is day 66. One submission lasted beyond day 108. The Senate returned Merrick Garland’s nomination at day 293. The plateau and final step therefore reflect one observation.

### What was known on October 15, 2020?

Amy Coney Barrett’s letter was dated September 29. The October 15 snapshot records 16 days of follow-up, a pending outcome and an event flag of zero. The full historical record shows confirmation on October 26, day 27. Ketanji Brown Jackson’s 2022 nomination enters only the later cohort. Compare the two CSVs to see how a cutoff determines the evidence available.

John Roberts illustrates the choice of unit. His July 29, 2005 submission for an associate seat was withdrawn September 6. The September 6 submission for chief justice was confirmed September 29. Combining those rows into a single person-level trajectory would change the question.

### Distinguish pending from confirmed

| State by day 60 | Nominations | Share |
|---|---:|---:|
| Confirmed | 5 | 25% |
| Other disposition, both withdrawals | 2 | 10% |
| Still pending | 13 | 65% |

All 20 submissions have known day-60 status or an earlier disposition. Direct proportions therefore identify the three mutually exclusive states in this historical cohort. The complement of the Kaplan–Meier pending estimate is 35%, covering all seven dispositions. For a prospective cohort with censoring before the horizon, outcome-specific cumulative incidence would address the confirmation question in the presence of competing outcomes. The small historical sample supports a descriptive timeline and supplies little evidence for individual forecasting or causal explanations.

## Reproduce the study

Run from the repository root with Python 3. The outputs go to a new directory of your choice.

```powershell
python labs/politics/build.py --output rebuilt-politics
python labs/your_question/run_question.py --config rebuilt-politics/question.json --data rebuilt-politics/cohort.csv --output results-politics
python labs/your_question/run_question.py --config rebuilt-politics/question.json --data rebuilt-politics/cohort-2020-10-15.csv --output results-politics-2020
```

Each run writes a Kaplan–Meier curve, an SVG and a JSON receipt with counts, horizon support and input hashes. The final cohort has 20 observed dispositions. In the earlier snapshot, 18 of the 19 submissions have reached disposition, with one administratively censored.

## Trace the source

`nominations.csv` retains the dates, seat, formal identifier and terminal outcome. `extract_source.py` recreates this small extract from the two historical U.S. Senate pages. For the general list’s “no action” entry for Garland, the January 3, 2017 floor record supplies the formal return and date. The complete dataset uses the Senate’s dated nomination letters consistently. [Senate historical nominations and definitions](https://www.senate.gov/legislative/nominations/SupremeCourtNominations1789present.htm) · [January 3, 2017 Senate floor activity](https://www.senate.gov/legislative/LIS/floor_activity/2017/01_03_2017_final114_Senate_Floor.htm)

```powershell
curl.exe -fsSL https://www.senate.gov/legislative/nominations/SupremeCourtNominations1789present.htm -o senate-list.html
curl.exe -fsSL https://www.senate.gov/legislative/LIS/floor_activity/2017/01_03_2017_final114_Senate_Floor.htm -o senate-floor.html
python labs/politics/extract_source.py senate-list.html senate-floor.html recovered-nominations.csv
Get-FileHash -Algorithm SHA256 recovered-nominations.csv
```

The reviewed extract SHA-256 is `3ab6fa426c575b68e1bbb16ca47639ee5483f73a23ea3b72681368c47d8fc6c0`. The extractor writes UTF-8 and LF endings. At retrieval, the source HTML digests were `c52dbe7b52ac3b7b1825427598e68a230ef62bbc541676420b060be35faab5ad` and `38889b0fdcedc3deaebb795728a2f412ac6cdb26ff0b46fd78241c5eb248f652`, respectively. Website navigation or markup can change independently of the historical data.
