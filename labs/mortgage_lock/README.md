# Would you lock your mortgage rate or wait?

You close on a home in four weeks. The national average 30-year mortgage rate is 6.35%. You are hoping for a drop of a quarter of a percentage point. How long would you have had to wait for that rate to appear? Two choices in September 2024 let you see how quickly the answer can change. [Play the replay](../../docs/showcase/mortgage-lock.html)

The starting average is the rate used for the **lock** illustration. With **wait**, use the first published weekly average that reaches the target, or the average at the chosen deadline if time runs out. The payment is monthly principal and interest on $350,000 over 30 years. An actual lender quotes its own terms. Taxes, insurance, points, fees, and a closing between weekly releases can change what a buyer pays. [Freddie Mac’s published mortgage averages](https://www.freddiemac.com/pmms/archive?year=2024) · [How a fixed payment works](https://www.consumerfinance.gov/ask-cfpb/how-do-mortgage-lenders-calculate-monthly-payments-en-1965/)

<details><summary>See what happened on the two dates</summary>

On September 5, the published average was 6.35%, about $2,178 per month. On September 19 the rate first reached the 6.10% target, coming in at 6.09%, about $2,119. The illustrated monthly payment was about $59 lower.

September 19 is also the next starting date. The four later averages never reached the new 5.84% target. The October 17 reading was 6.44%, about $2,198. Waiting to that deadline cost about $80 more per month than locking at the start, using unrounded payments for the difference. At a one-release deadline neither target was reached. The single September 26 reading of 6.08% still lowered the second payment slightly. [Dates, rates and four-release paths](replay.json)

</details>

## Did Treasury yields help?

An extra clue can look promising in one period and add little when you need to use it. Across **101 starting weeks in 2024–25**, the mortgage average fell far enough in 11 of 54 starts after a falling ten-year Treasury yield, and in 1 of 47 after a flat or rising yield. All four later releases were available by the end of 2025. In the **43 later starts** with known outcomes through November 25, 2026, only **one** reached the target.

For each calendar-year test, estimate each group’s hit rate from earlier starts with all four outcomes already reported by the previous December 31. Every test week receives a probability. The error score squares the distance between the probability and the actual outcome (1 for a hit, 0 for a miss), then averages over the test weeks. A smaller score is better.

| Decision year | Starting weeks tested | Target reached | Mortgage direction alone | Mortgage and Treasury directions |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 48 | 9 | 0.1494 | 0.1482 |
| 2025 | 49 | 3 | 0.0900 | 0.0920 |
| 2026 through November 25 | 43 | 1 | 0.0426 | 0.0435 |

**Treasury direction added little in this later test.** The year-end 2025 fit used 156 earlier starts, of which 25 reached the target. On the 43 later starts, mortgage direction alone had a slightly smaller error (0.0426) than adding Treasury (0.0435). Using a Treasury quote from one trading observation earlier moved the combined score to 0.0409, a small improvement over mortgage direction alone. A different choice of quote date changed which forecast came closest. These are estimates for a national weekly average. Each household would need its own lender quote.

### How the comparison works

- Starting after the Freddie Mac survey method changed on November 17, 2022, require four earlier and four later published mortgage readings for each starting date. Keep the actual publication calendar, including holiday weeks. The complete sample has 203 starting releases. Each follows the first crossing across the next four releases. Compare rates in integer hundredths of a percentage point to handle an exact quarter-point drop correctly. The deadline limits what we know about a later crossing.
- “Mortgage direction” compares the starting reading with the fourth previous reading. “Treasury direction” compares the most recent 10-year quote dated by the day before the starting release with the quote dated by 28 calendar days before that cutoff. A strict decrease counts as falling. Each group uses (hits + 1) ÷ (starts + 2), which keeps a small training group from assigning certainty. The rule is frozen through the next test year. It is a retrospective, reproducible comparison. The 2026 outcomes were already available when this implementation was built.
- Forecast scores use only origins whose fourth release is inside the test year. The separate 101-week descriptive total includes qualifying origins spanning New Year’s Day 2025. For each fit, we also held back earlier origins that had yet to receive their fourth reading. [All dated starts, direction flags, and outcomes](origins.csv)
- A weekly start can share releases with the next four starts. Treating all rows as independent would exaggerate the evidence. As a sensitivity check, select every fifth origin, repeating for the five possible starting offsets. Inside each set the five-release paths have no overlapping releases. In 2026 two offsets favored adding Treasury and three favored mortgage alone. These small sets contain eight or nine starts each, and only one has a target hit.
- The replay uses dated observations as downloaded for this review. It does not reconstruct the first intraday publication or historic data revisions for every origin. The more conservative test uses the **second-most-recent Treasury trading observation before the mortgage release**, compares it to the quote available 28 days before that observation, and refits the same rules. Both featured Treasury moves still point down. The [full scores and offset checks](replay.json) include this sensitivity.

## Try the framework with these weeks

The included table contains derived event observations. For a week that crosses in the second release, record time 2 and event 1. For a week still waiting at the fourth release, record time 4 and event 0. This curve describes the time to crossing up to the four-release deadline. To reproduce it from the extracted project root, use the same runner as the four-ticket example. The curve follows 203 starts, with 26 crossings and 177 starts still waiting after four releases. The date-ordered tests above provide the separate forecast comparison.

```powershell
python labs/your_question/run_question.py --config labs/mortgage_lock/question.json --data labs/mortgage_lock/origins.csv --output runs/mortgage-curve
```

### How we turn a rate into dollars

For a fixed-rate, fully amortizing loan, divide the annual rate (as a percentage) by 1,200 to get the monthly decimal rate *r*. Monthly principal and interest is **350,000 × r ÷ (1 − (1 + r)⁻³⁶⁰)**. The exponent covers 360 monthly payments. Compare the two unrounded monthly amounts first, then round the difference to the nearest dollar. For example, $2,198.45 − $2,118.72 is about $80 per month. The whole-dollar figures shown separately are $2,198 and $2,119.

## Verify the replay

From the extracted kit, this standard-library Python command checks the decisions and payment math at all four deadlines for both dates, recalculates the yearly forecast scores from the 203 dated starts, and checks the browser data.

```powershell
python labs/mortgage_lock/build_replay.py --check
```

For a full source replay, download both series and run the check again. The packaged hashes cover sorted nonmissing observations, recorded as ISO date and rate in hundredths of a percentage point. This avoids false differences caused by line endings or missing-value formatting. A different observation vintage may produce a different result. Both inputs and all later comparisons end on November 25, 2026.

```powershell
New-Item -ItemType Directory -Force runs/mortgage-inputs | Out-Null
Invoke-WebRequest 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=MORTGAGE30US&cosd=2022-11-17&coed=2026-11-25' -OutFile runs/mortgage-inputs/mortgage.csv
Invoke-WebRequest 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10&cosd=2022-10-01&coed=2026-11-25' -OutFile runs/mortgage-inputs/treasury.csv
python labs/mortgage_lock/build_replay.py --mortgage runs/mortgage-inputs/mortgage.csv --treasury runs/mortgage-inputs/treasury.csv --check
python labs/mortgage_lock/check_with_sql.py --mortgage runs/mortgage-inputs/mortgage.csv --treasury runs/mortgage-inputs/treasury.csv
```

The independent SQLite calculation checks all 203 starting weeks, their event times and Treasury direction flags, and all 12 annual error scores from the two input CSVs.

Freddie Mac supplies the Primary Mortgage Market Survey. The two short paths were checked against its 2024 archive. The Federal Reserve Board supplies the 10-year constant maturity yields. All 1,036 nonmissing Treasury quotes in the source window also matched the Treasury Department archive already used by the framework. The lab distributes the two case excerpts, calculated results and derived starting-week records. Freddie Mac retains the rights to its underlying series. [Freddie Mac 2024 releases](https://www.freddiemac.com/pmms/archive?year=2024) · [Mortgage series and survey-method notes](https://fred.stlouisfed.org/series/MORTGAGE30US) · [Federal Reserve Treasury series](https://fred.stlouisfed.org/series/DGS10) · [Treasury data and sources](../treasury/README.md)
