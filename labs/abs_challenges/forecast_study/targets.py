"""Label the next more valuable ABS opportunity for actual one-challenge passes.

Run as a standalone script on source.py's regulation takes. Official reviews
overrule location estimates. Missing future tracking is bracketed explicitly.
"""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import gzip
import hashlib
import io
from itertools import groupby
import json
import math
from pathlib import Path
import tempfile

try:
    from .value import potential
except ImportError:  # Standalone replay kit.
    from value import potential


ENTRY = ("game_date", "game_pk", "at_bat_number", "pitch_number", "inning", "half",
         "batting_team", "fielding_team", "adverse_team", "home_team", "away_team",
         "balls", "strikes", "outs", "base_mask", "home_score", "away_score",
         "adverse_inventory", "initial_call")
CASE_ID = ("824695", 49, 4)
# Radii in inches. A positive clearance is outside the nominal zone.
VARIANTS = ("target", "target_zone_small010", "target_zone_large010", "target_narrow", "target_wide",
            "target_zone_small025", "target_zone_large025", "target_strict025", "target_permissive025")
MASK = (1 << len(VARIANTS)) - 1


def truth(value):
    if str(value).strip().lower() in ("1", "true", "yes"):
        return True
    if str(value).strip().lower() in ("0", "false", "no"):
        return False
    raise ValueError(f"Invalid eligibility flag: {value!r}")


def incorrectly_called(initial, edge_inches, zone_shift):
    """Compare observed original call with an expanded (+) or shrunken zone."""
    return initial != ("ball" if edge_inches > zone_shift else "strike")


def geometry_bits(initial, edge, tracked=None):
    # The source computes its nominal call from full-precision coordinates before rounding edge_inches.
    central = (initial != tracked) if tracked else incorrectly_called(initial, edge, 0)
    result = [central]
    for radius in (0.10, 0.25):
        smaller = incorrectly_called(initial, edge, -radius)
        larger = incorrectly_called(initial, edge, radius)
        result.extend((smaller, larger, smaller and larger, smaller or larger))
    return sum(int(flag) << index for index, flag in enumerate(result))


@dataclass
class Take:
    row: dict
    pa: int
    pitch: int
    amount: int
    action: str
    eligible: bool
    inventory: int
    flips: int | None


def decode(row):
    """Validate keys before ordered follow-up. Both taker roles use positive team gain."""
    initial = row["initial_call"]
    if initial not in ("ball", "strike") or row["final_call"] not in ("ball", "strike"):
        raise ValueError("Called-pitch ledger contains a non-call.")
    if row["adverse_team"] != row["batting_team" if initial == "strike" else "fielding_team"]:
        raise ValueError("Adverse club conflicts with the original pitch call.")
    action = row["decision"]
    if action not in ("pass", "confirmed", "overturned"):
        raise ValueError(f"Unknown pitch decision {action!r}.")
    if (row["final_call"] != initial) != (action == "overturned"):
        raise ValueError("Official ruling disagrees with the initial/final calls.")
    inventory = int(row["adverse_inventory"])
    eligible = truth(row["eligible"])
    if (eligible and inventory < 1) or (action != "pass" and (not eligible or inventory < 1)):
        raise ValueError("Inventory is incompatible with an observed review or eligibility.")
    if action != "pass":
        flips = MASK if action == "overturned" else 0
    elif row["edge_inches"] in (None, "", "NA", "NaN", "nan"):
        flips = None
    else:
        edge = float(row["edge_inches"])
        if not math.isfinite(edge):
            raise ValueError("Non-finite tracked location.")
        tracked = row.get("tracked_call")
        if tracked and tracked not in ("ball", "strike"):
            raise ValueError("Unexpected tracked call.")
        flips = geometry_bits(initial, edge, tracked)
    return Take(row, int(row["at_bat_number"]), int(row["pitch_number"]),
                potential(int(row["outs"]), int(row["base_mask"]), int(row["balls"]), int(row["strikes"])),
                action, eligible, inventory, flips)


def follow(anchor, later):
    """Later contains the same club's adverse calls, in pitch order, for this game."""
    detected = 0
    unknown = False
    first = None
    failed = None
    unknown_before_first = False
    for nxt in later:
        if nxt.inventory != 1:
            raise ValueError("Final challenge changed without an observed unsuccessful review.")
        if nxt.action == "confirmed":
            failed = nxt
            break
        if not nxt.eligible or nxt.amount <= anchor.amount:
            continue
        if nxt.flips is None:
            unknown = True
            if first is None:
                unknown_before_first = True
            continue
        detected |= nxt.flips
        if first is None and nxt.flips & 1:
            first = nxt
    located = int(first is not None)
    labels = {}
    for bit, name in enumerate(VARIANTS):
        matched = bool(detected & (1 << bit))
        labels[name] = 1 if matched else ("" if unknown else 0)
    if first is not None:
        end = "higher_value"
    elif unknown:
        end = "indeterminate_tracking"
    elif failed is not None:
        end = "exhausted"
    else:
        end = "regulation_end"
    terminal = first or failed
    labels.update(ending=end, target_lower=located, target_upper=int(bool(located or unknown)),
                  possible_earlier_untracked=int(unknown_before_first),
                  end_at_bat_number=terminal.pa if terminal else "",
                  end_pitch_number=terminal.pitch if terminal else "",
                  end_inning=terminal.row["inning"] if terminal else "",
                  next_value_runs=f"{first.amount/100:.2f}" if first else "",
                  next_role=("batting" if first.row["initial_call"] == "strike" else "fielding") if first else "",
                  stock_at_regulation_end=0 if failed is not None else 1)
    return labels


def entry(take):
    out = {key: take.row[key] for key in ENTRY}
    out["value_runs"] = f"{take.amount/100:.2f}"
    return out


def game_labels(raw):
    takes = sorted((decode(r) for r in raw), key=lambda t: (t.pa, t.pitch))
    if len({(t.pa, t.pitch) for t in takes}) != len(takes):
        raise ValueError("Duplicate pitch key.")
    if any(int(t.row["inning"]) not in range(1, 10) for t in takes):
        raise ValueError("Source includes extra innings outside the declared deadline.")
    clubs = sorted({t.row["adverse_team"] for t in takes})
    records = []
    case = None
    for club in clubs:
        own = [t for t in takes if t.row["adverse_team"] == club]
        for i, t in enumerate(own):
            if not t.eligible or t.inventory != 1:
                continue
            if (str(t.row["game_pk"]), t.pa, t.pitch) == CASE_ID:
                case = {"entry": entry(t), "actual_decision": t.action,
                        "observed_later_sequence": follow(t, own[i+1:]),
                        "observed_sequence_after_plate_appearance": follow(t, [p for p in own[i+1:] if p.pa > t.pa]),
                        "same_club_later_adverse_calls": len(own)-i-1,
                        "unchosen_pass_outcome": None}
            if t.action == "pass":
                records.append({**entry(t), **follow(t, own[i+1:])})
    records.sort(key=lambda r: (int(r["at_bat_number"]), int(r["pitch_number"])))
    return records, case


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(source, dest):
    if dest.exists():
        raise ValueError("Choose a new output directory.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    games = set()
    n = 0
    seen_case = None
    counts = {name: Counter() for name in ("ending", *VARIANTS, "target_lower", "target_upper")}
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "labels"
        stage.mkdir()
        target = stage / "landmarks.csv.gz"
        opener = gzip.open if source.suffix == ".gz" else open
        with opener(source, "rt", newline="", encoding="utf-8") as data, target.open("wb") as output, \
                gzip.GzipFile(fileobj=output, filename="", mode="wb", mtime=0) as compressed, \
                io.TextIOWrapper(compressed, encoding="utf-8", newline="") as text:
            writer = None
            for game, rows in groupby(csv.DictReader(data), key=lambda r: r["game_pk"]):
                if game in games:
                    raise ValueError("Source must keep each game contiguous.")
                games.add(game)
                records, case = game_labels(rows)
                if case is not None:
                    seen_case = case
                for row in records:
                    if writer is None:
                        writer = csv.DictWriter(text, fieldnames=list(row), lineterminator="\n")
                        writer.writeheader()
                    writer.writerow(row)
                    n += 1
                    for field in counts:
                        counts[field][str(row[field])] += 1
        if not n:
            raise ValueError("No eligible passed one-challenge pitches.")
        (stage / "case_landmark.json").write_text(json.dumps(seen_case, indent=2) + "\n")
        report = {"source_sha256": digest(source), "ledger_sha256": digest(target),
                  "games_in_source": len(games), "landmarks": n, "counts": counts}
        (stage / "labels.json").write_text(json.dumps(report, indent=2) + "\n")
        stage.rename(dest)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--takes", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(build(args.takes, args.output), indent=2))
