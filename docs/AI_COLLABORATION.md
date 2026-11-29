# Which merchant will pay off by day 60?

In Andrew Goad’s Survival Strategy Framework, two simulated businesses each owed about $4,440 on day 30. Their balances were 42 cents apart. One had paid an average of $292 a day and the other $73. Which payoff would you count on in the next month? [Make your prediction](https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#day30)

## A good clue for two businesses missed the portfolio total

In the later ChatGPT build discussion, Andrew asked whether the merchant opening was the strongest story and asked for it in everyday language. A review he brought back proposed showing two businesses side by side. Andrew approved the four-story lineup. In the finished exhibit, the faster payer finished on day 47. The slower payer still owed $2,077.78 on day 60 and finished on day 87. The pair was chosen using only information available on day 30. [See how the two merchants were chosen](../labs/msbf_forecast/two_merchants/README.md)

Could a finance team use that clue across the portfolio? The model divided the balance by average daily payments, then used a separate synthetic training group to estimate the chance of payoff. The test covered 3,157 repayment histories still open on day 30. A merchant financed in two scenarios contributed two histories.

| Payoffs by day 60 | Out of 3,157 open histories | Share |
| --- | ---: | ---: |
| Model forecast, adding up the payoff probabilities | About 1,872 | 59.3% |
| Payoffs observed in the simulation | 1,576 | 49.9% |

A team planning around that forecast would have expected about 296 more payoffs than occurred. [Compare the forecast methods](../labs/msbf_forecast/README.md) · [Check the validation record](../VALIDATION.md)

## March 20, 2026 · Make the model usable by another analyst

Andrew asked Gemini for ideas for a Python Cox model, which studies how long it takes an event to happen. Gemini proposed techniques and drafted code. Andrew specified who needed to use it.

> “Within code comments at the top, please include a simple job aid that provides guidance to non-python, non-statistician users.” — Andrew to Gemini

He asked how users should interpret the output and when to adjust settings such as 0.1 and 0.05. Gemini explained the settings. When earlier additions went missing, Andrew requested the full script and job aid again. The current guide walks through a support ticket last seen open on day six. Those six days count as follow-up. Its eventual closing date is unknown. [Work through the four tickets](../labs/your_question/INPUT_GUIDE.md) · [Model settings](PARAMETERS.md)

## September 10, 2026 · Decide what the churn result supports

Reviewing the finished demonstration with ChatGPT, Andrew asked, “For every important quantitative result, preserve its denominator, comparison basis and scope.” For the same 1,875 high-risk simulated customers, the model estimated a 52.86% drop in average relative hazard after three hypothetical changes. Here, hazard is the rate of churn among customers who have stayed until that point. Repeating the original inputs left the average at 10.8997 both times. ChatGPT wrote, “Those numbers describe a controlled synthetic demonstration.” Estimating how many real customers a program saved would require evidence from the program in use. [Inspect the scenario and its control](../outputs/scenario_results.csv)

*Sources.* The March account comes from Andrew’s Gemini activity and the September review from his ChatGPT export. The later four-story decision comes from the owner-supplied build discussion and review handoff.
