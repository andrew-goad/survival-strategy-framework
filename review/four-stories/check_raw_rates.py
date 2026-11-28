"""Independently reconcile the dated origins, payoff illustrations and later errors.

Run with the two FRED downloads described in labs/mortgage_lock/README.md.
This checker uses only the standard library and does not import the study builder.
"""
import argparse
import csv
import json
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

LAB = Path(__file__).resolve().parents[2] / "labs" / "mortgage_lock"
THROUGH = date(2026, 11, 25)


def observations(source, key, first):
    with source.open(encoding="utf-8-sig", newline="") as stream:
        records = {}
        for row in csv.DictReader(stream):
            day = date.fromisoformat(row.get("observation_date") or row["DATE"])
            value = row[key].strip()
            if first <= day <= THROUGH and value not in {"", "."}:
                assert day not in records, f"Duplicate observation on {day}"
                records[day] = Decimal(value)
        return records


def inspect(mortgage_file, treasury_file):
    mortgage = observations(mortgage_file, "MORTGAGE30US", date(2022, 11, 17))
    treasury = observations(treasury_file, "DGS10", date(2022, 10, 1))
    dates = sorted(mortgage)
    cases = json.loads((LAB / "replay.json").read_text())
    with (LAB / "origins.csv").open(newline="") as f:
        published = list(csv.DictReader(f))
    assert len(published) == len(dates) - 8
    for i, row in enumerate(published, start=4):
        day = dates[i]
        window = dates[i + 1:i + 5]
        flags = [mortgage[d] <= mortgage[day] - Decimal(".25") for d in window]
        latest = max(d for d in treasury if d < day)
        earlier = max(d for d in treasury if d < day - timedelta(days=28))
        assert row["origin"] == str(day) and row["fourth_release"] == str(window[-1])
        assert int(row["hit"]) == any(flags)
        assert int(row["releases_seen"]) == (flags.index(True) + 1 if any(flags) else 4)
        assert int(row["mortgage_fell"]) == (mortgage[day] < mortgage[dates[i - 4]])
        assert int(row["treasury_fell"]) == (treasury[latest] < treasury[earlier])

    ledgers = {}
    for case in cases["cases"]:
        day = date.fromisoformat(case["date"])
        idx = dates.index(day)
        assert mortgage[day] == Decimal(str(case["rate"]))
        assert [str(d) for d in dates[idx + 1:idx + 5]] == [r["date"] for r in case["releases"]]
        assert all(mortgage[date.fromisoformat(r["date"])] == Decimal(str(r["rate"])) for r in case["releases"])
        # The present value of 360 equal payments must equal the amount borrowed.
        payments = []
        for rate in [mortgage[d] for d in dates[idx:idx + 5]]:
            discount = 1 / (1 + rate / 1200)
            payment = Decimal(cases["principal"]) / sum(discount ** n for n in range(1, 361))
            payments.append(int(round(payment)))
        ledgers[str(day)] = payments
    assert list(ledgers.values()) == [[2178, 2144, 2119, 2116, 2126], [2119, 2116, 2126, 2171, 2198]]

    scores = {}
    for result in [*cases["pilot"]["previous_tests"], cases["pilot"]["later"]]:
        year = result["year"]
        train = [r for r in published if int(r["fourth_release"][:4]) < year]
        test = [r for r in published if int(r["origin"][:4]) == int(r["fourth_release"][:4]) == year]
        assert len(test) == result["starts"] and sum(int(r["hit"]) for r in test) == result["hits"]
        metrics = {}
        for label, fields in (("mortgage_only_brier", ["mortgage_fell"]), ("with_treasury_brier", ["mortgage_fell", "treasury_fell"])):
            errors = []
            for target in test:
                peers = [r for r in train if all(r[f] == target[f] for f in fields)]
                chance = Fraction(1 + sum(int(p["hit"]) for p in peers), 2 + len(peers))
                errors.append((chance - int(target["hit"])) ** 2)
            value = round(float(sum(errors) / len(test)), 8)
            assert value == result[label], (year, label, value)
            metrics[label] = value
        scores[year] = metrics
    return {"origins_verified": len(published), "illustrative_payments": ledgers, "later_date_scores": scores}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mortgage", type=Path)
    parser.add_argument("treasury", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.mortgage, args.treasury), indent=2))
