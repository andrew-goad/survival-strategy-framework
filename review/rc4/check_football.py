"""Reconcile the held-out forecast to decisions, clocks and exported row probabilities."""
import csv
import json
import math
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parents[2] / "labs/fourth_down"


def rows(name):
    with (HERE/name).open(newline="",encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def check():
    d = rows("decisions.csv")
    p = rows("holdout_predictions.csv")
    result = json.loads((HERE/"result.json").read_bytes())
    assert sha256((HERE/"decisions.csv").read_bytes()).hexdigest() == result["source_sha256"]
    early = {row["game_id"] for row in d if int(row["season"])<2020}
    late = {(row["game_id"],row["play_id"]):row for row in d if int(row["season"])>=2020}
    assert len(late)==len(p)==len({(row["game_id"],row["play_id"]) for row in p})
    assert not early.intersection(row["game_id"] for row in p)
    for row in p:
        event=late[row["game_id"],row["play_id"]]
        assert all(row[k]==event[k] for k in ("seconds","minute_return","return_play","return_drive","any_return","return_seconds","action"))
        sec=int(row["return_seconds"])
        assert int(row["minute_return"]) == (sec>=60)
        assert int(row["any_return"]) == (int(row["return_play"])>=0)
        if int(row["any_return"]):
            assert int(row["return_drive"]) > int(row["drive"]) and 0<=sec<=int(row["seconds"])
        for label in ("state", "clock", "clock_action"):
            assert 0<=float(row[label+"_minute_return"])<=float(row[label+"_any_return"])<=1
    measurements={}
    for group,selection in (("all",p),("trailing_late_field_goal",[r for r in p if r["action"]=="field_goal" and int(r["seconds"])<=300 and int(r["score_margin"])<0])):
        facts=result["holdout"][group]
        assert len(selection)==facts["decisions"]
        models={}
        for endpoint in ("minute_return","any_return"):
            reported=facts["endpoints"][endpoint]
            assert sum(int(r[endpoint]) for r in selection)==reported["events"]
            for model in ("clock","clock_action","state"):
                field=model+"_"+endpoint
                score=mean((float(r[field])-int(r[endpoint]))**2 for r in selection)
                assert math.isclose(score,reported["models"][model]["brier"],abs_tol=1e-10)
                models[field]=round(score,8)
        measurements[group]={"n":len(selection),"minute_return":sum(int(r["minute_return"]) for r in selection),"brier":models}
    return {"train_games":len(early),"test_games":len({r["game_id"] for r in p}),"test_decisions":len(p),
            "test_seasons":dict(sorted(Counter(r["season"] for r in p).items())),"reconciliation":measurements}


if __name__ == "__main__":
    print(json.dumps(check(),indent=2))
