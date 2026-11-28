"""Build two as-of Senate nomination cohorts and their descriptive portfolio exhibit."""
import argparse
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys

from extract_source import HISTORY_URL, FLOOR_URL, LAST

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "your_question"))
from run_question import estimate

SOURCE_DIGEST = "3ab6fa426c575b68e1bbb16ca47639ee5483f73a23ea3b72681368c47d8fc6c0"
EARLIER = date(2020, 10, 15)
CONTRACT = {
    "question": "How long does a formally submitted U.S. Supreme Court nomination remain pending?",
    "entry": "The date on the president’s formal nomination letter to the Senate.",
    "event": "The nomination is confirmed, rejected, withdrawn, or returned to the president.",
    "censor": "The nomination remains pending at the end of the chosen observation date.",
    "unit": "days", "horizon": 60, "id_col": "nomination_id", "duration_col": "days_pending",
    "event_col": "disposed", "predictors": [],
}


def cohort_as_of(source, cutoff):
    result = []
    for row in source:
        start, terminal = (date.fromisoformat(row[key]) for key in ("nomination_date", "end_date"))
        if terminal <= start:
            raise ValueError(f"Incoherent dates for {row['nomination_id']}.")
        if start > cutoff:
            continue
        if start == cutoff:
            raise ValueError("The portable runner requires positive elapsed time; choose a cutoff after entry.")
        observed = terminal <= cutoff
        result.append({"nomination_id": row["nomination_id"], "days_pending": (min(terminal, cutoff)-start).days,
                       "disposed": int(observed), "status_as_of": row["outcome"] if observed else "pending"})
    return result


def day_60(rows):
    if any(row["days_pending"] <= 60 and not row["disposed"] for row in rows):
        raise ValueError("Incomplete 60-day follow-up prevents a complete-cohort tally.")
    counts = {"confirmed": 0, "another_disposition": 0, "pending": 0}
    for row in rows:
        if row["days_pending"] > 60:
            counts["pending"] += 1
        elif row["status_as_of"] == "confirmed":
            counts["confirmed"] += 1
        else:
            counts["another_disposition"] += 1
    return counts


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_cohort(path, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build(output):
    source = HERE / "nominations.csv"
    if sha256(source.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != SOURCE_DIGEST:
        raise ValueError("The pinned nominations source differs from the reviewed extract.")
    with source.open(encoding="utf-8", newline="") as file:
        submissions = list(csv.DictReader(file))
    final = cohort_as_of(submissions, LAST)
    earlier = cohort_as_of(submissions, EARLIER)
    curve, summary = estimate(final, CONTRACT)
    counts = day_60(final)
    n = len(final)
    exhibit = {
        "title": "How long does a Supreme Court nomination stay pending?",
        "question": CONTRACT["question"],
        "intro": "The Senate can confirm or reject a nomination. The president can withdraw it, and the Senate can return it. Each outcome ends that submission’s time on the calendar. Following every formal nomination from 1981 through 2022 shows how long that process took.",
        "entry": CONTRACT["entry"], "event": CONTRACT["event"], "censor": CONTRACT["censor"],
        "unit": "Calendar days per formal nomination", "cutoff": "December 31, 2022",
        "metrics": [
            {"label": "Formal nominations", "value": str(n), "detail": "16 confirmed, two withdrawn, one rejected and one returned."},
            {"label": "Median time pending", "value": f"{int(summary['median_event_time'])} days", "detail": "First day when at least half the submissions had reached a disposition."},
            {"label": "Pending after 60 days", "value": f"{counts['pending']}/{n}", "detail": "At day 60, five had been confirmed and two withdrawn. Seven had ended in total."},
        ],
        "chart": {"title": "Share of nominations still pending", "x_label": "Days from the formal nomination letter",
                  "y_label": "Share still pending", "series": [{"name": "1981–2022 nominations",
                  "points": [[0, 1.0]] + [[r["time"], round(r["event_free"], 12)] for r in curve]}]},
        "case": {"title": "What could an observer know on October 15, 2020?",
                 "text": "Amy Coney Barrett’s nomination had been pending for 16 days. It contributes 16 observed days to the historical replay, then leaves the risk set through administrative censoring. With the October 26 confirmation available, the completed record has an event at day 27.",
                 "timeline": [{"label": "September 29, 2020", "detail": "The formal nomination letter starts the clock."},
                              {"label": "October 15, 2020", "detail": "The replay ends while the submission is pending. Its later result is hidden."},
                              {"label": "October 26, 2020", "detail": "Confirmation ends the nomination after 27 elapsed days."}]},
        "limitations": [
            "The historical list uses the date on the president’s letter. A press announcement, hearing, floor vote and swearing-in measure different stages.",
            "The 20 submissions belong to 19 people. John Roberts’s withdrawn associate-justice nomination and his subsequent chief-justice nomination concern separate seats.",
            "At day 60, 5/20 were confirmed (25%), 2/20 ended another way (10%), and 13/20 remained pending (65%). The complement of the pending curve is the chance of any disposition in this cohort.",
            "One nomination remained pending beyond day 108. Merrick Garland’s formal return at day 293 accounts for the final drop. This small historical cohort describes past Senate proceedings. Future Senate conditions may differ.",
        ],
        "sources": [{"label": "U.S. Senate historical nomination table and date definitions", "url": HISTORY_URL},
                    {"label": "Senate floor activity, January 3, 2017 (Garland return)", "url": FLOOR_URL}],
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "question.json", CONTRACT)
    write_cohort(output / "cohort.csv", final)
    write_cohort(output / "cohort-2020-10-15.csv", earlier)
    write_json(output / "exhibit.json", exhibit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    build(parser.parse_args().output)
