"""Reconstruct first-opportunity timing in the early model's held-out case group."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import gzip
from hashlib import sha256
import json
from pathlib import Path

START = "2026-04-11"
END = "2026-05-31"


def summarize(records):
    games = set()
    seen = set()
    endings = Counter()
    by_inning = Counter()
    by_role = Counter()
    excluded = 0
    for row in records:
        if not START <= row["game_date"] <= END or row["inning"] != "7" or row["initial_call"] != "strike":
            continue
        amount = Decimal(row["value_runs"])
        if not Decimal("0.10") <= amount < Decimal("0.20"):
            continue
        if row["adverse_inventory"] != "1" or row["adverse_team"] != row["batting_team"]:
            raise ValueError("Inconsistent entry role or inventory.")
        key = (row["game_pk"], row["at_bat_number"], row["pitch_number"])
        if key in seen:
            raise ValueError("Duplicate landmark.")
        seen.add(key)
        if row["possible_earlier_untracked"] == "1" or row["target"] == "":
            excluded += 1
            continue
        games.add(key[0])
        ending = row["ending"]
        if ending not in {"higher_value", "regulation_end", "exhausted"} or int(row["target"]) != int(ending == "higher_value"):
            raise ValueError("Inconsistent first-event status.")
        endings[ending] += 1
        if ending != "higher_value":
            continue
        inning = int(row["end_inning"])
        role = row["next_role"]
        if inning not in (7, 8, 9) or role not in {"batting", "fielding"} or Decimal(row["next_value_runs"]) <= amount:
            raise ValueError("First opportunity has an invalid inning, role or value.")
        by_inning[inning] += 1
        by_role[role] += 1
    n = sum(endings.values())
    if n == 0:
        raise ValueError("No observations in the receipt's seventh-inning holdout.")
    points = []
    cumulative = 0
    for inning in (7, 8, 9):
        cumulative += by_inning[inning]
        points.append({"inning":inning, "found":cumulative, "share":cumulative/n})
    return {"start_date":START,"end_date":END,"rows":n,"games":len(games),"excluded_uncertain":excluded,
            "points":points,"first_defense":by_role["fielding"],"first_batting":by_role["batting"],
            "total_found":endings["higher_value"],"until_final_loss":endings["exhausted"],"until_end":endings["regulation_end"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("landmarks",type=Path)
    p.add_argument("--js",action="store_true",help="Print the offline plot data as a JavaScript assignment.")
    a=p.parse_args()
    with gzip.open(a.landmarks,"rt",encoding="utf-8",newline="") as stream:
        result=summarize(csv.DictReader(stream))
    result["landmarks_sha256"]=sha256(a.landmarks.read_bytes()).hexdigest()
    encoded=json.dumps(result,indent=2,allow_nan=False)
    print("window.AbsWaitingEvidence = "+encoded+";" if a.js else encoded)


if __name__ == "__main__":
    main()
