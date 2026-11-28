# Following the original *Dexter* pilot cohort

Start with the regular cast of the original *Dexter* pilot. For each character alive in the story, count episodes until the show first confirms their death or until you stop watching. Choosing the group in episode one lets you ask what a viewer could have known then. The interactive exhibit keeps character outcomes behind a reveal. [Try the spoiler-controlled lesson](../../docs/showcase/dexter.html)

## Study design

| Decision | Rule |
|---|---|
| Which series? | The eight-season 2006–2013 Showtime series, with 96 episodes. Prequels, sequels, recaps, novels and later identities or story developments are outside this study. |
| Who enters? | The official pilot credits name seven series regulars. Six characters were alive in the pilot’s present-day storyline. Entry happens immediately before episode one. Additional cast in the pilot and regulars added later are outside the entry rule. |
| What counts? | The first numbered episode that establishes an in-story death, regardless of its cause. A character’s absence from an episode, a change in employment, and an actor leaving the series supply no evidence of that event. |
| How is time recorded? | Episode one is the first completed interval. Each season has 12 episodes. Season and episode coordinates map to `12 × (season − 1) + episode`. This measures released narrative units, with no exact inference about dates within the story. |
| Where does observation stop? | The two cutoffs are the ends of episode 95 and episode 96. A character positively observed alive in a cutoff episode is administratively censored there. All at-risk characters have positive evidence at both applicable cutoffs. Unknown later story outcomes are outside the horizon. |
| What explains the curve? | This is a census of a small scripted roster. Counts and descriptive Kaplan–Meier steps teach how the method works. The show supplies no random sample, general population risk or causal effect. |

The network’s original 2006 commissioning announcement and its later pilot distribution notes agree on the seven regulars. The study uses the character roster from those pilot notes, which distinguish regulars from additional cast. The 2008 CBS print listing describes its rebroadcast of the 2006 Showtime pilot. [Showtime’s original commissioning announcement](https://www.paramountpressexpress.com/showtime/releases/?view=91) · [Pilot credits](https://www.paramountpressexpress.com/cbs-sports/releases/?view=17729) · [Paramount’s original-series catalogue](https://paramountglobalcontent.com/title/dexter) · [Episode order](https://www.tvmaze.com/shows/161/dexter/episodes)

## Run the study

From the repository root, with Python 3, run the standard framework once for each viewing cutoff.

```powershell
python labs/dexter/build.py --output rebuilt-dexter
python labs/your_question/run_question.py --config rebuilt-dexter/question.json --data rebuilt-dexter/cohort-episode-95.csv --output results-dexter-95
python labs/your_question/run_question.py --config rebuilt-dexter/question.json --data rebuilt-dexter/cohort.csv --output results-dexter-96
```

Each result contains a Kaplan–Meier table, chart and JSON receipt. `character_id` is a stable anonymous record key, `episodes_observed` is the episode horizon reached and `death_confirmed` records whether an event occurred. The cohort CSVs omit character names. Opening `roster.csv` or following the narrative sources reveals identities and outcomes. Each ledger row points to keys in `sources.json` for its final and penultimate observations.

<details>
<summary>Reveal the source decisions and worked example (original-series spoilers)</summary>

| Character | At episode 95 | At episode 96 | Documentary basis |
|---|---|---|---|
| Dexter Morgan | Seen alive, censored at 95 | Seen alive, censored at 96 | WhatCulture’s penultimate-episode account describes his farewells. TVLine’s contemporary finale account describes the closing scene showing him alive. |
| Rita Bennett | Event at S4E12 (48) | Same event | Paramount identifies the season-four finale as the episode first revealing her death. |
| Debra Morgan | Seen alive, censored at 95 | Event at S8E12 (96) | The penultimate episode shows her alive. Paramount and TVLine establish her death in the finale. |
| James Doakes | Event at S2E12 (24) | Same event | Paramount places his death in the season-two finale. |
| Maria LaGuerta | Event at S7E12 (84) | Same event | Paramount places her death in the season-seven finale. |
| Angel Batista | Seen alive, censored at 95 | Seen alive, censored at 96 | WhatCulture describes his meeting with Dexter. TVLine places him in a present-day scene with Dexter and Quinn during the finale. |
| Harry Morgan | Ineligible at entry | Ineligible at entry | A 2006 review of the pilot identifies the scenes with the already-deceased character as flashbacks. |

The last episode starts with three characters at risk. One death is confirmed, and two characters are seen alive in that episode. Apply the event while all three remain in the risk set, then remove the two administrative censors. The share without a confirmed death falls from 3/6 to 2/6.

**Why keep everyone who was eligible at the start?** Two of the four characters who *eventually* had a confirmed death had reached it by episode 48, or 50%. The same two among all six eligible at entry represent 33⅓%. The first fraction describes timing among eventual events and requires knowledge of the full series. The second answers the question a viewer could define at the pilot. Both use an all-cause endpoint. Neither attributes a death to a particular character.

[Primary episode-specific narrative record](https://www.paramountplus.com/sneak-peak/dexter-most-shocking-deaths/) · [TVLine finale account](https://www.tvline.com/news/dexter-finale-recap-deb-dies-final-season-last-episode-460538/) · [WhatCulture penultimate account](https://whatculture.com/amp/tv/tv-review-dexter-8-11-monkey-in-a-box) · [Contemporaneous pilot review](https://www.newyorker.com/magazine/2006/11/20/killer-serial)

</details>
