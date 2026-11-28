"""Replay Grey's Anatomy premiere waits from U.S. ABC broadcast dates."""
import argparse
import csv
import hashlib
import json
import sys
import tempfile
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB.parents[1]))
from labs.your_question.run_question import estimate

SERIES = "https://api.tvmaze.com/shows/67"
FEED = SERIES + "/episodes"
LISTING = "https://www.tvmaze.com/shows/67/greys-anatomy/episodes"
LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"
FINALE = "https://www.detpress.com/storage/uploads/1D/B4/1DB48052-E212-DC67-8BE9-88D620E92AFD/press-release-11-1298845.pdf"
PREMIERE = "https://thewaltdisneycompany.com/news/how-greys-anatomy-plans-to-keep-pulses-racing-in-season-20/"
ANNOUNCEMENT = "https://www.detpress.com/storage/uploads/72/AC/72AC5E10-27E4-FCA7-4BD6-5E1A26CCA996/press-release-11-1316902.pdf"
FREEZE = date(2023, 9, 30)
REVEAL = date(2024, 3, 14)
PUBLIC_COLS = ("season_id", "days_observed", "premiered")
FACT_COLS = ("season", "finale_episode", "finale_date", "next_season", "next_premiere_date")
QUESTION = {
    "question": "After a Grey’s Anatomy season finale, how long until the next season premieres?",
    "entry": "Original U.S. ABC airdate of the last numbered regular episode of a season.",
    "event": "First U.S. ABC broadcast of the next season’s regular episode one.",
    "censor": "The calendar cutoff arrives before the next season premiere airs.",
    "unit": "calendar days", "horizon": 133, "id_col": "season_id",
    "duration_col": "days_observed", "event_col": "premiered", "predictors": []
}


def extract(episodes):
    by_season = defaultdict(dict)
    for ep in episodes:
        s, n = ep["season"], ep["number"]
        if ep["type"] != "regular" or not 1 <= s <= 20:
            continue
        if ep["_links"]["show"]["href"] != SERIES or not isinstance(n, int) or n < 1 or n in by_season[s]:
            raise ValueError("Unexpected show, episode number or duplicate")
        by_season[s][n] = date.fromisoformat(ep["airdate"])
    for s in range(1, 21):
        season = by_season[s]
        if not season or sorted(season) != list(range(1, max(season)+1)):
            raise ValueError(f"Season {s} is empty or has a missing numbered regular episode")
        dates = [season[i] for i in sorted(season)]
        if dates != sorted(dates):
            raise ValueError(f"Season {s} episode dates are out of order")
    # The fall 2023 snapshot has exactly 19 season finales at risk. The subsequent
    # premiere may resolve its last case, but a later finale cannot enter this cohort.
    return [{"season": s, "finale_episode": max(by_season[s]), "finale_date": by_season[s][max(by_season[s])].isoformat(),
             "next_season": s+1, "next_premiere_date": by_season[s+1][1].isoformat()} for s in range(1,20)]


def observe(facts, cutoff):
    rows = []
    last = None
    for r in facts:
        s = int(r["season"])
        start = date.fromisoformat(r["finale_date"])
        finish = date.fromisoformat(r["next_premiere_date"])
        if (s != len(rows)+1 or int(r["next_season"]) != s+1 or int(r["finale_episode"]) <= 0
                or finish <= start or start > FREEZE or (last and start <= last)):
            raise ValueError("Invalid chronology, season chain or entry after cohort freeze")
        if start >= cutoff:
            raise ValueError("The cutoff must follow every fixed cohort entry")
        rows.append({"season_id": f"S{s:02d}", "days_observed": (min(finish,cutoff)-start).days,
                     "premiered": int(finish <= cutoff)})
        last = finish
    if len(rows) != 19:
        raise ValueError("Expected the first 19 finales")
    return rows


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


def study(facts, out):
    historical, full = observe(facts, FREEZE), observe(facts, REVEAL)
    if full[-1]["days_observed"] != 301 or historical[-1]["days_observed"] != 135 or historical[-1]["premiered"] != 0:
        raise ValueError("ABC's documented Season 19/20 example has changed")
    curve, result = estimate(historical, QUESTION)
    revealed_curve, revealed = estimate(full, QUESTION)
    if result["events"] != 18 or revealed["events"] != 19:
        raise ValueError("Historical event counts changed; review the episode evidence")
    write_csv(out/"broadcast_dates.csv", FACT_COLS, facts)
    write_csv(out/"cohort.csv", PUBLIC_COLS, historical)
    write_csv(out/"full_reveal.csv", PUBLIC_COLS, full)
    write_json(out/"question.json", QUESTION)
    digest = hashlib.sha256((out/"broadcast_dates.csv").read_bytes()).hexdigest()
    receipt = {"n": len(facts), "events": result["events"], "censored": result["censored"],
        "horizon": QUESTION["horizon"], "survival_at_horizon": result["event_free_at_horizon"],
        "median_days": result["median_event_time"], "full_events": revealed["events"],
        "freeze": FREEZE.isoformat(), "reveal": REVEAL.isoformat(),
        "last_wait_freeze_days": historical[-1]["days_observed"], "last_wait_reveal_days": full[-1]["days_observed"],
        "normalized_dates_sha256": digest}
    write_json(out/"receipt.json", receipt)
    sources = [{"label": "TVmaze · Grey’s Anatomy episode airdates", "url": LISTING},
        {"label": "TVmaze data adaptation · CC BY-SA 4.0", "url": LICENSE},
        {"label": "ABC · May 2023 finale", "url": FINALE},
        {"label": "ABC · November 2023 schedule announcement", "url": ANNOUNCEMENT},
        {"label": "Disney · March 2024 season premiere", "url": PREMIERE}]
    write_json(out/"sources.json", {"broadcast_market":"U.S. ABC original airdate", "source":FEED,
        "adaptation":"TVmaze episode dates selected, paired and converted to elapsed days. This data adaptation and its derived data are available under CC BY-SA 4.0.",
        "license":LICENSE, "crosscheck":"https://en.wikipedia.org/wiki/List_of_Grey%27s_Anatomy_episodes",
        "sources":sources, "normalized_dates_sha256":digest})
    def points(c):
        return [[0,1.0]] + [[r["time"],r["event_free"]] for r in c]
    write_json(out/"exhibit.json", {
        "title": "Waiting for Grey’s Anatomy", "question": QUESTION["question"],
        "intro": "It is September 30, 2023. The fall premiere month is over, and season 20 still hasn’t aired. Use every season finale a viewer could have seen by that date, then reveal what happened when ABC returned.",
        "entry": QUESTION["entry"], "event": QUESTION["event"], "censor": QUESTION["censor"], "unit": "Calendar days since the finale",
        "cutoff": "September 30, 2023, with the same 19 waits followed through March 14, 2024.",
        "metrics": [{"label": "Finales in the frozen cohort","value":"19","detail":"From the 2005 season-one finale through May 2023"},
                    {"label":"Median premiere wait","value":f"{result['median_event_time']} days","detail":"The first day by which at least half the seasons had returned"},
                    {"label":"Season 20’s eventual wait","value":"301 days","detail":"Only 135 days had elapsed at the historical cutoff"}],
        "chart": {"title":"How often was the next season still to come?", "x_label":"Calendar days since the season finale",
            "y_label":"Estimated share still waiting", "unit":"calendar days", "input_units_per_chart_unit":1,
            "series":[{"name":"Full reveal · March 2024","points":points(revealed_curve)},
                      {"name":"Historical view · September 2023","points":points(curve)}]},
        "case":{"title":"One cliffhanger, two dates you could defend",
            "text":"ABC aired the season 19 finale on May 18. The end of September supplied 135 days of waiting. ABC announced its midseason schedule in November. The season 20 premiere aired in March, establishing the completed 301-day gap.",
            "timeline":[{"label":"May 18, 2023 · day 0","detail":"Season 19 ends. Start the waiting clock."},
                        {"label":"September 30, 2023 · day 135","detail":"Season 20 has yet to premiere. Record 135 days and event 0."},
                        {"label":"March 14, 2024 · day 301","detail":"ABC airs the season 20 premiere. Record 301 days and event 1."}]},
        "limitations":["The unit is one offseason of a single show. The observations share one network’s scheduling history.",
            "A premiere requires an original U.S. ABC broadcast. Reruns, specials, streaming availability and announced future dates do not end a wait.",
            "At day 217 only one wait remains under observation in the historical curve. The later reveal directly establishes the 301-day gap. Neither curve tracks individual viewing or retention."],
        "sources":sources})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="A new directory")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--fetch", action="store_true", help="Retrieve TVmaze regular episode metadata")
    group.add_argument("--episodes", type=Path, help="Use a saved TVmaze episode-list JSON file")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory")
    if args.fetch:
        request = urllib.request.Request(FEED, headers={"User-Agent":"SurvivalStrategyFramework/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response:
            facts = extract(json.load(response))
    elif args.episodes:
        facts = extract(json.loads(args.episodes.read_bytes()))
    else:
        with (LAB/"broadcast_dates.csv").open(encoding="utf-8") as file:
            facts = list(csv.DictReader(file))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp)/"study"
        stage.mkdir()
        study(facts, stage)
        stage.rename(args.output)


if __name__ == "__main__":
    main()
