"""Build a paired Treasury quote snapshot from the official archive and annual XML.

Uses only Python's standard library. The archive's empty quote row is preserved.
The optional local source folder supports exact replay without network access.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import tempfile
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree as ET

ARCHIVE = "https://home.treasury.gov/system/files/276/yield-curve-rates-1990-2024.csv"
RATE_BASE = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
ANNUAL_XML = RATE_BASE + "pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value="
FROZEN_THROUGH = date(2026, 11, 27)


def fmt_rate(value):
    if value is None or value.strip() in {"", "N/A"}:
        return ""
    rate = Decimal(value)
    if not rate.is_finite() or rate.quantize(Decimal(".01")) != rate:
        raise ValueError(f"Unexpected precision or missing yield: {value!r}")
    return f"{rate:.2f}"


def read_archive(raw):
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        yield datetime.strptime(row["Date"], "%m/%d/%y").date(), fmt_rate(row["2 Yr"]), fmt_rate(row["10 Yr"])


def read_annual(raw):
    root = ET.fromstring(raw)
    if root.tag.rsplit("}", 1)[-1] != "feed":
        raise ValueError("Expected a Treasury XML feed")
    if any(link.get("rel") == "next" for link in root.findall("{*}link")):
        raise ValueError("Paginated XML response; obtain complete annual feed before replacing the snapshot")
    for properties in root.findall(".//{*}properties"):
        yield (date.fromisoformat(properties.findtext("{*}NEW_DATE")[:10]),
               fmt_rate(properties.findtext("{*}BC_2YEAR")), fmt_rate(properties.findtext("{*}BC_10YEAR")))


def collect(through, sources=None):
    if through.year < 2024:
        raise ValueError("For a historical cutoff use build_study.py on the complete pinned quote file")
    urls = [("official.csv", ARCHIVE), *((f"{year}.xml", ANNUAL_XML + str(year))
            for year in range(2025, through.year+1))]
    rows, inventory = {}, []
    for name, url in urls:
        if sources:
            raw = (sources / name).read_bytes()
        else:
            with urlopen(url, timeout=60) as response:
                raw = response.read()
        parsed = list(read_archive(raw) if name == "official.csv" else read_annual(raw))
        if not parsed:
            raise ValueError(f"No source rows in {name}")
        dates = [r[0] for r in parsed]
        if name != "official.csv" and any(day.year != int(name[:4]) for day in dates):
            raise ValueError(f"Unexpected year in {name}")
        inventory.append(dict(file=name, url=url, sha256=hashlib.sha256(raw).hexdigest(),
                              sourceRows=len(parsed), first=min(dates).isoformat(), last=max(dates).isoformat()))
        for day, two, ten in parsed:
            if day > through:
                continue
            if day in rows:
                raise ValueError(f"Duplicate source date {day}")
            rows[day] = (two, ten)
    if not rows:
        raise ValueError("No observations in requested date range")
    return rows, inventory


def serialize(rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["date", "two_year_pct", "ten_year_pct"])
    for day, rates in sorted(rows.items()):
        writer.writerow([day.isoformat(), *rates])
    return out.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", type=date.fromisoformat, default=FROZEN_THROUGH)
    parser.add_argument("--local-sources", type=Path, help="Directory containing official.csv and annual YYYY.xml files")
    parser.add_argument("--output", required=True, type=Path, help="A new output directory")
    args = parser.parse_args()
    dest = args.output.resolve()
    if dest.exists():
        parser.error("Choose a new output directory")
    rows, sources = collect(args.through, args.local_sources)
    content = serialize(rows)
    receipt = dict(requestedThrough=args.through.isoformat(), lastIncluded=max(rows).isoformat(),
                   snapshotSha256=hashlib.sha256(content).hexdigest(), sources=sources)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir()
        (stage / "daily_rates.csv").write_bytes(content)
        (stage / "sources.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        os.rename(stage, dest)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
