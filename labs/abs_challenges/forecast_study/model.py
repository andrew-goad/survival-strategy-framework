"""Evaluate two ABS forecasts on later whole games, with one pre-April-10 case.

The display estimates use smoothed frequencies. The logistic challenger uses
only state available at the call. Source geometry and rulings supply outcomes.
"""
import argparse
import hashlib
import json
from importlib.metadata import version
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder

from value import alternatives


CASE_GAME = 824695
CASE_DATE = "2026-04-10"
CASE_PA = 49
CASE_PITCH = 4
PRIOR = 20
SEED = 101426
REPLICATES = 1000
METHODS = ("benchmark", "display", "state_model")
PRIMARY_KEY = ["game_pk", "at_bat_number", "pitch_number"]
STATE = ["game_date", *PRIMARY_KEY, "inning", "initial_call", "balls", "strikes", "outs",
         "base_mask", "home_score", "away_score", "adverse_team", "home_team"]
LABELS = ["target", "target_narrow", "target_wide", "target_strict025", "target_permissive025"]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def opportunity_swing(row):
    after_ball, after_strike = alternatives(int(row.outs), int(row.base_mask), int(row.balls), int(row.strikes))
    return (after_ball - after_strike) / 100


def derived(frame):
    """Build named, auditable pre-call features. Outcome columns stay outside this mapping."""
    result = frame.copy()
    offense = result.initial_call.eq("strike")
    result["side"] = np.where(offense, "batting", "fielding")
    result["two_strikes"] = result.strikes.eq(2).astype(int)
    result["value_bin"] = np.floor((result.value_runs + 1e-10)*10).clip(0, 5).astype(int)
    home = result.adverse_team.eq(result.home_team)
    margin = (result.home_score - result.away_score) * np.where(home, 1, -1)
    result["margin_group"] = np.select([margin <= -2, margin == -1, margin == 0, margin == 1],
                                       ["behind2+", "behind1", "tie", "ahead1"], default="ahead2+")
    result["home"] = home.astype(int)
    result["count_state"] = result.balls.astype(str) + "-" + result.strikes.astype(str)
    result["side_count"] = result.side + "/" + result.count_state
    result["phase"] = pd.cut(result.inning, [0, 3, 6, 9], labels=["early", "middle", "late"]).astype(str)
    result["phase_value"] = result.phase + "/" + result.value_bin.astype(str)
    require(result.initial_call.isin(["ball", "strike"]).all(), "Invalid original call.")
    require(result.inning.between(1, 9).all(), "Regulation landmarks required.")
    return result


def read_inputs(takes, landmark_file):
    needed = set(STATE + ["adverse_inventory", "decision", "eligible"])
    # The local season ledger contains hundreds of thousands of takes. Keep
    # only reviewed attempts and the staged identifier for the opening case.
    attempts, case_parts, pass_keys = [], [], []
    for chunk in pd.read_csv(takes, usecols=lambda c: c in needed, chunksize=16000):
        require(needed <= set(chunk.columns), "Pitch extract omits a required field.")
        require(not chunk.duplicated(PRIMARY_KEY).any(), "Duplicate pitch identity.")
        selected_case = (chunk.game_pk == CASE_GAME) & (chunk.at_bat_number == CASE_PA) & (chunk.pitch_number == CASE_PITCH)
        if selected_case.any():
            case_parts.append(chunk.loc[selected_case])
        one = chunk.adverse_inventory.eq(1)
        actual = chunk.decision.isin(["overturned", "confirmed"])
        attempts.append(chunk.loc[one & actual])
        passed = one & chunk.eligible.eq(1) & chunk.decision.eq("pass")
        pass_keys.append(chunk.loc[passed, PRIMARY_KEY])
    require(case_parts, "Case pitch could not be identified.")
    case_row = pd.concat(case_parts, ignore_index=True)
    require(len(case_row) == 1 and case_row.iloc[0].game_date == CASE_DATE, "Case pitch could not be identified.")
    require(case_row.iloc[0].adverse_inventory == 1 and case_row.iloc[0].initial_call == "strike", "Wrong case state.")
    case_row["value_runs"] = opportunity_swing(case_row.iloc[0])
    require(abs(case_row.iloc[0].value_runs-.12) < 1e-10, "Unexpected Gonzales case run value.")
    challenge = pd.concat(attempts, ignore_index=True)
    require(not challenge.duplicated(PRIMARY_KEY).any(), "Duplicated challenge.")
    require(challenge.eligible.eq(1).all(), "An officially attempted challenge was marked ineligible.")
    challenge["target"] = challenge.decision.eq("overturned").astype(int)
    # For the attempts fit, the run value is a function only of this known count/base/out state.
    swings = {k: (b-s)/100 for k in challenge[["outs","base_mask","balls","strikes"]].drop_duplicates().itertuples(index=False, name=None)
              for b,s in [alternatives(*k)]}
    cols = ["outs","base_mask","balls","strikes"]
    challenge["value_runs"] = [swings[k] for k in challenge[cols].itertuples(index=False, name=None)]
    use = set(STATE + LABELS + ["value_runs","ending","target_lower","target_upper"])
    later = pd.read_csv(landmark_file, usecols=lambda c: c in use, low_memory=False)
    require(use <= set(later.columns), "Landmarks omit a required target or state field.")
    require(not later.duplicated(PRIMARY_KEY).any(), "Duplicate landmark identity.")
    taken_keys = pd.concat(pass_keys, ignore_index=True).sort_values(PRIMARY_KEY).reset_index(drop=True)
    landmark_keys = later[PRIMARY_KEY].sort_values(PRIMARY_KEY).reset_index(drop=True)
    require(taken_keys.equals(landmark_keys), "Landmarks do not cover exactly the eligible original one-challenge passes.")
    for col in LABELS + ["target_lower", "target_upper"]:
        require(later[col].dropna().isin([0, 1]).all(), f"Unexpected {col}.")
    check_label_ranges(later)
    return {q: derived(df.loc[df.game_pk != CASE_GAME]) for q,df in [("challenge",challenge),("later",later)]}, derived(case_row)


def grouping(q):
    return (["inning"], ["inning", "side", "value_bin"]) if q == "later" else (["side"], ["side","two_strikes"])


def check_label_ranges(later):
    observed = later["target"].notna()
    known = later.loc[observed]
    require((known.target >= known.target_lower).all() and (known.target <= known.target_upper).all(),
            "Primary target outside its missingness bounds.")
    for lower, upper in [("target_narrow", "target_wide"), ("target_strict025", "target_permissive025")]:
        available = known[[lower, "target", upper]].dropna()
        require((available[lower] <= available.target).all() and (available.target <= available[upper]).all(),
                "Primary target outside its geometric envelope.")


def counts(df, keys, target):
    return df.groupby(keys, sort=False, observed=True)[target].agg(["size", "sum"]).rename(columns={"size":"n","sum":"k"})


class RateModel:
    def __init__(self, train, target, q):
        self.parent_key, self.cell_key = grouping(q)
        self.global_rate = (train[target].sum() + .5) / (len(train) + 1)
        self.parent = counts(train, self.parent_key, target)
        self.cells = counts(train, self.cell_key, target)

    def predict(self, sample):
        p = sample[self.parent_key].join(self.parent, on=self.parent_key).fillna(0)
        base = (p["k"] + PRIOR*self.global_rate) / (p["n"]+PRIOR)
        c = sample[self.cell_key].join(self.cells, on=self.cell_key).fillna(0)
        displayed = (c["k"] + PRIOR*base) / (c["n"]+PRIOR)
        return base.to_numpy(), displayed.to_numpy()


class StateModel:
    """Fixed ridge logistic regression with availability-safe categorical state interactions."""
    def __init__(self, train, target, q):
        self.cols = ["inning", "side_count", "outs", "base_mask", "margin_group", "home"]
        if q == "later":
            self.cols += ["value_bin","phase_value"]
        self.encoder = OneHotEncoder(handle_unknown="ignore", dtype=np.float64)
        x = self.encoder.fit_transform(train[self.cols].astype(str))
        self.logit = LogisticRegression(C=0.2, solver="lbfgs", max_iter=500, tol=1e-8).fit(x, train[target])
        require(self.logit.n_iter_[0] < self.logit.max_iter, "Logistic challenger did not converge.")

    def predict(self, data):
        x = self.encoder.transform(data[self.cols].astype(str))
        return self.logit.predict_proba(x)[:,1]


def select_cell(train, case, keys):
    return train[keys].eq(case.iloc[0][keys], axis=1).all(axis=1)


def game_bootstrap(aggregate, statistic):
    """Percentile intervals resampling whole games, preserving all their landmarks."""
    game_values = aggregate.to_numpy(float)
    rng = np.random.default_rng(SEED)
    batch = 25
    values = []
    for start in range(0, REPLICATES, batch):
        indices = rng.integers(len(game_values), size=(min(batch, REPLICATES-start), len(game_values)))
        total = game_values[indices].sum(axis=1)
        values.extend(statistic(total))
    return [float(x) for x in np.nanpercentile(np.asarray(values), [2.5, 97.5], axis=0).T.ravel()]


def case_summary(train, case, q, rates, state):
    parent_keys, cell_keys = grouping(q)
    parent_mask = select_cell(train, case, parent_keys)
    m = select_cell(train, case, cell_keys)
    y = train.target
    game = pd.DataFrame({"all_n":1, "all_k":y, "parent_n":parent_mask.astype(int), "parent_k":y*parent_mask,
                         "cell_n":m.astype(int), "cell_k":y*m, "game_pk":train.game_pk}).groupby("game_pk").sum()
    def statistic(z):
        all_n, all_k, pn, pk, cn, ck = z.T
        global_rate = (all_k+.5)/(all_n+1)
        return (ck + PRIOR*(pk + PRIOR*global_rate)/(pn + PRIOR))/(cn + PRIOR)
    base,p = rates.predict(case)
    return {"method":"display", "probability":float(p[0]), "interval":game_bootstrap(game,statistic),
            "benchmark_probability":float(base[0]), "state_model_probability":float(state.predict(case)[0]),
            "context_n":int(m.sum()), "context_games":int(train.loc[m,"game_pk"].nunique()),
            "context_successes":int(y[m].sum()), "context_rate":float(y[m].mean()) if m.any() else None,
            "context":{col:case.iloc[0][col].item() if isinstance(case.iloc[0][col],np.generic)
                       else str(case.iloc[0][col]) for col in cell_keys},
            "parent_n":int(parent_mask.sum()),"parent_successes":int(y[parent_mask].sum()),
            "train_rows":len(train), "train_games":len(game)}


def score_group(frame):
    if frame.empty:
        return {"rows":0, "games":0}
    y=frame.target.to_numpy()
    by=pd.DataFrame({"game_pk":frame.game_pk,"n":1,"events":y})
    measures={}
    for method in METHODS:
        p=frame[method].to_numpy()
        by["s_"+method]=p
        by["loss_"+method]=(p-y)**2
        measures[method]={"mean_predicted":float(p.mean()), "brier":float(np.mean((p-y)**2)),
                          "calibration_gap":float(np.mean(p-y))}
    sums=by.groupby("game_pk", sort=True).sum()
    def statistic(t):
        n,events,p_base,l_base,p_disp,l_disp,p_state,l_state=t.T
        return np.column_stack([(l_base-l_disp)/n, (l_base-l_state)/n, (p_disp-events)/n, events/n])
    ci=game_bootstrap(sums,statistic)
    return {"rows":len(frame), "games":len(sums), "events":int(y.sum()),"observed":float(y.mean()),
            "observed_interval":ci[6:8],"models":measures,
            "benchmark_brier":measures["benchmark"]["brier"], "model_brier":measures["display"]["brier"],
            "brier_improvement":float(measures["benchmark"]["brier"]-measures["display"]["brier"]),
            "improvement_interval":ci[0:2], "state_improvement_interval":ci[2:4], "display_calibration_interval":ci[4:6]}


def calibration_bins(data):
    bins = pd.cut(data.display, np.linspace(0,1,6), include_lowest=True)
    return [{"bin":str(index),"rows":len(g),"games":g.game_pk.nunique(),"predicted":g.display.mean(),"observed":g.target.mean()}
            for index,g in data.groupby(bins,observed=True)]


def source_counts(frame):
    output = {"rows":len(frame),"games":int(frame.game_pk.nunique())}
    if "ending" in frame:
        output.update(primary_missing=int(frame.target.isna().sum()),
                      outcomes={str(k):int(v) for k,v in frame.ending.value_counts(dropna=False).items()})
    return output


def fit_vintage(train_source, test_source, case, q, vintage, game_outputs):
    train=train_source.loc[train_source.target.notna()].copy()
    test=test_source.loc[test_source.target.notna()].copy()
    require(len(train)>0 and len(test)>0 and train.game_date.max()<test.game_date.min(), "Split is empty or nonchronological.")
    require(not set(train.game_pk) & set(test.game_pk), "Game leakage across the split.")
    require(CASE_GAME not in train.game_pk.values and CASE_GAME not in test.game_pk.values,"Case game entered fitting or testing.")
    rates=RateModel(train,"target",q)
    state=StateModel(train,"target",q)
    test["benchmark"],test["display"]=rates.predict(test)
    test["state_model"]=state.predict(test)
    require(test[list(METHODS)].apply(lambda c:c.between(0,1).all()).all(),"Invalid probability.")
    summary=case_summary(train,case,q,rates,state)
    scores=score_group(test)
    scores["case_context"]=score_group(test[select_cell(test,case,grouping(q)[1])])
    scores["late_and_case_side"]=score_group(test[(test.inning>=7)&(test.side==case.iloc[0]["side"])])
    scores["display_calibration_bins"]=calibration_bins(test)
    audit=test[["game_pk","game_date","target",*METHODS]].copy()
    audit["case_context"]=select_cell(test,case,grouping(q)[1]).astype(int)
    for m in METHODS:
        audit[f"{m}_loss"]=(audit[m]-audit.target)**2
    audit["rows"]=1
    audit=audit.groupby(["game_pk","game_date"],sort=True).sum().reset_index()
    audit["question"]=q
    audit["vintage"]=vintage
    game_outputs.append(audit)
    if q=="later":
        sensitivity={}
        for t in LABELS[1:]:
            a=train_source[train_source[t].notna()]
            b=test_source[test_source[t].notna()]
            alt=RateModel(a,t,q)
            _, pp=alt.predict(case)
            _, pred=alt.predict(b)
            sensitivity[t]={"case_probability":float(pp[0]),"train_rows":len(a),"test_rows":len(b),
                            "test_observed":float(b[t].mean()), "test_predicted":float(pred.mean()),
                            "test_brier":float(np.mean((pred-b[t].to_numpy())**2))}
        summary["sensitivity"]=sensitivity
        bounds={}
        for t in ["target_lower","target_upper"]:
            require(train_source[t].notna().all(), "Missing an extreme missingness-bound label.")
            _, pp=RateModel(train_source,t,q).predict(case)
            bounds[t]={"case_probability":float(pp[0]), "test_observed":float(test_source[t].mean())}
        summary["missingness_bounds"]=bounds
    return {"train_first":train.game_date.min(),"train_last":train.game_date.max(),"test_first":test.game_date.min(),
            "test_last":test.game_date.max(), "source_train":source_counts(train_source),"source_test":source_counts(test_source),
            "case":summary,"validation":scores}


def run(takes, landmarks):
    cohorts,case=read_inputs(takes,landmarks)
    result={"schema":1,
            "software":{name:version(name) for name in ("numpy","pandas","scikit-learn")},
            "methods":{"benchmark":"Inning (later) or batting/fielding side (challenge), shrunk by 20 to the smoothed cohort rate.",
                       "display":"Case-context frequency, shrunk by 20 to the corresponding benchmark.",
                       "state_model":"L2 logistic, C=0.2, fixed pre-call state features; no tuning on later games.",
                       "uncertainty":"Two-sided 95% percentile bootstrap with whole games as clusters. Brier differences are paired on the same test games. Descriptive of these 2026 games."},
            "case":{"game_pk":CASE_GAME,"game_date":CASE_DATE,"at_bat_number":CASE_PA,
                               "pitch_number":CASE_PITCH,"value_runs":float(case.iloc[0].value_runs)},
            "seed":SEED,"cluster_replicates":REPLICATES, "pseudo_rows":PRIOR,
            "data_sha256":{"takes":sha(takes),"landmarks":sha(landmarks)},"questions":{}}
    exports=[]
    for q,data in cohorts.items():
        early=fit_vintage(data[data.game_date<CASE_DATE],data[(data.game_date>CASE_DATE)&(data.game_date<"2026-06-01")],
                          case,q,"april",exports)
        late=fit_vintage(data[data.game_date<"2026-08-01"],data[data.game_date>="2026-08-01"],case,q,"august",exports)
        question={"label":"How likely is a better opportunity to come?" if q=="later" else "How likely am I to win this challenge?",
                  "estimand":("Higher-value, adjudicated or tracking-inferred opportunity before team inventory exhaustion or regulation ends, among actual passes."
                              if q=="later" else "Official overturn among chosen challenges with one remaining."),
                  "case":early["case"],"early_validation":early["validation"],"late_validation":late["validation"],
                  "vintages":{k:{i:v for i,v in a.items() if i not in ["validation","case"]} for k,a in [("april",early),("august",late)]}}
        if q=="later":
            question["late_sensitivity"]=late["case"]["sensitivity"]
        result["questions"][q]=question
    return result,pd.concat(exports,ignore_index=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--takes",required=True,type=Path)
    parser.add_argument("--landmarks",required=True,type=Path)
    parser.add_argument("--output-dir",required=True,type=Path)
    args=parser.parse_args()
    require(not args.output_dir.exists(),"Use a new output directory.")
    receipt, aggregates=run(args.takes,args.landmarks)
    encoded=json.dumps(receipt,allow_nan=False,indent=2)+"\n"
    args.output_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output_dir.parent) as work:
        stage = Path(work)/"output"
        stage.mkdir()
        (stage/"forecast_result.json").write_text(encoded,encoding="utf-8")
        aggregates.to_csv(stage/"heldout_by_game.csv.gz",index=False,float_format="%.12g",
                          compression={"method":"gzip","mtime":0})
        stage.rename(args.output_dir)
    print(f"Scored both questions; wrote results to {args.output_dir}")


if __name__=="__main__":
    main()
