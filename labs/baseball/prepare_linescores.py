"""Derive a compact factual line score per finished game in the 2015–2026 World Series."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

YEARS = range(2015, 2027)
URL = "https://statsapi.mlb.com/api/v1/schedule?sportId=1&season={}&gameTypes=W&hydrate=linescore"
COLUMNS = ("game_id", "game_date", "season", "series_game", "away", "home", "away_final", "home_final", "runs_by_half")


def game_row(game, year):
    teams = game["teams"]
    innings = game["linescore"]["innings"]
    totals = [0, 0]
    halves = []
    for number, inning in enumerate(innings, 1):
        if inning["num"] != number:
            raise ValueError("Nonconsecutive inning numbers")
        for idx, side in enumerate(("away", "home")):
            runs = inning[side].get("runs")
            if side == "home" and number == len(innings) and number >= 9 and totals[1] > totals[0]:
                if runs not in (0, None):
                    raise ValueError("Unplayed bottom half credited with runs")
                continue
            if type(runs) is not int or runs < 0:
                raise ValueError("Missing run count in a played half-inning")
            halves.append(runs)
            totals[idx] += runs
    final = [teams[s]["score"] for s in ("away", "home")]
    if totals != final or final[0] == final[1] or len(halves) < 10:
        raise ValueError("Line score does not reconcile to the game's final")
    return dict(zip(COLUMNS, (game["gamePk"], game["officialDate"], year, game["seriesGameNumber"],
                               teams["away"]["team"]["name"], teams["home"]["team"]["name"],
                               *final, " ".join(map(str, halves)))))


def season_rows(raw, year):
    games = [g for day in json.loads(raw)["dates"] for g in day["games"]
             if g["gameType"] == "W" and g["status"]["detailedState"] == "Final"]
    rows = sorted((game_row(g, year) for g in games), key=lambda r: r["series_game"])
    if not 4 <= len(rows) <= 7 or [r["series_game"] for r in rows] != list(range(1, len(rows)+1)):
        raise ValueError(f"Incomplete series in {year}")
    wins = {}
    for index, row in enumerate(rows):
        winner = row["away"] if row["away_final"] > row["home_final"] else row["home"]
        wins[winner] = wins.get(winner, 0) + 1
        if (wins[winner] == 4) != (index == len(rows) - 1):
            raise ValueError(f"Series clinch does not match final in {year}")
    return rows


def collect(output, source_dir=None):
    rows, sources = [], []
    for year in YEARS:
        url = URL.format(year)
        if source_dir:
            raw = (source_dir / f"{year}.json").read_bytes()
        else:
            with urlopen(url, timeout=45) as response:
                raw = response.read()
        extracted = season_rows(raw, year)
        rows.extend(extracted)
        sources.append({"season": year, "url": url, "response_sha256": hashlib.sha256(raw).hexdigest(),
                        "final_games": len(extracted)})
    if len({row["game_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate game identifier across seasons")
    output.mkdir(parents=True, exist_ok=False)
    ledger = output / "games.csv"
    with ledger.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (output / "sources.json").write_text(json.dumps({"provider":"MLB Stats API","games_sha256":
        hashlib.sha256(ledger.read_bytes()).hexdigest(),"annual_responses":sources}, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    parser.add_argument("--source-dir", type=Path, help="Optional cached YYYY.json files from the same MLB URLs")
    args = parser.parse_args()
    collect(args.output, args.source_dir)
