# Change log

## v1.0.1 · Choose one deadline per question

A hand-edited question with a repeated property now stops before a summary or fitted forecast is produced. The error identifies the repeated name. A five-day question and a ten-day question still run independently. The release keeps the four stories and their saved study results.

## Public repository and website · November 2026

The merchant forecast reveal identifies which model gave the most accurate individual probabilities. Its evidence table reports the Brier scores. The landing link now includes an illustrated preview of the two day-30 cases. The repository includes an MIT license, a direct download of the audited operator and an automated source-manifest check. See the [publishing guide](release/PUBLISH.md) to refresh and verify the source inventory after edits.

## v1.0.0 · Baseball data access and release downloads

Removed the season pitch ledger (366,426 takes) and the table derived from it (95,251 pass decisions) from distribution. The Gonzales page keeps both forecasts and the historical reveal available offline. Its [source guide](labs/abs_challenges/forecast_study/DATA_ACCESS.md) tells an analyst how to rebuild the season using upstream data. The study and verification commands now identify which checks need external inputs.

The release description opens directly on the four stories and includes instructions for offline use. The asset inventory and validation evidence identify the exact preview PDF linked from the owner page. This corrects the earlier mismatch between the checksum for the locally built PDF and the bytes readers downloaded.

## Publication documentation

The [requirements](BUSINESS_REQUIREMENTS.md) now trace the four visitor decisions and the bring-your-own-data path to their implementations and acceptance evidence. The original customer-retention requirements map to the order of operations in the current engine, and the July study links to its own source revision. The [validation record](VALIDATION.md) identifies which package, test suite and browser receipts support each reported count. The [runbook](RUNBOOK.md) gives installation and operating procedures. The [parameter reference](docs/PARAMETERS.md) explains how changing a setting affects the result. This revision changes how an operator installs, runs and checks the framework. The study results cited below retain their original evidence.

## Four-story owner review

The homepage now opens on two simulated businesses, then follows their day-30 forecasts into the finance team's plan. Pittsburgh's last challenge, Green Bay's fourth down and a two-buyer mortgage replay are the three real-world decisions. The support-ticket workbench has its own entrance. The 250-call exercise, the equipment model comparison and additional timing examples are available to readers who want to go further. The original MSBF research remains in the kit.

The new [mortgage replay](docs/showcase/mortgage-lock.html) uses real weekly rates on two September 2024 dates. Readers can shorten their deadline, see which weekly rate they could have acted on, and compare monthly principal and interest on a $350,000 example. The study compares forecasts on later dates and exposes how small changes in the Treasury timing assumption affect the answer. [Observations and reproduction](labs/mortgage_lock/README.md) · [Independent calculations](review/four-stories/mortgage-check.json)

After the merchant portfolio result, direct links carry the reader through Pittsburgh, Green Bay, both mortgage decisions and the four-ticket input guide. Choosing one release now puts the first buyer’s missed target and $34 monthly saving in the same reveal.

The release includes a public README with rendered Pages destinations and an offline README with relative links. The download control checks availability on the host. The optional examples index describes the actual decision on each page, and the field-study pages link back to that index.

| Code in the four-story release | Change and reason |
| --- | --- |
| [Mortgage replay builder](labs/mortgage_lock/build_replay.py) and [SQL check](labs/mortgage_lock/check_with_sql.py) | Added a replay from dated weekly rates. A buyer can wait until a target or deadline, see the monthly payment and test whether Treasury direction adds forecasting value. The SQL check rebuilds the historical starts separately. |
| [Showcase navigation](docs/showcase/index.html) and [download control](docs/showcase/showcase.js) | Connected the exhibits in reading order and checked whether a hosted kit is available before offering the download. A reader can also explore the extracted site offline. |
| [Pages staging](tools/stage_pages.py) | Builds a project site from the operator archive so the rendered website and downloadable kit can be checked against the selected release. |


## Owner review · Two businesses with the same balance

The new opening gives readers the information the finance team had on day 30. Two simulated businesses each owed about $4,440, and their first-month payments averaged $292 and $73 a day. Readers can choose which business will finish paying within 30 more days before seeing either outcome. The larger study follows the choice and shows how often the forecasts were right across 3,157 repayment histories. Selecting a different forecast now updates both its caption and the length of its bar. [Opening case](docs/showcase/index.html#day30) · [Check the two records](labs/msbf_forecast/two_merchants/README.md)

The retention pilot now asks whom to call with 250 available slots. The curve lesson follows eight subscriptions. The spreadsheet guide follows four support tickets from their dated updates into the model. The football, baseball, Treasury, politics and television exercises explain the clock and the evidence a reader could have seen before learning the outcome. Grey’s Anatomy now lets readers decide when to reveal how long the wait lasted. The methods, code and commands sit alongside the examples. [Input guide](docs/showcase/input-guide.html) · [Reader and data checks](VALIDATION.md)

## RC5 owner review · Read both forecasts on one screen

The homepage teaching collection links directly to the Gonzales question. After either choice, the replay places both April forecasts beside the rates observed in subsequent games. Expand **How estimated** for training support and uncertainty, or reveal the actual play separately.

The waiting result now explains how 139 qualifying starting decisions led to 99 distinct later pitches. For 57 of those decisions an official review overturned the later call. For 82, pitch tracking supplied the evidence. [Comparable decisions](labs/abs_challenges/forecast_study/data/comparable-waits.json) · [Verification record](VALIDATION.md)

## 2026.11-rc5 · Pittsburgh’s last challenge

| Change | Why it matters |
| --- | --- |
| Rebuilt the MLB replay around Nick Gonzales at Wrigley. | The reader chooses whether to challenge strike three with Pittsburgh’s last challenge, sees two separately supported estimates and then reveals the actual pitch and the remaining opportunities. |
| Followed both sides of the same team’s remaining regulation pitches. | An opportunity can pass from a hitter to a catcher. A later event must have a strictly larger expected-run swing. A lost last challenge and a game that ends with none are observed endings. |
| Evaluated the April estimates on later whole games. | The retrospective case uses only prior games for fitting. Validation preserves game-level dependence, compares simpler forecasts and measures uncertainty when an unchallenged pitch lies near the ABS boundary. |

A better call came later in 139 of 479 comparable held-out passes (29.0%), below the reconstructed 39.3% forecast. MLB enters the teaching collection as a case in checking calibration for the decision at hand.

[Reader replay](docs/showcase/abs-replay.html) · [MLB results and evidence](labs/abs_challenges/README.md) · [RC5 independent audit prompt](review/rc5/AUDIT.md)

## 2026.11-rc4 · From a forecast to a decision

| Change | Why it matters |
| --- | --- |
| The home page opens with day-30 merchant payoff and a 250-slot retention pilot. | Readers make a choice using information available at the decision date and then reveal the result. The merchant comparison measures forecasting error. The onboarding scenario illustrates two targeting rules that a team could pilot. |
| Single-model fitting and model comparison check for predictors that duplicate duration or event. | A renamed outcome inflated held-out concordance from 0.6051 to 0.9689 in RC3. A measured entry-time predictor still fits. Column names alone cannot establish when a feature became available. |
| Native, portable and retention scoring share the event-first censoring-weight calculation. | The event uses censoring survival just before its time. A subject observed beyond the horizon uses censoring survival at the horizon. On the three-subject fixture this changes which of two forecasts has less error. Device and retention outputs were regenerated. |
| The reusable curve recognizes the first time survival reaches exactly one-half. | In both 24-ticket counterexamples the median is day 12. A value genuinely above one-half must wait for a later crossing. |
| Both optional payoff helpers check the report destination against every raw input before fitting. | An existing source ledger could be overwritten by JSON. Ordinary new report paths remain usable. |
| The Treasury workbench carries the selected cutoff into its URL and downloadable evidence. | A historical reader can replay 23 spells and the still-open 372-interval observation. The later snapshot contains 25 spells and the eventual 537-interval exit. Uploading a personal CSV clears the former preset and date from the address. |
| Added an out-of-time NFL fourth-down forecast and a separate MLB challenge data investigation. | The football exercise asks whether the offense will return with time to use. The baseball investigation tests whether passed-up opportunities can be reconstructed with sufficient evidence. |

[Five counterexamples and reproduction evidence](review/rc4/closure.md) · [Independent review](review/AUDIT_PROMPTS.md)

## 2026.11-rc3 · Bring your own data to the model comparison

| Change | Reason and observable result |
| --- | --- |
| Added input preparation guidance and ready-to-edit CSV and JSON examples. | Trace ticket updates to a fixed cutoff, a first event or last confirmed follow-up, and a single analysis row. The same field mapping drives the offline curve and Python starter. |
| Added **-CompareModels** for a reader’s own cohort. | Kaplan–Meier, penalized Cox, Weibull AFT and a random survival forest use the same held-out subjects at one horizon. The offline HTML shows probability error, discrimination and calibration. The JSON receipt and subject predictions make these comparisons reproducible. On the 180-device study the two regression models improved on the baseline and the forest had greater held-out error. |
| Added the economics, civics and sports studies. | Treasury inversion spells show why a dated cutoff matters when selecting a duration for a stress scenario. Supreme Court nominations show how the event definition changes the question. NFL Thanksgiving games measure time to first score in game-clock time. World Series games measure it in half-innings. The field guides identify sources, cohorts, clocks and censoring. |
| Added two television cases, bringing the new study collection to six. | U.S. broadcast dates measure the audience’s wait across 19 Grey’s Anatomy season breaks. Numbered original-series Dexter episodes illustrate how a viewer’s cutoff limits what is known about pilot regulars. A disclosure protects the character-specific account of what happened. |
| Extended validation for portable fitting and source preparation. | Recomputed held-out quantities from source records, checked the loss and AUC against a separate implementation, refitted the models independently and exercised leakage, fold support and output preservation. The original retention benchmark and merchant studies keep their own cohorts and validation designs. |

[Input preparation](labs/your_question/INPUT_GUIDE.md) · [Runbook](RUNBOOK.md) · [Validation](VALIDATION.md)

## 2026.11-rc2 · Reusable framework and visual lessons

The owner review found that the opening merchant story made the site read like a second financing project. The new entry point teaches survival analysis directly. It links individual observations to a Kaplan–Meier curve, shows how to define a new study, and presents the original retention demonstration and MSBF as two applications. Readers can also inspect observed retention curves and the gap between forecasts and observed payoffs.

The local CSV workbench and Python adapter introduce a domain-neutral path from a question to an empirical curve. The showcase launcher now defaults to YourQuestion. The named MSBF, Retention and ModelComparison modes preserve their prior behavior. The advanced option connects suitable data and known-at-entry predictors to the native modeling engine. Existing retention and merchant study results keep their original engine and data identities.

## 2026.11-rc1 · November release candidate

| Area | Change and reason |
| --- | --- |
| **Merchant repayment** | Added a public, offline MSBF payoff lab. The 25,000-applicant comparison shows how entry into funding changes the day-120 result. The 750-applicant comparison separates the 35 paired merchants from the 34 with matching terms. Readers can see how two day-47 medians conceal a slower stress tail. |
| **Day-30 forecast** | Added a separate landmark experiment on synthetic daily ledgers. It evaluates advances still open after day 30 in two held-out campaigns. A pace rule calibrated on training outcomes had lower Brier error than expanded Cox at days 60 and 90 in both. On the larger holdout the respective errors were 0.07331 versus 0.08809 and 0.07574 versus 0.08307. Receipts are aggregate; reproducing model fits requires the corresponding daily source captures. |
| **Retention modeling** | Added a matched five-fold comparison of Kaplan–Meier, two Cox penalties, Weibull AFT and a random survival forest. Added fixed-capacity outreach and a separate synthetic example in which risk ordering changes over time. Report ranking and probability error separately so readers can see where added model complexity helps. |
| **Timing and calibration** | Estimate censoring weights from each training fold for held-out evaluation, check follow-up support and label the horizons actually contributing to integrated Brier error. Compare stratified-model rankings using survival at the decision horizon. Preserve July's exported metrics with their original engine identity. |
| **Targeting and reuse** | Reject IDs, outcomes and declared unavailable predictors, including recognized derived terms. Sort by governed ID before fitting and splitting. A requested top quarter of 500 now yields 125 even when only two distinct scores exist. Validate the final rounded scenario domain and check exactly one score per configured scenario and selected entity. |
| **Portable release evidence** | Version the engine, record input schema, generator/model seeds and source/configuration identity, and write a run state. Replace machine-local path inventories in new studies with relative file paths, byte counts and SHA-256 hashes. Add a standalone verifier, recoverable failure evidence and nonzero CLI status for failed acceptance. |
| **Reader experience** | Added an offline showcase, a PowerShell entry point, a notebook and a runbook. The original output directory stays labeled as July reference evidence, so readers can compare the published study with a newly generated run. |

## 2026.07-mainline · Historical reference

The July release established the synthetic retention generator, regularized Cox model, descriptive personas, same-cohort scenarios, repeat-fit checks and executive/technical reports. The archived 7,500-customer study and its documents preserve the definitions and validations used at that time. [Historical outputs](outputs/README.md) · [New requirements](BUSINESS_REQUIREMENTS.md) · [Validation](VALIDATION.md)
