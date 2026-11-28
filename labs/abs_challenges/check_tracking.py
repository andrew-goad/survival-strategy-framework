"""Join a Statcast Search CSV to the pinned full-game sample and evaluate geometry."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from qualify import HERE, csv_gz, require

FIELDS = ("game_pk", "at_bat_number", "pitch_number", "inning", "inning_topbot",
          "balls", "strikes", "outs_when_up", "on_1b", "on_2b", "on_3b", "away_score", "home_score",
          "batter", "pitcher", "fielder_2", "description", "plate_x", "plate_z", "sz_bot", "sz_top")


def read_rows(path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8-sig", newline="")
    return path.open("r", encoding="utf-8-sig", newline="")


def tracking_rows(path, games):
    with read_rows(path) as handle:
        reader = csv.reader(handle)
        header = next(reader)
        i = header.index("game_pk")
        indexes = [header.index(field) for field in FIELDS]
        for row in reader:
            if row[i] in games:
                yield {k: row[j] for k, j in zip(FIELDS, indexes)}


def edge_inches(row):
    """Signed clearance beyond the zone after including an assumed 1.45-inch ball radius."""
    if not all(row[key] for key in ("plate_x", "plate_z", "sz_bot", "sz_top")):
        return None
    x, z, base, top = (float(row[key]) for key in ("plate_x", "plate_z", "sz_bot", "sz_top"))
    require(all(math.isfinite(n) for n in (x, z, base, top)) and base < top, "Invalid tracking geometry")
    return math.hypot(max(abs(x) * 12 - 8.5, 0), 12 * max(base - z, z - top, 0)) - 1.45


def compare(records, source):
    keys = {}
    for row in source:
        key = tuple(row[k] for k in ("game_pk", "at_bat_number", "pitch_number"))
        require(key not in keys, "Duplicate Statcast pitch")
        keys[key] = row
    passed_differences, confirmed_differences, seen = [], [], set()
    counts = Counter()
    for record in records:
        key = tuple(record[k] for k in ("game", "pa", "pitch"))
        require(key in keys and key not in seen, f"Missing or duplicate Gameday join {key}")
        seen.add(key)
        row = keys[key]
        for a, b in (("pitcher", "pitcher"), ("batter", "batter"), ("balls_before", "balls"),
                     ("strikes_before", "strikes"), ("inning", "inning")):
            require(record[a] == row[b], f"Pitch identification or count differs at {key}")
        half = {"Top": "top", "Bot": "bottom", "Bottom": "bottom"}.get(row["inning_topbot"])
        require(record["half"] == half, f"Half inning differs at {key}")
        decision = record["decision"]
        final = record["final_call"]
        if not final:
            continue
        reported = {"called_strike": "strike", "ball": "ball", "blocked_ball": "ball"}.get(row["description"])
        require(final == reported, f"Final called-pitch result differs at {key}")
        edge = edge_inches(row)
        if edge is None:
            counts["missing_coordinates_on_takes"] += 1
            continue
        estimate = "ball" if edge > 0 else "strike"
        counts["tracked_takes"] += 1
        if decision in ("confirmed", "overturned"):
            counts["reviewed_checked"] += 1
            if estimate != final:
                confirmed_differences.append(record["pitch_id"])
        if decision == "presumed-pass":
            counts["passes_checked"] += 1
            if record["adverse_before"] == "1":
                counts["passes_one_remaining"] += 1
            if abs(edge) <= 0.1:
                counts["passes_within_one_tenth_inch_of_threshold"] += 1
            if estimate != record["original_call"]:
                passed_differences.append(record["pitch_id"])
                if record["adverse_before"] == "1":
                    counts["estimated_misses_one_remaining"] += 1
    require(seen == set(keys), "Unmatched Statcast pitch")
    return dict(joined=len(keys), tracked_takes=counts["tracked_takes"],
                missing_coordinates_on_takes=counts["missing_coordinates_on_takes"],
                reviewed_checked=counts["reviewed_checked"], reviewed_disagreements=len(confirmed_differences),
                passed_checked=counts["passes_checked"], estimated_misses=len(passed_differences),
                passed_with_one=counts["passes_one_remaining"], estimated_misses_with_one=counts["estimated_misses_one_remaining"],
                passes_within_one_tenth_inch_of_threshold=counts["passes_within_one_tenth_inch_of_threshold"],
                estimated_missed_pitch_ids=passed_differences, reviewed_disagreement_ids=confirmed_differences)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE / "sample" / "statcast.csv.gz",
                        help="full or sample Statcast CSV or CSV.gz")
    parser.add_argument("--pitches", type=Path, default=HERE / "sample" / "pitches.csv.gz")
    parser.add_argument("--output", type=Path, help="new or empty output directory")
    args = parser.parse_args()
    if args.output and args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        parser.error("--output must be new or empty")
    with read_rows(args.pitches) as handle:
        records = list(csv.DictReader(handle))
    source = list(tracking_rows(args.source, {r["game"] for r in records}))
    source.sort(key=lambda r: tuple(int(r[k]) for k in ("game_pk", "at_bat_number", "pitch_number")))
    summary = compare(records, source)
    archive = csv_gz(source)
    digest = hashlib.sha256(gzip.decompress(archive)).hexdigest()
    report = {"sample_statcast_csv_sha256": digest, "result": summary}
    if args.output:
        args.output.mkdir(exist_ok=True, parents=True)
        (args.output / "statcast.csv.gz").write_bytes(archive)
        (args.output / "tracking-check.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
