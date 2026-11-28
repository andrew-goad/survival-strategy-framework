"""Extract the pinned historical cohort from two downloaded U.S. Senate HTML files."""
import argparse
import csv
from datetime import date, datetime
from html import unescape
from pathlib import Path
import re

HISTORY_URL = "https://www.senate.gov/legislative/nominations/SupremeCourtNominations1789present.htm"
FLOOR_URL = "https://www.senate.gov/legislative/LIS/floor_activity/2017/01_03_2017_final114_Senate_Floor.htm"
FIRST = date(1981, 1, 1)
LAST = date(2022, 12, 31)
FIELDS = ["nomination_id", "nominee", "seat_predecessor", "nomination_date", "end_date", "outcome"]


def text_only(html):
    html = re.sub(r"<sup\b[^>]*>.*?</sup>", "", html, flags=re.I | re.S)
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def parse_date(text):
    return datetime.strptime(text, "%b %d, %Y").date()


def extract(history, floor):
    outcomes = {"C": "confirmed", "W": "withdrawn", "R": "rejected"}
    rows = []
    for tr in re.findall(r"<tr\b[^>]*>(.*?)</tr>", history, flags=re.I | re.S):
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", tr, flags=re.I | re.S)
        if len(cells) != 11:
            continue
        name, seat, entry, _, result, terminal = cells[::2]
        try:
            started = parse_date(text_only(entry))
        except ValueError:
            continue
        if not FIRST <= started <= LAST:
            continue
        pn = re.search(r"/nomination/(\d+)(?:st|nd|rd|th)-congress/(\d+)", entry)
        if not pn:
            raise ValueError(f"Missing nomination ID for {text_only(name)}")
        identifier = f"PN{pn[2]}-{pn[1]}"
        result = text_only(result)
        if identifier == "PN1258-114":
            floor_text = text_only(floor)
            exact = r"PN1258\s*:\s*Merrick B\. Garland.*?--\s*Returned to the President"
            if not (result == "N" and not text_only(terminal) and "January 3, 2017" in floor_text
                    and re.search(exact, floor_text.split("PN1260", 1)[0])):
                raise ValueError("Missing dated evidence for Garland's return.")
            outcome, ended = "returned", date(2017, 1, 3)
        else:
            outcome, ended = outcomes[result], parse_date(text_only(terminal))
        rows.append(dict(zip(FIELDS, (identifier, text_only(name), text_only(seat), started, ended, outcome))))
    if len(rows) != 20 or len({row["nomination_id"] for row in rows}) != len(rows):
        raise ValueError(f"Expected 20 distinct historical submissions, received {len(rows)} rows.")
    return sorted(rows, key=lambda row: row["nomination_date"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path)
    parser.add_argument("floor", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = extract(args.history.read_text(encoding="utf-8"), args.floor.read_text(encoding="utf-8"))
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
