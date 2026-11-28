"""Replay the five-inning cutoff and the eventual first run in each World Series game."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "your_question"))
from run_question import estimate

Q = {
    "question": "How long does a World Series game stay scoreless?",
    "entry": "First pitch, before either team has batted.",
    "event": "The first half-inning in which either team records a run.",
    "censor": "The bottom of the fifth ends with the game still 0–0.",
    "unit": "half-innings", "horizon": 10, "id_col": "game_id", "duration_col": "halves", "event_col": "scored",
    "predictors": []
}
HISTORY = "https://www.mlb.com/postseason/history/world-series"
GAME = "https://www.mlb.com/news/indians-score-first-run-of-game-3-in-7th-c207471612"
RECENT = "https://www.mlb.com/news/brewers-beat-rays-game-5-win-2026-world-series"


def observe(row, limit=None):
    runs = [int(x) for x in row["runs_by_half"].split()]
    if len(runs) < 10 or any(x < 0 for x in runs):
        raise ValueError("Incomplete or invalid game line score")
    if sum(runs[::2]) != int(row["away_final"]) or sum(runs[1::2]) != int(row["home_final"]):
        raise ValueError("Run counts disagree with the final score")
    observed = runs if limit is None else runs[:limit]
    for half, count in enumerate(observed, 1):
        if count:
            return {"game_id": row["game_id"], "halves": half, "scored": 1}
    return {"game_id": row["game_id"], "halves": len(observed), "scored": 0}


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


def study(source, provenance, output):
    identity = hashlib.sha256(source.read_bytes()).hexdigest()
    if identity != json.loads(provenance.read_bytes())["games_sha256"]:
        raise ValueError("Game observations differ from the source manifest")
    with source.open(encoding="utf-8", newline="") as f:
        games = list(csv.DictReader(f))
    if not games or len({g["game_id"] for g in games}) != len(games):
        raise ValueError("Empty or duplicated game ledger")
    early = [observe(g, 10) for g in games]
    full = [observe(g) for g in games]
    if any(not r["scored"] for r in full):
        raise ValueError("A completed World Series game must have a scoring half-inning")
    curves, summaries = zip(*(estimate(cohort, Q) for cohort in (early, full)))
    after_five = len(games) - sum(r["scored"] for r in early)
    first_inning = sum(r["halves"] <= 2 for r in full)
    featured = next(i for i, g in enumerate(games) if g["game_id"] == "487633")
    if full[featured]["halves"] != 13 or early[featured]["scored"] or games[featured]["away_final"] != "1" or games[featured]["home_final"] != "0":
        raise ValueError("Worked game no longer matches the cited account")
    count = len(games)
    exhibit = {"title":"World Series baseball","question":Q["question"],
      "intro":"A broadcaster sees the 0–0 on the scoreboard. How unusual is it to reach the sixth inning that way? Follow every completed World Series game from 2015 through 2026 twice, once with five innings available and once with the full line score.",
      "entry":Q["entry"],"event":Q["event"],"censor":Q["censor"],
      "unit":"Half-innings. The visiting team bats in half 1. The home team bats in half 2.",
      "cutoff":"Five complete innings in each game. The full-game replay covers the 2015–2026 World Series through October 28, 2026.",
      "metrics":[{"label":"World Series games","value":str(count),"detail":"All games in 12 completed championship series."},
                 {"label":"Saw a run in the first inning","value":f"{first_inning} of {count}","detail":"Either team could open the scoring."},
                 {"label":"Still scoreless after five","value":f"{100*after_five/count:.1f}%","detail":f"{after_five} of {count} games had no observed run by half-inning 10."}],
      "chart":{"title":"How often did the scoreboard still read 0–0?","x_label":"Half-innings from first pitch","y_label":"Games still scoreless",
       "series":[{"name":label,"points":[[0,1]]+[[r["time"],r["event_free"]] for r in curve]} for label,curve in zip(("Through five innings","Full game"),curves)]},
      "case":{"title":"Cleveland at Chicago · Game 3, 2016","text":"After five innings the game at Wrigley Field was 0–0. Freeze the record there and it contributes ten half-innings with no observed score. With the full line score available, Coco Crisp drove in the only run of Cleveland’s 1–0 win in the top of the seventh, half-inning 13.",
              "timeline":[{"label":"Bottom of the fifth","detail":"Ten half-innings observed. Stop here and the 0–0 game is censored."},
                          {"label":"Bottom of the sixth","detail":"Both sides have batted six times and the score is still 0–0."},
                          {"label":"Top of the seventh","detail":"The first run arrives in half-inning 13. Cleveland holds that lead to the end."}]},
      "limitations":["The line score places the event within a half-inning. Pitch counts, elapsed minutes and the precise instant of the run are different clocks.",
                     "The five-inning and full-game curves use the same games. They coincide until the earlier cutoff. Each series shares players, parks and playing conditions. These historical proportions describe World Series games in the selected years."],
      "sources":[{"label":"MLB postseason history","url":HISTORY},{"label":"MLB Game 3 scoring account","url":GAME},{"label":"2026 championship result","url":RECENT},
                 {"label":"MLB season schedule and line scores (2016)","url":"https://statsapi.mlb.com/api/v1/schedule?sportId=1&season=2016&gameTypes=W&hydrate=linescore"}]}
    output.mkdir(parents=True, exist_ok=False)
    for name,rows in (("cohort.csv",early),("full-game.csv",full)):
        with (output/name).open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,rows[0].keys(),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    dump(output/"question.json",Q)
    dump(output/"full-game-question.json",{**Q,"censor":"Follow the final line score. All included games have an observed first run."})
    dump(output/"exhibit.json",exhibit)
    dump(output/"reference-result.json",{"source_sha256":identity, "five_innings":summaries[0],"full_game":summaries[1],
        "first_inning":first_inning,"worked_game": [early[featured],full[featured]]})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games",type=Path,default=HERE/"games.csv")
    parser.add_argument("--sources",type=Path,default=HERE/"sources.json")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    study(args.games,args.sources,args.output)
