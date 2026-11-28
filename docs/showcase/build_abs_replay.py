"""Render the case-day ABS study receipts as a static payload for the offline replay."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / "labs/abs_challenges/forecast_study"
KEYS = ("challenge", "later")
NAMES = {"challenge": "Win this challenge", "later": "Find a better call"}
GROUPS = {
    "challenge": "Hitters had two strikes and their team had one challenge left",
    "later": "Seventh-inning hitters let a call stand with one team challenge left. A reversal was worth at least 0.10 but less than 0.20 runs",
}
MEANINGS = {
    "challenge": "How often did hitters win when they asked for a review in a similar situation? Those hitters chose to challenge. Only Gonzales knew how this pitch looked from the plate.",
    "later": "When hitters let a similar call stand, how often did their team see a costlier missed call before its last challenge or the game ran out?",
}
def percent(x):
    return f"{100*x:.1f}%"

def number(x):
    return f"{x:,}"

def build_models(model):
    if model["case"]["game_pk"] != 824695 or model["case"]["game_date"] != "2026-04-10":
        raise ValueError("The forecast receipt belongs to another case.")
    questions = model["questions"]
    estimates={}
    for key in KEYS:
        q=questions[key]
        c=q["case"]
        observed_through=q["vintages"]["april"]["train_last"]
        if observed_through >= "2026-04-10":
            raise ValueError("The case estimate includes games after the decision.")
        unit=("overturns" if key=="challenge" else "better calls")
        notes=f"The simpler comparison gave {percent(c['benchmark_probability'])}. "
        if key=="challenge":
            notes+="Only an actual challenge gets an official ruling."
        else:
            variations=[v["case_probability"] for v in c["sensitivity"].values()]
            notes+=f"For pitches that teams let stand, we used tracking to judge the calls. Moving the edge of the strike zone slightly changed the forecast to between {percent(min(variations))} and {percent(max(variations))}."
        held=q["early_validation"]["case_context"]
        assessment = None
        later_check = "No later decisions matched this group."
        if held["rows"]:
            lo,hi = held["improvement_interval"]
            if hi < 0:
                later_check = "The simpler forecast was more accurate for this group."
            elif lo > 0:
                later_check = "Using closer matches gave more accurate forecasts for this group."
            else:
                later_check = "These games gave too little evidence to say which forecast was more accurate for this group."
            assessment = {"rate":held["observed"], "events":held["events"], "decisions":held["rows"],
                          "games":held["games"], "testStart":q["vintages"]["april"]["test_first"],
                          "testEnd":q["vintages"]["april"]["test_last"]}
        estimates["current" if key=="challenge" else "later"]={
            "asOf":observed_through, "probability":c["probability"],"n":c["context_n"],
            "meaning":MEANINGS[key],
            "support":f"{GROUPS[key]}. {number(c['context_successes'])} {unit} in {number(c['context_n'])} decisions across {number(c['context_games'])} games through {observed_through}.",
            "uncertainty":f"The estimate combines close matches with a larger group of earlier games. When we repeated the calculation with different samples of whole games, the middle 95% of estimates ranged from {percent(c['interval'][0])} to {percent(c['interval'][1])}.",
            "limitation":notes,"laterCheck":later_check,"heldout":assessment,
        }
    validation=[]
    for vintage,score,tag in (("april","early_validation","Case-day estimates"),("august","late_validation","Forecasts updated in August")):
        window=questions["later"]["vintages"][vintage]
        desc=f"We built these forecasts from games through {window['train_last']} and checked them against games from {window['test_first']} through {window['test_last']}. "
        desc+=("These are the forecasts shown for Gonzales." if vintage=="april" else "The August update includes games played after Gonzales had to decide.")
        rows=[]; details=[]
        for key in KEYS:
            q=questions[key][score]
            preds=q["models"]
            rows.append([NAMES[key],f"{q['benchmark_brier']:.4f}",f"{q['model_brier']:.4f}",f"{preds['state_model']['brier']:.4f}"])
            subgroup=q["case_context"]
            if subgroup["rows"]:
                details.append(f"{NAMES[key]}: {subgroup['rows']:,} later comparable decisions in {subgroup['games']:,} games. Average forecast {percent(subgroup['models']['display']['mean_predicted'])}, observed {percent(subgroup['observed'])}.")
            else:
                details.append(f"{NAMES[key]}: no later observations matched the case subgroup.")
        validation.append({"title":tag,"description":desc,"headers":["Question","Simple forecast","Similar plays","Full game details"],"rows":rows,
                           "caption":"Forecast error in later games (Brier score). Lower is better.","note":" ".join(details)})
    return estimates,validation

def comparable_breakdown(waits, later):
    counts = waits["waits"]
    found = waits["first_better_by_wait"]
    evidence = found["evidence"]
    distinct = waits["distinct_first_better_pitches"]
    if counts["total"] != later["decisions"] or counts["first_better"] != later["events"] or counts["games"] != later["games"]:
        raise ValueError("The recorded better-call paths do not match the held-out comparison.")
    if sum((evidence["official_overturn"],evidence["tracking_inferred"])) != counts["first_better"]:
        raise ValueError("The first-event evidence counts do not reconcile.")
    return {"events":counts["first_better"], "waits":counts["total"], "games":counts["games"],
            "official":evidence["official_overturn"], "inferred":evidence["tracking_inferred"],
            "defense":found["team_role"]["fielding"], "uniquePitches":distinct["total"]}


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--model",type=Path,default=LAB/"forecast_result.json")
    parser.add_argument("--case",type=Path,default=LAB/"case.json")
    parser.add_argument("--comparable-waits",type=Path,default=LAB/"data/comparable-waits.json")
    parser.add_argument("--case-only",action="store_true",help="Generate a replay explicitly lacking fitted estimates.")
    parser.add_argument("--output",type=Path,default=HERE/"abs-replay-data.js")
    args=parser.parse_args()
    case=json.loads(args.case.read_bytes())
    estimates,validation=({},[]) if args.case_only else build_models(json.loads(args.model.read_bytes()))
    payload=build_case(case)
    inputs = [args.case]
    if not args.case_only:
        inputs.extend([args.model, args.comparable_waits])
        waits = json.loads(args.comparable_waits.read_bytes())
        payload["waitBreakdown"] = comparable_breakdown(waits, estimates["later"]["heldout"])
    payload.update(estimates=estimates,validation=validation,sourceSHA256={
        p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs
    },researchLinks=[{"label":"Forecast results and validation (JSON)","url":"../../labs/abs_challenges/forecast_study/forecast_result.json"},
                     {"label":"Study design and source rules","url":"../../labs/abs_challenges/forecast_study/PROTOCOL.md"},
                     {"label":"Get the source data and rebuild locally","url":"../../labs/abs_challenges/forecast_study/DATA_ACCESS.md"}])
    encoded=json.dumps(payload,indent=2,ensure_ascii=True,allow_nan=False)
    args.output.write_text( "/* Generated from the study receipts by build_abs_replay.py. */\nwindow.ABS_REPLAY_DATA = "+encoded+";\n",encoding="utf-8")
    print(args.output)

# This is the played path, independent of the action the reader selects.
def build_case(case):
    if (case["game_pk"],case["at_bat_number"],case["pitch_number"]) != (824695,49,4):
        raise ValueError("Mismatched Gonzales pitch.")
    after=case["later"]; tr=case["reveal"]["tracking"]; example=after["highest_potential"]
    if tr["perspective"]!="catcher" or tr["units"]!="feet" or case["reveal"]["ruling"]!="overturned":
        raise ValueError("Unexpected tracking frame or case ruling.")
    tracking={new:tr[old] for new,old in [
        ("xFeet","plate_x"),("zFeet","plate_z"),("lowFeet","sz_bot"),("highFeet","sz_top"),
        ("radiusInches","assumed_ball_radius_inches"),("halfWidthInches","half_plate_inches"),
        ("clearanceInches","estimated_edge_inches_outside")]}
    counts=[{"label":label,"count":after[field]} for field,label in [
        ("pittsburgh_adverse_takes_with_inventory","Later calls against Pittsburgh"),
        ("higher_potential_count","More runs at stake"),
        ("higher_and_correctable_proxy_count","More at stake and likely wrong")]]
    later_text=(f"In {after['total_pitches']} later regulation pitches, Pittsburgh issued {after['pittsburgh_issued_challenges']} more challenges. "
                f"The most runs were at stake in the eighth against {example['batter']} "
                f"({example['potential_gain_runs']:.2f} expected runs). Tracking put the called ball {example['estimated_edge_inches_outside']:.1f} inches outside. "
                "A review would have been valuable if the umpire had missed. Here, tracking agrees with the call. This sequence followed the overturn. Passing on strike three would have ended Gonzales’s at-bat immediately.")
    return {"laterCounts":counts,"tracking":tracking,"laterReplay":later_text,
            "caseEvidence":"../../labs/abs_challenges/forecast_study/case.json"}

if __name__=="__main__":
    main()
