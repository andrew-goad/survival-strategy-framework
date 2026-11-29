# Which merchant will finish paying in the next 30 days?

**Both owe about $4,440.** On August 24, the thirtieth monitoring day in Andrew Goad’s 25,000-application synthetic study, two businesses in the Baseline scenario had balances just 42 cents apart. The finance team already knew how much money each had sent in. It still had to decide which payoff to expect in the coming month.

| Information available at the close of day 30 | M006449 | M011187 |
|---|---:|---:|
| Business | Restaurant | Construction |
| Baseline advance | $10,800 | $5,000 |
| Agreed share of eligible sales | 9.5353% | 10.7766% |
| Monitoring status at the close of day 30 | Current | Current |
| Opening contractual receivable | $13,210.01 | $6,637.77 |
| Payments collected in the first 30 days | $8,771.40 | $2,199.58 |
| Balance outstanding | $4,438.61 | $4,438.19 |
| Mean collected per day, including days with no payment | $292.38 | $73.32 |
| Additional days to pay at that pace | 15.2 | 60.5 |

**Make your choice before opening the outcome.** The remaining-days estimate divides the current balance by mean daily payments using full precision. Under sales-based financing, later sales can change what the business pays.

<details><summary>Reveal the later payments</summary>

M006449 finished on day 47. M011187 still owed $2,077.78 on day 60 and finished on day 87. The measured event is the first zero closing balance. An open balance on day 60 leaves the payoff time ahead of that horizon.

[Restaurant monitoring record](https://andrew-goad.github.io/merchant-sales-based-financing-strategy-simulator/#study=aws25000&merchant=006449&day=30&view=monitoring) · [Construction monitoring record](https://andrew-goad.github.io/merchant-sales-based-financing-strategy-simulator/#study=aws25000&merchant=011187&day=30&view=monitoring)

Across both scenarios, 1,576 of 3,157 paths still owing on day 30 paid by day 60. The pace model had assigned 1,389 paths a 100% payoff estimate, yet 39 of them still owed money on day 60. It learned the relationship between pace and payoff on a separate synthetic training population of 100 eligible paths. Its two case predictions were 100% and 13.0%. Those are model estimates for a time horizon; they carry no guarantee for either merchant.

</details>

### How the cases were chosen

We started with the 2,464 Baseline paths that still owed money after day 30. Their median balance was $4,852.62. We considered balances within 20% of that amount and two groups defined only by information already available: 15–25 or 45–75 additional days at first-month pace. We chose one from each group to minimize the absolute difference in their balances. Ties resolve by closeness of their average balance to the portfolio median, then by merchant ID. This is a deliberately matched teaching example. The full holdout supplies the forecast evaluation. Training and holdout use separate synthetic populations on an overlapping simulation calendar.

### Verify or reuse

Run the packaged check offline using Python 3.11 or newer. It checks both case calculations, the published day-120 endpoints, the population receipt and the browser payload.

```powershell
python labs/msbf_forecast/two_merchants/verify.py
```

For an independent replay of case selection and later cash flows, add `--holdout` followed by the original 25,000-campaign capture ZIP or its daily CSV. Add `--training` with the original 750-campaign ZIP or its daily CSV to refit the day-60 pace model. That option uses scikit-learn. The study guide gives the original archive names, required inputs and commands for running a fresh study. [Day-30 forecast methods](../README.md)

The [portable case facts](cases.json) include hashes of the two original daily ledgers, the public endpoints, their upstream manifest, and the aggregate forecast receipt. The [offline browser payload](cases.js) contains the same object. Run `python labs/msbf_forecast/two_merchants/verify.py --emit-js` to print it.

The public MSBF evidence directory publishes the 25,000-campaign endpoints under Andrew R. Goad’s MIT repository license. The private daily archive has no separate redistribution notice in its capture package. This exhibit distributes calculated case summaries and original-input identities. The underlying private ledgers stay with their owner. [Public evidence and license](../../msbf/data/SOURCES.md) · [MSBF source repository](https://github.com/andrew-goad/merchant-sales-based-financing-strategy-simulator)
