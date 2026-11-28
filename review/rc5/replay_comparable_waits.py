"""Reconstruct the comparable spring waits and check the audited per-pitch endpoints.
Supply the external season files with --takes PATH and --landmarks PATH.
Add --check to compare with the saved comparable-waits.json. Reads only, prints JSON.
"""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path

START, END = "2026-04-11", "2026-05-31"
FROZEN = {
    "takes.csv.gz": "89ce1fe59f64c08360d43815bf2114d5e351bb8aba99a422a61e18d39eae4bc7",
    "landmarks.csv.gz": "623bcf409ab31add9d84f5a2122aeba701a8312bbedcba3a23c4b1e436989f2a",
}


def key(row):
    return tuple(int(row[k]) for k in ("game_pk", "at_bat_number", "pitch_number"))


def load_values(file):
    values = {}
    with file.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            outs, bases = int(row.pop("outs")), int(row.pop("base_mask"))
            for count, amount in row.items():
                b, s = map(int, count.split("-"))
                values[outs, bases, b, s] = int(amount)
    return values


def run_swing(row, scale):
    outs, bases, b, s = (int(row[k]) for k in ("outs", "base_mask", "balls", "strikes"))
    if b==3:
        occupied_after_walk=(1,3,3,7,5,7,7,7)[bases]
        on_ball = 100*int(bases==7) + scale[outs,occupied_after_walk,0,0]
    else:
        on_ball = scale[outs,bases,b+1,s]
    if s<2:
        on_strike = scale[outs,bases,b,s+1]
    else:
        on_strike = 0 if outs==2 else scale[outs+1,bases,0,0]
    return on_ball - on_strike


def rebuild(folder, takes, landmarks):
    for filename, path in (("takes.csv.gz", takes), ("landmarks.csv.gz", landmarks)):
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != FROZEN[filename]:
                raise ValueError(f"The supplied {filename} differs from the published study snapshot.")
    values=load_values(folder/"re288.csv")
    by_team=defaultdict(list)
    with gzip.open(takes,"rt",encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            if not START<=row["game_date"]<=END or int(row["inning"])<7:
                continue
            record=(key(row), int(row["inning"]), row["decision"], row["initial_call"],
                    int(row["adverse_inventory"]), row["eligible"]=="1", run_swing(row,values),
                    None if row["edge_inches"]=="" else float(row["edge_inches"]))
            by_team[(record[0][0],row["adverse_team"])].append(record)
    endings=Counter()
    anchors={}
    first_events=[]
    for stream in by_team.values():
        stream.sort()
        for i,(start,inning,decision,call,stock,eligible,value,_) in enumerate(stream):
            if not (inning==7 and decision=="pass" and call=="strike" and stock==1 and eligible and 10<=value<20):
                continue
            outcome="regulation_end"
            last=None
            uncertain=False
            for pitch,period,action,original,remaining,legal,gain,edge in stream[i+1:]:
                assert remaining==1
                if action=="confirmed":
                    outcome="exhausted"
                    break
                if not legal or gain<=value:continue
                if action=="overturned":
                    evidence="official_overturn"
                elif edge is None:
                    uncertain=True
                    continue
                elif original != ("ball" if edge>0 else "strike"):
                    evidence="tracking_inferred"
                else:
                    continue
                outcome="higher_value"
                last=pitch
                role="batting" if original=="strike" else "fielding"
                # All observed first opportunities in this comparison have a known earlier path.
                assert not uncertain,(start,pitch)
                first_events.append((pitch,evidence,role,period))
                break
            if uncertain and last is None:outcome="indeterminate_tracking"
            assert start not in anchors
            anchors[start]=(outcome,last)
            endings[outcome]+=1
    # The independent raw search above supplies every end independently. Confirm coverage
    # and endpoint identities against the separately archived landmark ledger.
    published={}
    with gzip.open(landmarks,"rt",encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            if not (START<=row["game_date"]<=END and row["inning"]=="7" and row["initial_call"]=="strike" and 0.10<=float(row["value_runs"])<0.20):
                continue
            anchor=key(row)
            terminal=(anchor[0],int(row["end_at_bat_number"]),int(row["end_pitch_number"])) if row["ending"]=="higher_value" else None
            assert anchor not in published
            published[anchor]=(row["ending"],terminal)
    assert anchors==published
    evidence_counts=Counter(item[1] for item in first_events)
    roles=Counter(item[2] for item in first_events)
    periods=Counter(item[3] for item in first_events)
    distinct={pitch:(ev,role,inning) for pitch,ev,role,inning in first_events}
    distinct_evidence=Counter(ev for ev,_,_ in distinct.values())
    return {
        "cohort":{"test_start":START,"test_end":END,"initial_inning":7,"initial_call":"strike",
                  "initial_decision":"pass","challenges_remaining":1,"value_runs_min_inclusive":0.10,
                  "value_runs_max_exclusive":0.20,"follow_through_inning":9},
        "waits":{"total":len(anchors),"games":len({x[0] for x in anchors}),"first_better":endings["higher_value"],
                 "last_challenge_lost_first":endings["exhausted"],"regulation_ended_first":endings["regulation_end"],
                 "unknown":endings["indeterminate_tracking"]},
        "first_better_by_wait":{"evidence":dict(sorted(evidence_counts.items())),"team_role":dict(sorted(roles.items())),
                                "inning":{str(k):periods[k] for k in sorted(periods)}},
        "distinct_first_better_pitches":{"total":len(distinct),"games":len({p[0] for p in distinct}),**dict(sorted(distinct_evidence.items()))},
        "source_sha256":FROZEN,
    }


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--takes", type=Path, required=True, help="Local takes.csv.gz from the source step in DATA_ACCESS.md.")
    parser.add_argument("--landmarks", type=Path, required=True, help="Local landmarks.csv.gz from the label step.")
    study = Path(__file__).resolve().parents[2] / "labs" / "abs_challenges" / "forecast_study"
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    receipt=rebuild(study, args.takes, args.landmarks)
    if args.check:
        assert receipt==json.loads((study/"data/comparable-waits.json").read_bytes())
    print(json.dumps(receipt,indent=2))
