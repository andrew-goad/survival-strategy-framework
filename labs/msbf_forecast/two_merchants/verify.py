"""Verify the two synthetic payoff examples. See README.md for optional source replays."""
import argparse
from contextlib import ExitStack
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
from statistics import median, mean
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parents[1] / "msbf/data"
BASELINE = "BASELINE"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def cents(text):
    return int(Decimal(str(text)) * 100)


def browser_copy(data):
    return "window.MSBFTwoMerchants = " + json.dumps(data, indent=2, ensure_ascii=False) + ";\n"


def public_check(data):
    sources = data["source_sha256"]
    endpoints = PUBLIC / "funded_paths_25000.csv"
    receipt = HERE.parent / "receipt_25000.json"
    check(sha(endpoints) == sources["public_endpoints"] and sha(receipt) == sources["aggregate_receipt"],
          "Published endpoints or fitted study receipt changed")
    check(sha(PUBLIC/"study_extract_sha256.json") == sources["public_evidence_manifest"], "Upstream evidence manifest changed")
    audit = json.loads(receipt.read_bytes())
    source_key = {"holdout_daily_csv":"25000 AWS GUI", "training_daily_csv":"750 Local DBeaver"}
    for key,study in source_key.items():
        check(audit["inputs"][study]["daily_csv_sha256"] == sources[key], "Daily source identity differs")
    with endpoints.open(encoding="utf-8", newline="") as f:
        balances = {r["merchant_key"]:r["baseline_day120_receivable_usd"] for r in csv.DictReader(f)}
    for case in data["cases"]:
        d, outcome = case["day_30"], case["outcome"]
        check(cents(balances[case["merchant"]]) == cents(outcome["day_120_balance"]), "Day-120 endpoint differs")
        check(cents(case["opening_receivable"])-cents(d["remitted_total"]) == cents(d["balance"]), "Day-30 cash reconciliation failed")
        check(round(d["remitted_total"]/30, 2) == d["mean_daily"] and
              round(d["balance"]/max(d["remitted_total"]/30,1), 4) == d["pace_days"], "Payment pace differs")
        check((outcome["payoff_day"]<=60) == (outcome["day_60_balance"]==0), "Day-60 outcome differs from payoff day")
    portfolio = data["portfolio"]
    fit = audit["holdout"]["60"]
    check((portfolio["eligible_paths"],portfolio["eligible_merchants"],portfolio["paid_by_60"],portfolio["mean_predicted_payoff"]) ==
          (fit["fully_observed_n"],audit["inputs"]["25000 AWS GUI"]["eligible_merchants"],fit["observed_paid"],
           fit["models"]["calibrated_pace"]["mean_predicted_payoff"]), "Holdout totals differ")


def paths(path, member, expected_hash):
    # The original exports contain exactly one advance per merchant in each scenario.
    grouped = {}
    with ExitStack() as stack:
        if path.suffix.lower() == ".zip":
            archive = stack.enter_context(ZipFile(path))
            source = stack.enter_context(archive.open(member))
        else:
            source = stack.enter_context(path.open("rb"))
        check(hashlib.file_digest(source,"sha256").hexdigest()==expected_hash, "Daily input bytes differ from the reference study")
        source.seek(0)
        for r in csv.DictReader(io.TextIOWrapper(source, encoding="utf-8-sig", newline="")):
            merchant = r["merchant_application_id"].rsplit("_",2)[1]
            key = (r["scenario_code"],merchant)
            p = grouped.setdefault(key, {"total":0, "payoff":None})
            day = int(r["monitoring_day_index"])
            cash = cents(r["receivable_balance_after"])
            if day<=30:
                p["total"] += cents(r["actual_remittance_amount"])
            if day==30:
                p.update(balance=cash, date=r["monitoring_date"])
            if day==60:
                p["day60"] = cash
            if cash==0 and (p["payoff"] is None or day<p["payoff"]):
                p["payoff"] = day
    eligible = {key:p for key,p in grouped.items() if p["balance"]>0}
    for p in eligible.values():
        p["pace"] = p["balance"] / max(p["total"]/30,100)
    return eligible


def source_check(data,holdout,training):
    digests = data["source_sha256"]
    test = paths(holdout, "R1FactDailyMonitoring.csv", digests["holdout_daily_csv"])
    base = {m:p for (s,m),p in test.items() if s==BASELINE}
    central = median(p["balance"] for p in base.values())
    select = data["selection"]
    check(round(central/100,2)==select["baseline_median_balance"] and len(base)==select["baseline_open_paths"], "Day-30 risk set differs")
    lo,hi = select["balance_fraction_of_median"]
    near = {m:p for m,p in base.items() if lo*central<=p["balance"]<=hi*central}
    faster,slower = ([m for m,p in near.items() if low<=p["pace"]<=high] for low,high in select["pace_day_bands"])
    def order(keys):
        x,y = (near[k]["balance"] for k in keys)
        return (abs(x-y), abs((x+y)/2-central), *keys)
    pair = min(((a,b) for a in faster for b in slower), key=order)
    check(pair==tuple(c["merchant"] for c in data["cases"]), "Case selection differs")
    for case in data["cases"]:
        p, early, later = base[case["merchant"]], case["day_30"], case["outcome"]
        check((p["balance"],p["total"],p["date"],p["day60"],p["payoff"]) ==
              (cents(early["balance"]),cents(early["remitted_total"]),early["date"],cents(later["day_60_balance"]),later["payoff_day"]),
              "Original cash history differs")
    if training:
        from sklearn.isotonic import IsotonicRegression
        train = paths(training, "carrier/raw/r26/m2_5_r26.csv", digests["training_daily_csv"])
        def outcome(p):
            return int(p["payoff"] is not None and p["payoff"]<=60)
        model = IsotonicRegression(increasing=False,out_of_bounds="clip").fit(
            [p["pace"] for p in train.values()],[outcome(p) for p in train.values()])
        probabilities = dict(zip(test, model.predict([p["pace"] for p in test.values()])))
        perfect = [outcome(test[key]) for key,p in probabilities.items() if p==1]
        summary = data["portfolio"]["predicted_full_probability"]
        check((len(perfect),sum(perfect),perfect.count(0)) == (summary["paths"],summary["paid_by_60"],summary["still_open_at_60"]),
              "Outcomes for the full-probability group differ")
        check(round(mean(probabilities.values()),6)==data["portfolio"]["mean_predicted_payoff"], "Mean modeled probability differs")
        for case in data["cases"]:
            check(round(probabilities[(BASELINE,case["merchant"])],6)==case["day_30"]["estimated_payoff_by_60"],"Case probability differs")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holdout",type=Path,help="Original 25,000-study archive or its extracted daily CSV")
    parser.add_argument("--training",type=Path,help="Optional original 750-study archive or its extracted daily CSV")
    parser.add_argument("--emit-js",action="store_true",help="Print the portable JavaScript representation")
    args = parser.parse_args()
    if args.training and not args.holdout:
        parser.error("Provide the holdout when replaying the fitted predictions")
    data = json.loads((HERE/"cases.json").read_bytes())
    public_check(data)
    if args.holdout:
        source_check(data,args.holdout,args.training)
    if args.emit_js:
        print(browser_copy(data),end="")
    else:
        check((HERE/"cases.js").read_text(encoding="utf-8")==browser_copy(data),"Browser representation differs")
        print("Published cases, arithmetic, endpoints and study totals verified.")
        if args.holdout:
            print("Original holdout verified, including selection at day 30 and later outcomes.")
        if args.training:
            print("Original training replay matched both estimates and all 1,389 full-probability paths.")
