"""Freeze two forecasts on 2015–19 fourth downs and evaluate actual calls in 2020–25."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn import __version__ as sklearn_version

ROOT = Path(__file__).resolve().parent
LABELS = ["any_return", "minute_return"]
TIME_EDGES = np.array([60, 120, 180, 300, 450, 600])
ACTIONS = ["field_goal", "go", "punt"]


def design(d):
    t = d.seconds.to_numpy() / 60
    fg = (d.action == "field_goal").astype(float)
    go = (d.action == "go").astype(float)
    urgency = np.maximum(0, 5 - t)/5
    # Features and regularization are fixed in advance; league aggregates and outcome fields never enter X.
    return np.column_stack([t, np.log1p(t), *[np.maximum(0,t-v) for v in (1,2,3,5,10)],
                            d.off_timeouts, d.def_timeouts, urgency*d.off_timeouts, urgency*d.def_timeouts,
                            d.score_margin, d.score_margin*urgency, d.yards_to_goal, np.log1p(d.yards_to_go),
                            fg, go, urgency*fg, urgency*go])


def bin_id(x):
    return np.searchsorted(TIME_EDGES, x, side="right")


class ReturnForecast:
    def __init__(self, train):
        self.train = train
        self.scale = StandardScaler().fit(design(train))
        self.logit = LogisticRegression(C=1, max_iter=3000, solver="lbfgs")
        outcome = train.any_return + train.minute_return
        self.logit.fit(self.scale.transform(design(train)),outcome)
        if list(self.logit.classes_)!=[0,1,2]:
            raise ValueError("Training requires all three outcomes.")
        for field in ("seconds","off_timeouts","def_timeouts","score_margin","yards_to_goal","yards_to_go"):
            if not train[field].notna().all():
                raise ValueError(f"Missing training field {field}")
        self.by_clock = {}
        self.by_cell = {}
        self.by_action = {}
        t=train.assign(clock_group=bin_id(train.seconds))
        for key,g in t.groupby("clock_group"):
            self.by_clock[key]=g[LABELS].mean().to_numpy()
        for key,g in t.groupby(["clock_group","off_timeouts"]):
            self.by_cell[key]=(g[LABELS].sum().to_numpy()+10*self.by_clock[key[0]])/(len(g)+10)
        for key,g in t.groupby(["clock_group","off_timeouts","action"]):
            self.by_action[key]=(g[LABELS].sum().to_numpy()+10*self.by_cell[key[:2]])/(len(g)+10)

    def predict(self, frame):
        if not set(frame.action).issubset(ACTIONS):
            raise ValueError("Unknown action.")
        probabilities=self.logit.predict_proba(self.scale.transform(design(frame)))
        challenger = np.column_stack((probabilities[:,1]+probabilities[:,2], probabilities[:,2]))
        keys = list(zip(bin_id(frame.seconds),frame.off_timeouts,frame.action))
        baseline = np.array([self.by_cell.get(k[:2],self.by_clock[k[0]]) for k in keys])
        by_action = np.array([self.by_action.get(k,self.by_cell.get(k[:2],self.by_clock[k[0]])) for k in keys])
        # No later snap can leave a full minute when the current clock already reads under one.
        for matrix in (baseline,by_action,challenger):
            matrix[frame.seconds.to_numpy()<60,1] = 0
        return {"clock":baseline,"clock_action":by_action,"state":challenger}


def interval(diffs, game_ids):
    totals = pd.DataFrame({"game":game_ids, "diff":diffs}).groupby("game").agg(["sum","count"]).to_numpy()
    rng=np.random.default_rng(704)
    # Resample entire games with replacement; repeated fourth downs in a game stay together.
    estimates=[]
    for _ in range(20):
        draws=rng.integers(0,len(totals),size=(100,len(totals)))
        sums=totals[draws].sum(axis=1)
        estimates.extend(sums[:,0]/sums[:,1])
    return [float(v) for v in np.quantile(estimates,[.025,.975])]


def metrics(frame):
    record={"decisions":len(frame),"games":int(frame.game_id.nunique()),"endpoints":{}}
    for label in LABELS:
        y=frame[label].to_numpy()
        part={"events":int(y.sum()),"observed":float(y.mean()),"models":{}}
        losses={}
        for model in ("clock","clock_action","state"):
            pred=frame[f"{model}_{label}"].to_numpy()
            losses[model]=(pred-y)**2
            part["models"][model]={"mean":float(pred.mean()),"brier":float(losses[model].mean())}
        part["state_minus_clock_ci95"] = interval(losses["state"]-losses["clock"],frame.game_id.to_numpy())
        part["state_minus_action_clock_ci95"] = interval(losses["state"]-losses["clock_action"],frame.game_id.to_numpy())
        bins=pd.cut(frame["state_"+label],[-.001,.2,.4,.6,.8,1.0],include_lowest=True)
        part["calibration"]=[{"range":str(b),"n":len(g),"predicted":float(g["state_"+label].mean()),"actual":float(g[label].mean())}
                               for b,g in frame.groupby(bins,observed=True)]
        record["endpoints"][label]=part
    steps=frame[frame.any_return==1]
    if len(steps):
        record["observed_returns"]={"n":len(steps),"median_seconds_left":float(steps.return_seconds.median()),
                                     "median_yards_to_goal":float(steps.return_yards_to_goal.median())}
    return record


def run(source, manifest, dest):
    if dest.exists():
        raise ValueError("Choose a new destination.")
    raw_hash=sha256(source.read_bytes()).hexdigest()
    if raw_hash!=json.loads(manifest.read_bytes())["decisions_sha256"]:
        raise ValueError("Decision table differs from the source receipt.")
    data=pd.read_csv(source)
    if data.duplicated(["game_id","play_id"]).any() or not (data.minute_return==(data.return_seconds>=60)).all() or not (data.any_return==(data.return_play>=0)).all():
        raise ValueError("Duplicate decision or inconsistent endpoint.")
    train=data[data.season<=2019].copy()
    test=data[data.season>=2020].copy()
    if set(train.game_id)&set(test.game_id) or set(train.season)!=set(range(2015,2020)) or set(test.season)!=set(range(2020,2026)):
        raise ValueError("Season split or game identity mismatch.")
    model=ReturnForecast(train)
    for name,p in model.predict(test).items():
        for j,label in enumerate(LABELS):
            test[name+"_"+label]=p[:,j]
    late=(test.seconds<=300)&(test.score_margin<0)
    splits={"all":test,"trailing_late":test[late],"trailing_late_field_goal":test[late&(test.action=="field_goal")],
            "field_goal":test[test.action=="field_goal"],"go":test[test.action=="go"],"punt":test[test.action=="punt"]}
    result={"train_seasons":[2015,2019],"test_seasons":[2020,2025],"train_n":len(train),"train_games":int(train.game_id.nunique()),
            "fit":"Fixed penalized multinomial logistic regression, C=1, standardized training-only features.",
            "source_sha256":raw_hash,"sklearn":sklearn_version,"holdout":{k:metrics(v) for k,v in splits.items()}}
    result["seasons"]={str(y):{"decisions":len(g),"games":int(g.game_id.nunique()),
                           "actual":float(g.minute_return.mean()),"mean":float(g.state_minute_return.mean()),
                           "state_brier":float(((g.state_minute_return-g.minute_return)**2).mean()),
                           "clock_brier":float(((g.clock_minute_return-g.minute_return)**2).mean())} for y,g in test.groupby("season")}
    case=test[(test.game_id=="2020_20_TB_GB")&(test.play_id==3728)]
    if len(case)!=1 or case.iloc[0].any_return or case.iloc[0].minute_return:
        raise ValueError("Illustrative decision changed.")
    result["worked_game"]=json.loads(case.to_json(orient="records"))[0]
    scenarios=[]
    for clock in (129,189,249):
        for tos in (0,1,2,3):
            for action in ("field_goal","go"):
                item=case.copy().assign(seconds=clock,off_timeouts=tos,action=action)
                p=model.predict(item)
                # Count actual past calls in a published neighborhood before exposing precision or interpreting comparisons.
                region=train[(train.seconds.sub(clock).abs()<=60) & (train.off_timeouts.sub(tos).abs()<=1)
                              & train.score_margin.between(-8,-1) & train.yards_to_goal.between(1,20) & (train.action==action)]
                scenarios.append({"seconds":clock,"timeouts":tos,"action":action,
                                  "any":float(p["state"][0,0]),"minute":float(p["state"][0,1]),
                                  "clock_minute":float(p["clock"][0,1]),"action_clock_minute":float(p["clock_action"][0,1]),
                                  "local_training_n":len(region),"local_minute_events":int(region.minute_return.sum())})
    result["scenarios"]=scenarios
    dest.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage=Path(tmp)/"result";stage.mkdir()
        test.to_csv(stage/"holdout_predictions.csv",index=False,lineterminator="\n",float_format="%.10f")
        (stage/"result.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        stage.rename(dest)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=ROOT/"decisions.csv")
    p.add_argument("--sources",type=Path,default=ROOT/"sources.json")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    run(a.data,a.sources,a.output)
