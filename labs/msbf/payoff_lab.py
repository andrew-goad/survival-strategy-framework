"""Build the offline MSBF payoff exhibit from six pinned Andrew Goad study extracts."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
PIN = "d89a9ae1d0ecb3aaa655862e7e343532e33c773d"
SOURCE_URL = "https://github.com/andrew-goad/merchant-sales-based-financing-strategy-simulator"
MANIFEST_SHA256 = "7b56d3ac019423afb84e1ec4d8c61c5977d27f22ee75526b11b1094148450ce8"
CUTOFF = 120
SIDES = {"baseline": "baseline", "stress": "recession_energy"}
CONTRACT_FIELDS = ("contractual_repayment_usd", "remittance_rate_pct", "payback_multiple", "collection_horizon_days")
FILES = ("application_paths.csv", "funding_pairs.csv", "jointly_funded_terms_and_payoff.csv",
         "merchant_000462.csv", "merchant_000499_stress_sales.csv", "funded_paths_25000.csv")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_data(folder):
    manifest = (folder / "study_extract_sha256.json").read_bytes()
    require(hashlib.sha256(manifest).hexdigest() == MANIFEST_SHA256, "Unexpected source manifest")
    hashes = json.loads(manifest)
    result = {}
    for filename in FILES:
        path = folder / filename
        require(hashlib.sha256(path.read_bytes()).hexdigest() == hashes[filename],
                f"Input SHA-256 mismatch for {filename}")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            result[filename] = list(csv.DictReader(stream))
    return result, {name: hashes[name] for name in FILES}


def keyed(rows):
    records = {row["merchant_key"]: row for row in rows}
    require(len(records) == len(rows) and "" not in records, "Missing or duplicate merchant key")
    return records


def money(value):
    amount = Decimal(value)
    require(amount.is_finite() and amount >= 0, "Expected a nonnegative observed amount")
    return amount


def summarize_payoffs(days, cutoff=CUTOFF):
    """Discrete end-of-day payoffs, with administrative censoring after the final day."""
    size = len(days)
    require(size > 0, "Empty funded cohort")
    counts = Counter(day for day in days if day is not None)
    require(all(type(d) is int and 1 <= d <= cutoff for d in counts), "Invalid first payoff day")
    paid = 0
    median = None
    curve = []
    for day in range(cutoff + 1):
        at_risk = size - paid
        paid += counts[day]
        if median is None and 2 * paid >= size:
            median = day
        curve.append({"day": day, "atRisk": at_risk, "payoffs": paid, "paidFraction": paid / size})
    # Equal follow-up through cutoff for all still outstanding: mean min(T, cutoff) equals RMST.
    restricted_mean = sum(cutoff if day is None else day for day in days) / size
    return {"curve": curve, "medianDay": median, "restrictedMeanDays": restricted_mean,
            "paid": paid, "open": size - paid}


def build_local(tables):
    funding = keyed(tables["funding_pairs.csv"])
    paths = keyed(tables["application_paths.csv"])
    terms = keyed(tables["jointly_funded_terms_and_payoff.csv"])
    require(funding.keys() == paths.keys(), "Local application roster disagrees with funding roster")
    exposure = {side: set() for side in SIDES}
    for key, row in funding.items():
        for side, prefix in SIDES.items():
            indicator = row[f"{prefix}_funded"]
            require(indicator in ("0", "1"), "Invalid funded flag")
            active = indicator == "1"
            require((money(row[f"{prefix}_principal_usd"]) > 0) == active and
                    bool(paths[key][f"{prefix}_day_120_balance_usd"]) == active,
                    f"Local financing and endpoints disagree at {key}, {side}")
            if active:
                exposure[side].add(key)
    require(terms.keys() == exposure["baseline"] & exposure["stress"], "Funded-pair roster disagrees")
    merchants = []
    for key, row in sorted(terms.items()):
        merchant = {"id": key, "principal": {}}
        for side, prefix in SIDES.items():
            first = row[f"{prefix}_first_zero_day"]
            first = int(first) if first else None
            balance = money(paths[key][f"{prefix}_day_120_balance_usd"])
            require((first is None) == (balance > 0) and (first is None or 1 <= first <= CUTOFF),
                    f"Payoff day and day-120 balance disagree at {key}, {side}")
            merchant["principal"][side] = float(money(funding[key][f"{prefix}_principal_usd"]))
            merchant[side] = {"payoffDay": first, "balance120": float(balance)}
        merchant["matchingTerms"] = merchant["principal"]["baseline"] == merchant["principal"]["stress"] and all(
            Decimal(row[f"baseline_{field}"]) == Decimal(row[f"recession_energy_{field}"]) for field in CONTRACT_FIELDS)
        merchants.append(merchant)
    matching = [m for m in merchants if m["matchingTerms"]]
    groups = {}
    for name, cohort in (("jointlyFunded", merchants), ("matchingTerms", matching)):
        groups[name] = {"n": len(cohort)}
        for side in SIDES:
            groups[name][side] = summarize_payoffs([m[side]["payoffDay"] for m in cohort])
    selection = {"applications": len(funding), "baselineFunded": len(exposure["baseline"]),
                 "stressFunded": len(exposure["stress"]), "paired": len(merchants),
                 "matchingTerms": len(matching)}
    return selection, groups, merchants


def build_large(rows):
    """The larger extract contains funded-in-either records; unfinanced sides have blank amounts."""
    rows = keyed(rows)
    selection = {side: {"funded": 0, "open": 0} for side in SIDES}
    paired = {"funded": 0, "baselineOpen": 0, "stressOpen": 0}
    for key, row in rows.items():
        funded = {}
        outstanding = {}
        for side, prefix in SIDES.items():
            principal = row[f"{prefix}_principal_usd"]
            balance = row[f"{prefix}_day120_receivable_usd"]
            funded[side] = bool(principal)
            require(funded[side] == bool(balance) and (not principal or money(principal) > 0),
                    f"Missing or incoherent large-study exposure at {key}, {side}")
            outstanding[side] = bool(balance) and money(balance) > 0
            selection[side]["funded"] += int(funded[side])
            selection[side]["open"] += int(outstanding[side])
        require(any(funded.values()), "Both exposures absent in the funded-union extract")
        if all(funded.values()):
            paired["funded"] += 1
            for side in SIDES:
                paired[f"{side}Open"] += int(outstanding[side])
    selection["paired"] = paired
    return selection


def build_traces(tables, merchants):
    merchant_rows = {m["id"]: m for m in merchants}
    traces = {}
    for key, filename in (("M000462", "merchant_000462.csv"), ("M000499", "merchant_000499_stress_sales.csv")):
        first = key == "M000462"
        rows = tables[filename]
        require([int(r["day"]) for r in rows] == list(range(0 if first else 1, CUTOFF + 1)),
                f"Missing or duplicate daily observation for {key}")
        trace = []
        for row in rows:
            day = int(row["day"])
            if day == 1 and not first:
                # This trace supplies day-1 opening balances in place of a separate day-zero row.
                trace.append({"day": 0, "baselineBalance": float(money(row["baseline_opening"])),
                              "stressBalance": float(money(row["stress_opening"])),
                              "baselineRemittance": 0., "stressRemittance": 0.})
            entry = {"day": day}
            for side, prefix in SIDES.items():
                balance_col = f"{prefix}_receivable_usd" if first else f"{side}_closing"
                payment_col = f"{prefix}_remittance_usd" if first else f"{side}_paid"
                closing = money(row[balance_col])
                payment = money(row[payment_col]) if day else Decimal(0)
                if day:
                    opening = Decimal(str(trace[-1][f"{side}Balance"]))
                    require(opening - payment == closing, f"Daily balance mismatch: {key} {side} {day}")
                entry[f"{side}Balance"] = float(closing)
                entry[f"{side}Remittance"] = float(payment)
            trace.append(entry)
        for side in SIDES:
            zero = next((r["day"] for r in trace if r[f"{side}Balance"] == 0), None)
            expected = merchant_rows[key][side]
            require(zero == expected["payoffDay"] and trace[-1][f"{side}Balance"] == expected["balance120"],
                    f"Daily trace and payoff extract disagree for {key} {side}")
        traces[key] = trace
    return traces


def build(folder):
    tables, hashes = read_data(folder)
    selection, groups, merchants = build_local(tables)
    return {"schemaVersion": 1,
            "source": {"commit": PIN, "url": f"{SOURCE_URL}/tree/{PIN}/research-site/evidence",
                       "study": "750 · Local GUI Take 4", "cutoffDay": CUTOFF,
                       "largeStudy": "25,000 · AWS GUI", "manifestSha256": MANIFEST_SHA256,
                       "inputSha256": hashes},
            "selection": {"local": selection, "large": build_large(tables["funded_paths_25000.csv"])},
            "groups": groups, "merchants": merchants, "traces": build_traces(tables, merchants)}


def serialize(data):
    # Compact decimals preserve native JSON precision and keep the offline exhibit lightweight.
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return (payload + "\n").encode("utf-8"), ("window.MSBF_PAYOFF=" + payload + ";\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data", help="Pinned source-extract directory")
    parser.add_argument("--output-dir", type=Path, default=Path("msbf-run"), help="Destination for both results")
    args = parser.parse_args()
    result = build(args.data)
    json_bytes, js_bytes = serialize(result)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    # Finish both files on the destination filesystem before replacing either previous output.
    with TemporaryDirectory(dir=args.output_dir) as staging:
        staged = Path(staging)
        (staged / "reference-result.json").write_bytes(json_bytes)
        (staged / "msbf-data.js").write_bytes(js_bytes)
        for filename in ("reference-result.json", "msbf-data.js"):
            (staged / filename).replace(args.output_dir / filename)
    print(f"Verified {len(result['source']['inputSha256'])} extracts; "
          f"{result['selection']['local']['paired']} funded pairs; output {args.output_dir}")


if __name__ == "__main__":
    main()
