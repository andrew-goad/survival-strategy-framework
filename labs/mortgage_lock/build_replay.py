"""Rebuild the two mortgage decisions and a later-date test from FRED CSV downloads."""
import argparse
import bisect
import csv
import hashlib
import io
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import fmean

LAB = Path(__file__).resolve().parent
FIRST = date(2022, 11, 17)
LAST = date(2026, 11, 25)
TREASURY_START = date(2022, 10, 1)
CASE_DATES = {date(2024, 9, 5), date(2024, 9, 19)}
KEYS = ("origin", "fourth_release", "mortgage_fell", "treasury_fell", "treasury_fell_lag2", "releases_seen", "hit")


def series(path, key, first):
    rates = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            day = date.fromisoformat(row.get("observation_date") or row["DATE"])
            raw = row[key].strip()
            if not first <= day <= LAST or raw in {"", "."}:
                continue
            bp = Decimal(raw) * 100
            if bp != bp.to_integral_value() or not bp.is_finite() or day in rates:
                raise ValueError(f"Invalid or duplicate {key} observation at {day}")
            rates[day] = int(bp)
    if not rates:
        raise ValueError(f"No usable {key} observations")
    return rates


def fingerprint(rates):
    normalized = "".join(f"{day},{rates[day]}\n" for day in sorted(rates))
    return hashlib.sha256(normalized.encode("ascii")).hexdigest()


def prepare(mortgage, treasury):
    dates = sorted(mortgage)
    quotes = sorted(treasury)
    if dates[0] != FIRST or dates[-1] != LAST:
        raise ValueError("Mortgage inputs must cover the full published study period.")

    def latest(cutoff):
        index = bisect.bisect_right(quotes, cutoff) - 1
        if index < 0 or cutoff - quotes[index] > timedelta(days=7):
            raise ValueError(f"Treasury quote missing through {cutoff}")
        return quotes[index]

    origins, cases = [], []
    for i in range(4, len(dates) - 4):
        start = dates[i]
        rate = mortgage[start]
        cutoff = start - timedelta(days=1)
        recent = latest(cutoff)
        earlier = latest(cutoff - timedelta(days=28))
        # Allow an additional complete Treasury business observation to pass before using a quote.
        lagged = latest(recent - timedelta(days=1))
        lagged_earlier = latest(lagged - timedelta(days=28))
        future = dates[i + 1:i + 5]
        hit = next((k for k, day in enumerate(future, start=1) if mortgage[day] <= rate - 25), None)
        origins.append({
            "origin": start.isoformat(), "fourth_release": future[-1].isoformat(),
            "mortgage_fell": int(rate < mortgage[dates[i - 4]]),
            "treasury_fell": int(treasury[recent] < treasury[earlier]),
            "treasury_fell_lag2": int(treasury[lagged] < treasury[lagged_earlier]),
            "releases_seen": hit or 4, "hit": int(hit is not None),
        })
        if start in CASE_DATES:
            cases.append({
                "date": start.isoformat(), "rate": rate / 100, "target": (rate - 25) / 100,
                "treasury_change": (treasury[recent] - treasury[earlier]) / 100,
                "treasury_quotes": [{"date": q.isoformat(), "rate": treasury[q] / 100} for q in (earlier, recent)],
                "lagged_treasury_quotes": [{"date": q.isoformat(), "rate": treasury[q] / 100} for q in (lagged_earlier, lagged)],
                "releases": [{"date": day.isoformat(), "rate": mortgage[day] / 100} for day in future],
            })
    if len(cases) != 2:
        raise ValueError("The two featured dates must appear among eligible origins.")
    return origins, cases


def counts(rows):
    return {"starts": len(rows), "hits": sum(r["hit"] for r in rows)}


def forecast(train, test, fields):
    groups = {}
    for row in train:
        key = tuple(row[f] for f in fields)
        n, hits = groups.get(key, (0, 0))
        groups[key] = (n + 1, hits + row["hit"])
    def probability(row):
        group = tuple(row[f] for f in fields)
        n, hits = groups[group]  # all published test groups have training support
        return (hits + 1) / (n + 2)
    return [((probability(row) - row["hit"]) ** 2) for row in test]


def annual_test(rows, year):
    first, last = f"{year}-01-01", f"{year}-12-31"
    train = [r for r in rows if r["fourth_release"] < first]
    test = [r for r in rows if r["origin"] >= first and r["fourth_release"] <= last]
    mortgage = forecast(train, test, ["mortgage_fell"])
    combined = forecast(train, test, ["mortgage_fell", "treasury_fell"])
    lagged = forecast(train, test, ["mortgage_fell", "treasury_fell_lag2"])
    # Within each offset, two rows have no common starting or following rate release.
    offsets = []
    for i in range(5):
        offsets.append(dict(offset=i + 1, **counts(test[i::5]),
                            brier_difference=round(fmean(combined[i::5]) - fmean(mortgage[i::5]), 8)))
    return dict(year=year, trained_on=counts(train), **counts(test), first_origin=test[0]["origin"],
                last_origin=test[-1]["origin"], observed_through=test[-1]["fourth_release"],
                base_brier=round(fmean(forecast(train, test, [])), 8),
                mortgage_only_brier=round(fmean(mortgage), 8), with_treasury_brier=round(fmean(combined), 8),
                lagged_treasury_brier=round(fmean(lagged), 8), disjoint_starts_by_offset=offsets)


def pilot(rows):
    early = [r for r in rows if r["origin"] >= "2024-01-01" and r["fourth_release"] <= "2025-12-31"]
    years = [annual_test(rows, y) for y in (2024, 2025, 2026)]
    return {"earlier": {"falling": counts([r for r in early if r["treasury_fell"]]),
                        "flat_or_rising": counts([r for r in early if not r["treasury_fell"]])},
            "later": years[-1], "previous_tests": years[:-1]}


def render_origins(rows):
    f = io.StringIO(newline="")
    writer = csv.DictWriter(f, fieldnames=KEYS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue()


def as_js(data):
    return "window.MortgageLockReplay = " + json.dumps(data, indent=2, ensure_ascii=True) + ";\n"


def payments(rate):
    monthly = Decimal(str(rate)) / 1200
    return Decimal(350000) * monthly / (1 - (1 + monthly) ** -360)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify_paths(data):
    cases = data["cases"]
    check(data["principal"] == 350000 and data["term_years"] == 30, "Illustrative loan terms differ")
    check([c["date"] for c in cases] == sorted(x.isoformat() for x in CASE_DATES), "Featured dates differ")
    check([c["treasury_change"] for c in cases] == [-0.19, -0.09], "Featured Treasury changes differ")
    expected = [[(False, 2144), (True, 2119), (True, 2119), (True, 2119)],
                [(False, 2116), (False, 2126), (False, 2171), (False, 2198)]]
    for case, checks in zip(cases, expected):
        check(Decimal(str(case["rate"])) - Decimal(str(case["target"])) == Decimal("0.25"), "Target must be 25 basis points below the starting rate")
        for limit, (hit, amount) in enumerate(checks, start=1):
            available = case["releases"][:limit]
            chosen = next((r for r in available if r["rate"] <= case["target"]), None)
            check((chosen is not None) == hit, f"Unexpected crossing for {case['date']} / {limit} releases")
            check(round(payments((chosen or available[-1])["rate"])) == amount, "Monthly payment differs")
    check(cases[0]["releases"][1]["date"] == cases[1]["date"], "The case transition differs")
    check([round(payments(c["rate"])) for c in cases] == [2178, 2119], "Starting payment differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mortgage", type=Path, help="FRED MORTGAGE30US CSV")
    parser.add_argument("--treasury", type=Path, help="FRED DGS10 CSV")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="compare with the bundled results")
    action.add_argument("--write-new", type=Path, metavar="DIRECTORY", help="write a fresh copy into a new directory")
    args = parser.parse_args()
    if bool(args.mortgage) != bool(args.treasury) or (args.write_new and not args.mortgage):
        parser.error("Supply both source CSVs for a source replay. --write-new requires both inputs.")
    if args.mortgage:
        mortgage = series(args.mortgage, "MORTGAGE30US", FIRST)
        treasury = series(args.treasury, "DGS10", TREASURY_START)
        rows, cases = prepare(mortgage, treasury)
        data = {"principal": 350000, "term_years": 30, "cases": cases, "pilot": pilot(rows),
                "inputs": {"through": LAST.isoformat(),
                           "MORTGAGE30US": {"observations": len(mortgage), "sha256": fingerprint(mortgage)},
                           "DGS10": {"observations": len(treasury), "sha256": fingerprint(treasury)}}}
    else:
        with (LAB / "origins.csv").open(newline="") as src:
            rows = [{k: v if k in ("origin", "fourth_release") else int(v) for k, v in r.items()} for r in csv.DictReader(src)]
        data = json.loads((LAB / "replay.json").read_text())
        check(data["pilot"] == pilot(rows), "Stored estimates differ from the derived-origin replay")
    verify_paths(data)
    contents = {"origins.csv": render_origins(rows), "replay.json": json.dumps(data, indent=2) + "\n", "replay-data.js": as_js(data)}
    if args.check:
        for name, expected in contents.items():
            if (LAB / name).read_text() != expected:
                raise SystemExit(f"Replay differs from packaged {name}. Inspect source vintages before comparing.")
        print(f"Passed: both decisions, all eight deadlines, and later-date forecast tests across {len(rows)} starting weeks.")
    else:
        args.write_new.mkdir(parents=True, exist_ok=False)
        for name, text in contents.items():
            (args.write_new / name).write_bytes(text.encode("utf-8"))


if __name__ == "__main__":
    main()
