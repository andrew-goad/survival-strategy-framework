"""Rebuild the Thanksgiving scoring-clock study from compact facts or ESPN's public feeds."""
import argparse
import csv
import hashlib
import json
import re
import tempfile
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
YEARS = range(2015, 2027)
PERIOD = 900
API = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/"
SCHEDULE = "https://www.nfl.com/schedules/2026/by-week/week-12"
SUMMARY = "https://www.buffalobills.com/game-day/2026/reg-week12/chiefs-at-bills/scoring-summary"
BOOK = "https://static.www.nfl.com/image/upload/v1795753954/gamecenter/abbf321b-4feb-11f1-abca-2c54536568a9.pdf"
RULE = "https://operations.nfl.com/the-rules/nfl-rulebook/"
COLUMNS = ["game_id", "date", "away", "home", "away_final", "home_final", "away_q1", "home_q1",
           "first_period", "clock_remaining", "scoring_team", "score_type"]


def thanksgiving(year):
    first = date(year, 11, 1)
    return first + timedelta(days=(3-first.weekday()) % 7 + 21)


def elapsed(period, clock):
    """ESPN scoring-summary clock reports remaining time at the registered score."""
    if period not in range(1, 5) or not re.fullmatch(r"(?:[0-9]|1[0-5]):[0-5][0-9]", clock):
        raise ValueError(f"Invalid regulation quarter/clock {period}, {clock}")
    minutes, seconds = map(int, clock.split(":"))
    remaining = minutes*60 + seconds
    if remaining > PERIOD:
        raise ValueError("Clock exceeds one quarter")
    return period*PERIOD - remaining


def read_json(url, cache, key):
    if cache is None:
        with urllib.request.urlopen(url, timeout=40) as response:
            return json.load(response)
    return json.loads((cache / (key + ".json")).read_bytes())


def facts_from_feeds(cache=None):
    rows = []
    for year in YEARS:
        day = thanksgiving(year)
        day_key = day.strftime("%Y%m%d")
        url = API + "scoreboard?dates=" + day_key
        board = read_json(url, cache, day_key)
        for event in board["events"]:
            key = str(event["id"])
            comp = event["competitions"][0]
            # All Thanksgiving kickoffs in this series take place in Eastern or Central
            # time. On these November dates US Eastern is UTC-5.
            kickoff = datetime.fromisoformat(event["date"].replace("Z", "+00:00"))
            if kickoff.astimezone(timezone(timedelta(hours=-5))).date() != day:
                raise ValueError(f"{key}: event is outside the Thanksgiving date")
            if event["season"]["type"] != 2 or not event["status"]["type"]["completed"]:
                raise ValueError(f"{key}: expected a final regular-season game")
            summary = read_json(API + "summary?event=" + key, cache, key)
            header = summary["header"]
            game = header["competitions"][0]
            if str(header["id"]) != key or header["season"]["year"] != year or not game["status"]["type"]["completed"]:
                raise ValueError(f"{key}: summary does not match final scoreboard")
            plays = summary["scoringPlays"]
            stamps = [(p["period"]["number"], -p["clock"]["value"]) for p in plays]
            if not plays or stamps != sorted(stamps):
                raise ValueError(f"{key}: empty or unordered scoring summary")
            first = plays[0]
            if (first["awayScore"] > 0) == (first["homeScore"] > 0):
                raise ValueError(f"{key}: opening score must establish a lead from 0–0")
            side = "away" if first["awayScore"] > 0 else "home"
            row = {"game_id": key, "date": str(day), "first_period": first["period"]["number"],
                   "clock_remaining": first["clock"]["displayValue"], "scoring_team": first["team"]["abbreviation"],
                   "score_type": first["type"]["text"]}
            if PERIOD*row["first_period"] - elapsed(row["first_period"], row["clock_remaining"]) != first["clock"]["value"]:
                raise ValueError(f"{key}: source clocks disagree")
            for team in game["competitors"]:
                location = team["homeAway"]
                board_team = next(t for t in comp["competitors"] if t["homeAway"] == location)
                lines = [int(p["displayValue"]) for p in team["linescores"]]
                if (int(team["score"]) != sum(lines) or int(board_team["score"]) != sum(lines)
                        or int(board_team["linescores"][0]["displayValue"]) != lines[0]
                        or str(team["id"]) != str(board_team["id"])):
                    raise ValueError(f"{key}: box, scoreboard and period totals disagree")
                if plays[-1][location+"Score"] != sum(lines):
                    raise ValueError(f"{key}: scoring summary and final score disagree")
                row[location] = team["team"]["abbreviation"]
                row[location+"_final"] = sum(lines)
                row[location+"_q1"] = lines[0]
            if row[side] != row["scoring_team"]:
                raise ValueError(f"{key}: opening scoring team does not match score")
            rows.append(row)
    return rows


def checked_facts(source):
    seen = set()
    per_year = Counter()
    rows = []
    for record in source:
        row = dict(record)
        key = row["game_id"]
        day = date.fromisoformat(row["date"])
        if not key.isdigit() or key in seen or day != thanksgiving(day.year) or day.year not in YEARS:
            raise ValueError(f"Duplicate or out-of-scope game {key}")
        seen.add(key)
        per_year[day.year] += 1
        for col in ("away_final", "home_final", "away_q1", "home_q1", "first_period"):
            row[col] = int(row[col])
        quarter = row["first_period"]
        actual = elapsed(quarter, row["clock_remaining"])
        if actual <= 0 or row["scoring_team"] not in (row["away"], row["home"]) or row["away"] == row["home"]:
            raise ValueError(f"{key}: invalid scoring facts")
        if any(not 0 <= row[t+"_q1"] <= row[t+"_final"] for t in ["home", "away"]):
            raise ValueError(f"{key}: Q1 score inconsistent with full game")
        if (row["home_q1"] + row["away_q1"] > 0) != (quarter == 1):
            raise ValueError(f"{key}: period of opening score disagrees with Q1 box")
        rows.append(row)
    # Completeness check includes Baltimore/Pittsburgh's postponement off Thanksgiving 2020.
    if per_year != Counter({y: 2 if y == 2020 else 3 for y in YEARS}):
        raise ValueError(f"Unexpected Thanksgiving game counts {dict(per_year)}")
    return rows


def observation(quarter, clock):
    actual = elapsed(quarter, clock)
    # 0:00 Q1 and 15:00 Q2 map to the same second, but only the Q1 play is observable.
    return (actual, 1) if quarter == 1 else (PERIOD, 0)


def save_csv(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def plot_series(times, horizon):
    # Exact empirical survival: everyone enters at zero; there are no losses before the common cutoff.
    counts = Counter(t for t in times if t <= horizon)
    left = len(times)
    points = [[0, 1.0]]
    for t, count in sorted(counts.items()):
        left -= count
        points.append([round(t/60, 6), left/len(times)])
    if not counts or max(counts) < horizon:
        points.append([round(horizon/60, 6), left/len(times)])
    return points


def build(rows, output):
    rows = checked_facts(rows)
    save_csv(output/"game_facts.csv", COLUMNS, rows)
    cohort = []
    full = []
    for r in rows:
        quarter, clock = r["first_period"], r["clock_remaining"]
        observed, event = observation(quarter, clock)
        cohort.append({"game_id": r["game_id"], "seconds_observed": observed, "scored": event})
        full.append({"game_id": r["game_id"], "seconds_observed": elapsed(quarter, clock), "scored": 1})
    cols = list(cohort[0])
    save_csv(output/"cohort.csv", cols, cohort)
    save_csv(output/"full_game_reveal.csv", cols, full)
    times = [r["seconds_observed"] for r in full]
    n = len(rows)
    events = sum(r["scored"] for r in cohort)
    censored = n-events
    median = sorted(times)[(n-1)//2]
    case = next(r for r in rows if r["game_id"] == "401873082")
    if (case["away"], case["home"], case["first_period"], case["clock_remaining"], case["scoring_team"],
            case["away_final"], case["home_final"]) != ("KC", "BUF", 2, "14:32", "BUF", 10, 13):
        raise ValueError("Worked example has changed; review the gamebook and narrative")
    if any(r["first_period"] > 2 for r in rows):
        raise ValueError("A score occurred after Q2; review the exhibit narrative")
    receipt = {"n": n, "events": events, "censored": censored, "horizon": PERIOD,
               "survival_at_horizon": censored/n, "median_seconds": median,
               "full_events": len(times), "last_first_score_seconds": max(times),
               "scope": [YEARS.start, YEARS.stop-1], "last_game_date": max(r["date"] for r in rows),
               "facts_sha256": hashlib.sha256((output/"game_facts.csv").read_bytes()).hexdigest()}
    save_json(output/"receipt.json", receipt)
    question = {"question": "How long does a Thanksgiving NFL game stay scoreless?",
                "entry": "Kickoff of each completed Thanksgiving Thursday NFL regular-season game, with the score 0–0.",
                "event": "First official score by either team, at the scoring-summary clock.",
                "censor": "Game remains 0–0 when the first quarter ends.",
                "unit": "game-clock seconds", "horizon": PERIOD, "id_col": "game_id",
                "duration_col": "seconds_observed", "event_col": "scored", "predictors": []}
    save_json(output/"question.json", question)
    save_json(output/"full-game-question.json", {
        **question, "censor": "Follow to game end. Every included completed game has an observed first score."
    })
    sources = [{"label": "NFL · 2026 Thanksgiving final scores", "url": SCHEDULE},
               {"label": "NFL · Chiefs–Bills official gamebook", "url": BOOK},
               {"label": "Buffalo Bills · scoring summary", "url": SUMMARY},
               {"label": "ESPN · quarter scores and scoring clock", "url": "https://www.espn.com/nfl/game/_/gameId/401873082"},
               {"label": "NFL · rulebook, Rule 4", "url": RULE}]
    save_json(output/"sources.json", {"publisher": "ESPN", "date_basis": "US Eastern game date",
            "scoreboards": [API+"scoreboard?dates="+thanksgiving(y).strftime("%Y%m%d") for y in YEARS],
            "game_summaries": [API+"summary?event="+r["game_id"] for r in rows],
            "independent_sources": sources, "normalized_facts_sha256": receipt["facts_sha256"]})
    save_json(output/"exhibit.json", {
        "title": "The scoreless clock", "question": question["question"],
        "intro": "Follow the first points in every Thanksgiving Thursday NFL game from 2015 through 2026. Stop the clock at the first-quarter whistle, then reopen the full scoring record.",
        "entry": question["entry"], "event": question["event"], "censor": question["censor"],
        "unit": "Game-clock minutes in the chart, exact seconds in the data",
        "cutoff": "End of Q1, 15:00 elapsed. A score on the quarter’s final play belongs to Q1.",
        "metrics": [{"label": "Thanksgiving games", "value": str(n), "detail": "12 seasons, 2015–2026"},
                    {"label": "Median time to first score", "value": f"{median//60}:{median%60:02}", "detail": "Minutes and seconds after kickoff"},
                    {"label": "Still 0–0 after Q1", "value": f"{censored} of {n}", "detail": f"{100*censored/n:.1f}% right-censored at the whistle"}],
        "chart": {"title": "The share of games still at 0–0", "x_label": "Game-clock minutes since kickoff",
                  "y_label": "Share still scoreless", "input_units_per_chart_unit": 60,
                  "unit": "game-clock minutes", "series": [
                      {"name": "Full-game reveal", "points": plot_series(times, max(times))},
                      {"name": "End-of-Q1 view", "points": plot_series([r["seconds_observed"] if r["scored"]
                            else PERIOD+1 for r in cohort], PERIOD)}]},
        "case": {"title": "Buffalo’s touchdown came 28 seconds too late for the first-quarter view",
                 "text": "Kansas City at Buffalo, November 26, 2026. The first-quarter record contributes 15 scoreless minutes. The full game supplies an observed event 28 seconds later, when James Cook scored on a five-yard run. Buffalo won 13–10.",
                 "timeline": [{"label": "Opening kickoff", "detail": "The game enters at 0–0."},
                              {"label": "End Q1 · 15:00 elapsed", "detail": "Both teams have zero points. Record 900 seconds, event 0."},
                              {"label": "Q2 · 14:32 remaining", "detail": "Cook scores. The full-game record has 928 seconds, event 1."}]},
        "limitations": ["All four games that were scoreless at the cutoff later scored in Q2. Those later scores appear only in the full-game view.",
                        "A scoring-summary timestamp records the score when awarded. Ties share the same elapsed second. An upheld defensive or special-teams score counts.",
                        "Repeated teams and holiday scheduling shape this small descriptive sample. The game clock excludes stoppages and halftime."],
        "sources": sources})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="A new directory")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--fetch", action="store_true", help="Download all ESPN scoreboards and game summaries")
    source.add_argument("--source-dir", type=Path, help="Read saved YYYYMMDD.json/ESPN_game_id.json pairs")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory")
    if args.fetch or args.source_dir:
        rows = facts_from_feeds(args.source_dir)
    else:
        with (ROOT/"game_facts.csv").open(encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp)/"study"
        stage.mkdir()
        build(rows, stage)
        stage.rename(args.output)


if __name__ == "__main__":
    main()
