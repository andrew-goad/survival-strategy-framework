"""Reconcile the 2026 regular season against MLB final-game challenge counters.

Requests only the game IDs and five counters. The cache permits a paused run to resume.
"""
import argparse
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

SCHEDULE = ("https://statsapi.mlb.com/api/v1/schedule?sportId=1&season=2026&gameTypes=R"
            "&fields=dates,date,games,gamePk,gameType,status,abstractGameState")
COUNTERS = ("https://statsapi.mlb.com/api/v1.1/game/{}/feed/live"
            "?fields=gameData,game,pk,absChallenges,hasChallenges,away,home,usedSuccessful,usedFailed")
LEAGUE_WON = 5686
LEAGUE_LOST = 4871


def fetch(url):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=25) as result:
                return result.read()
        except (HTTPError, URLError, TimeoutError) as exc:
            if attempt == 3 or (isinstance(exc, HTTPError) and exc.code < 500 and exc.code != 429):
                raise
            sleep(2 ** attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new or empty output directory")
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=6)
    args = parser.parse_args()
    if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        parser.error("--output must be new or empty")
    args.cache.mkdir(exist_ok=True, parents=True)
    archive = args.cache / "schedule.json"
    if not archive.exists():
        archive.write_bytes(fetch(SCHEDULE))
    ids = sorted({game["gamePk"] for day in json.loads(archive.read_bytes())["dates"]
                  for game in day["games"] if game["gameType"] == "R" and game["status"]["abstractGameState"] == "Final"})
    if not ids:
        raise ValueError("No final regular-season games in schedule")

    def counters(game_id):
        path = args.cache / f"{game_id}.json"
        raw = path.read_bytes() if path.exists() else fetch(COUNTERS.format(game_id))
        data = json.loads(raw)["gameData"]
        if data["game"]["pk"] != game_id:
            raise ValueError(f"Wrong game for {game_id}")
        counts = data.get("absChallenges", {})
        row = [game_id]
        for team in ("away", "home"):
            for field in ("usedSuccessful", "usedFailed"):
                row.append(counts.get(team, {}).get(field))
        if not path.exists():
            temp = path.with_suffix(".tmp")
            temp.write_bytes(raw)
            temp.replace(path)
        return row

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(counters, ids))
    complete = [r for r in rows if all(v is not None for v in r[1:])]
    won = sum(r[1] + r[3] for r in complete)
    lost = sum(r[2] + r[4] for r in complete)
    summary = dict(schedule=SCHEDULE, counters=COUNTERS, season=2026, final_games=len(ids),
                   complete_game_counters=len(complete), missing_game_counters=[r[0] for r in rows if None in r],
                   overturned=won, confirmed=lost, attempts=won + lost, leaderboard_overturned=LEAGUE_WON,
                   leaderboard_confirmed=LEAGUE_LOST, leaderboard_attempts=LEAGUE_WON + LEAGUE_LOST,
                   complete_match=len(complete) == len(ids) and won == LEAGUE_WON and lost == LEAGUE_LOST)
    args.output.mkdir(exist_ok=True, parents=True)
    csv_file = args.output / "season-game-totals.csv"
    with csv_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["game_pk", "away_won", "away_lost", "home_won", "home_lost"])
        writer.writerows(rows)
    summary["game_csv_sha256"] = hashlib.sha256(csv_file.read_bytes()).hexdigest()
    (args.output / "season-reconciliation.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
