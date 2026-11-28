# Waiting for Grey’s Anatomy

After a season finale, how many days pass before ABC airs the next season? Imagine asking on September 30, 2023, at the end of the customary fall premiere month. Nineteen seasons had ended. Eighteen subsequent seasons had premiered. Season 20 was still to come.

Each row describes one offseason of the show. Time begins on the U.S. ABC airdate of the last numbered regular episode and ends on the broadcast date of the next season’s first regular episode. Counts use calendar-date differences, with the finale on day zero. Double episodes on one date still give the season a single finale date. A streaming release, midseason return, schedule announcement or special cannot end this wait.

### The season 19 cliffhanger

| Date | Available evidence | Analysis record |
|---|---|---|
| May 18, 2023 | ABC airs the two-part season finale. | Start the clock. |
| September 30, 2023 | No new season premiere has aired. | Day 135, event 0. |
| November 16, 2023 | ABC announces its midseason schedule. | The wait continues. |
| March 14, 2024 | ABC airs season 20’s opening episode. | Day 301, event 1. |

The baseline uses every completed season finale available at the September freeze. The follow-up keeps exactly those same 19 offseasons. The median wait was 133 days. At day 133, seventeen of nineteen seasons had returned, leaving a score of 2/19, or 10.5%, for the share still waiting. Ten waits end on precisely day 133. The 2020 wait lasted 217 days. At that point only one offseason remained under observation in the historical analysis. The later record directly establishes the 301-day wait in 2023–24. Calendar history from a single show offers a descriptive comparison. It supplies no audience ratings or individual viewing data. [ABC finale](https://www.detpress.com/storage/uploads/1D/B4/1DB48052-E212-DC67-8BE9-88D620E92AFD/press-release-11-1298845.pdf) · [ABC schedule announcement](https://www.detpress.com/storage/uploads/72/AC/72AC5E10-27E4-FCA7-4BD6-5E1A26CCA996/press-release-11-1316902.pdf) · [Disney premiere coverage](https://thewaltdisneycompany.com/news/how-greys-anatomy-plans-to-keep-pulses-racing-in-season-20/)

### Run it on your computer

From the repository root, run the following commands in PowerShell or a terminal. Each command creates a new directory.

```powershell
python labs/television/build_study.py --output tv-rebuild
python labs/your_question/run_question.py --config labs/television/question.json --data labs/television/cohort.csv --output tv-september
python labs/your_question/run_question.py --config labs/television/question.json --data labs/television/full_reveal.csv --output tv-march
```

The contract identifies each offseason by `season_id`, measures `days_observed` and uses `premiered` as the event indicator. Only the outcome columns and ID enter the framework. The CSV `broadcast_dates.csv` supplies the original date evidence for both snapshots. Keep the later premiere date out of the historical model input. The Kaplan–Meier estimates use the framework’s own tie-aware estimator.

To rebuild from fresh public episode metadata, run the following command. The builder checks series identity, episode numbering, missing episodes, date order and the season-pair chronology before installing any output.

```powershell
python labs/television/build_study.py --fetch --output tv-refreshed
python -m unittest discover -s tests -p test_television.py
```

### Dates and data reuse

The broadcast metadata comes from TVmaze. This project selects the first and last regular episodes, pairs consecutive seasons, and derives elapsed days, event indicators and chart values. The normalized dates and derived datasets are shared under Creative Commons Attribution–ShareAlike 4.0. ABC and Disney corroborate the featured dates. The published series overview independently matches all 38 finale and premiere dates used here. [TVmaze episode list](https://www.tvmaze.com/shows/67/greys-anatomy/episodes) · [TVmaze API terms](https://www.tvmaze.com/api#licensing) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) · [Series overview](https://en.wikipedia.org/wiki/List_of_Grey%27s_Anatomy_episodes#Series_overview)
