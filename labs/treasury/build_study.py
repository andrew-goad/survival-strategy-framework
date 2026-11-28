"""Rebuild the recorded Treasury curve study and its browser exhibit from dated quotes."""
import argparse
import csv
import hashlib
import io
import json
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "your_question"))
from run_question import estimate

PIN = "f104df09ce825c2b1ef9d46ab8b0b6f761fc611e9bd96a01093ba0f4b4842e85"
URL = "https://home.treasury.gov/interest-rates-data-csv-archive/"
ANNUAL_HTML = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve&field_tdr_date_value="
INTERIM = "2023-12-29"
CASE = "2022-07-06"
CONTRACT = {
    "question": "Once the observed 10-year Treasury par yield falls below the 2-year yield, how long until it is at least as high again?",
    "entry": "First negative 10-year minus 2-year spread following a nonnegative paired Treasury quote.",
    "event": "First subsequent paired daily quote at which the 10-year yield equals or exceeds the 2-year yield.",
    "censor": "The fixed observation cutoff arrives while the last paired quote remains inverted, or a source row lacks one of the two rates.",
    "unit": "paired quote intervals", "horizon": 20, "id_col": "episode_id",
    "duration_col": "elapsed_quotes", "event_col": "ended", "predictors": [],
}
FIELDS = ["episode_id", "start_date", "last_date", "elapsed_quotes", "elapsed_calendar_days",
          "ended", "end_reason", "entry_spread_bp", "last_spread_bp"]


def read_quotes(content):
    result = []
    for row in csv.DictReader(io.StringIO(content.decode("utf-8"))):
        day = date.fromisoformat(row["date"]).isoformat()
        if result and result[-1]["date"] >= day:
            raise ValueError("Dates must be strictly increasing")
        point = {"date": day}
        for field, key in (("two_year_pct", "twoYear"), ("ten_year_pct", "tenYear")):
            value = row[field]
            if value:
                rate = Decimal(value)
                if not rate.is_finite() or rate != rate.quantize(Decimal(".01")):
                    raise ValueError(f"Invalid yield for {day}")
                point[key] = rate
            else:
                point[key] = None
        point["spread"] = (int(100 * (point["tenYear"] - point["twoYear"]))
                           if point["twoYear"] is not None and point["tenYear"] is not None else None)
        result.append(point)
    return result


def episodes(quotes):
    records, previous, start, last = [], None, None, None
    index = -1
    def close(end, end_index, reason):
        records.append(dict(episode_id="INV-" + start["date"], start_date=start["date"], last_date=end["date"],
                     elapsed_quotes=end_index - start_index,
                     elapsed_calendar_days=(date.fromisoformat(end["date"])-date.fromisoformat(start["date"])).days,
                     ended=int(reason == "nonnegative"), end_reason=reason,
                     entry_spread_bp=start["spread"], last_spread_bp=end["spread"]))
    for point in quotes:
        spread = point["spread"]
        if spread is None:
            if start is not None:
                close(last, index, "missing_paired_quote")
            start = None
            previous = None
            continue
        index += 1
        if spread < 0 and previous is not None and previous >= 0:
            start = point
            start_index = index
        elif spread >= 0 and start is not None:
            close(point, index, "nonnegative")
            start = None
        previous = spread
        last = point
    if start is not None:
        close(last, index, "study_cutoff")
    return records


def describe(quotes, records):
    if not quotes or not records:
        raise ValueError("A study requires observed inversion entries")
    # A cutoff landing on a new entry supplies zero intervals of follow-up.
    # Keep such entries in the audit while applying the positive-duration input contract.
    usable = [r for r in records if r["elapsed_quotes"] > 0]
    if not usable:
        raise ValueError("No episode has a subsequent paired quote")
    curve, stats = estimate(usable, CONTRACT)
    times = [5, 20, 60, 120]
    return dict(episodes=len(records), events=sum(r["ended"] for r in records),
                censored=len(records)-sum(r["ended"] for r in records),
                zeroFollowupExcludedFromCurve=len(records)-len(usable), validQuotes=sum(q["spread"] is not None for q in quotes),
                missingQuoteRows=sum(q["spread"] is None for q in quotes),
                medianSessions=stats["median_event_time"],
                curve=[dict(time=r["time"], atRisk=r["at_risk"], events=r["events"], censored=r["censored"],
                            survival=r["event_free"]) for r in curve],
                horizons=[dict(time=t, atRisk=sum(r["elapsed_quotes"]>=t for r in usable),
                               survival=estimate(usable, {**CONTRACT, "horizon":t})[1]["event_free_at_horizon"]) for t in times])


def study(quotes):
    valid = [q for q in quotes if q["spread"] is not None]
    cutoff_rows = [q for q in quotes if q["date"] <= INTERIM]
    all_episodes = episodes(quotes)
    past = episodes(cutoff_rows)
    nominated = next(r for r in all_episodes if r["start_date"] == CASE)
    prior = next(r for r in past if r["start_date"] == CASE)
    entry_index = next(i for i, q in enumerate(valid) if q["date"] == CASE)
    end_index = next(i for i, q in enumerate(valid) if q["date"] == nominated["last_date"])
    window = valid[entry_index-1:end_index+1]
    series = [dict(date=q["date"], spread=q["spread"], twoYear=float(q["twoYear"]), tenYear=float(q["tenYear"]),
                   session=i-1) for i,q in enumerate(window)]
    last = valid[-1]
    same = 0
    for quote in reversed(quotes):
        if quote["spread"] is None or (quote["spread"] < 0) != (last["spread"] < 0):
            break
        same += 1
    info = dict(sourceUrl=URL, sourceLabel="U.S. Department of the Treasury · Daily Treasury Par Yield Curve Rates",
                begin=valid[0]["date"], through=last["date"], summary=describe(quotes, all_episodes),
                interim={**describe(cutoff_rows, past), "through":INTERIM, "caseElapsed":prior["elapsed_quotes"], "caseSpread":prior["last_spread_bp"]},
                example=dict(start=CASE, end=nominated["last_date"], sessions=nominated["elapsed_quotes"],
                             calendarDays=nominated["elapsed_calendar_days"], points=series),
                latest=dict(date=last["date"], twoYear=float(last["twoYear"]), tenYear=float(last["tenYear"]),
                            spread=last["spread"], status="Inverted" if last["spread"]<0 else "Noninverted",
                            consecutivePairedQuotes=same, sourceUrl=ANNUAL_HTML+last["date"][:4]))
    return info, all_episodes, past


def write_result(out, quotes, pin):
    info, full, partial = study(quotes)
    info["quoteFileSha256"] = pin
    for name, rows in (("episodes.csv",full),("episodes_2023.csv",partial)):
        with (out/name).open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(row for row in rows if row["elapsed_quotes"]>0)
    def dated_contract(cutoff):
        return {**CONTRACT, "censor": f"Observation ends at the {cutoff} cutoff while a spell is still open, or at the last paired quote before a source row missing either yield."}

    for name, obj in (("reference-result.json", info), ("question.json", dated_contract(info["through"])),
                      ("question_2023.json", dated_contract(info["interim"]["through"]))):
        (out/name).write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n",encoding="utf-8")
    (out/"treasury-data.js").write_text("window.TreasuryStudy = "+json.dumps(info, separators=(",",":"))+";\n",encoding="utf-8")
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quotes", type=Path, default=HERE / "daily_rates.csv")
    parser.add_argument("--new-snapshot", action="store_true", help="Explicitly use an updated Treasury snapshot from prepare_quotes.py")
    parser.add_argument("--output", type=Path, required=True, help="New directory for dated results")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory")
    content = args.quotes.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    if digest != PIN and not args.new_snapshot:
        parser.error("Source differs from the pinned Treasury snapshot; use --new-snapshot only for a deliberate refresh")
    quotes = read_quotes(content)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        stage = Path(temp)/"result"
        stage.mkdir()
        info = write_result(stage, quotes, digest)
        stage.rename(args.output)
    print(f"{info['summary']['episodes']} observed episodes through {info['through']}; source SHA-256 {digest}")


if __name__ == "__main__":
    main()
