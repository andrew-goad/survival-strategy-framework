"""Rebuild a three-game ABS qualification sample from MLB's final game feeds."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

GAMES = (824466, 822925, 824384)
URL = "https://statsapi.mlb.com/api/v1.1/game/{}/feed/live"
HERE = Path(__file__).resolve().parent
TAKES = {"B": "ball", "*B": "ball", "C": "strike"}
OTHER_PITCHES = {"S", "F", "L", "H", "X", "D", "E", "T", "W"}
SIDES = ("away", "home")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def extract_reviews(play, pitches):
    """An ABS decision ending a plate appearance may be on its parent object."""
    found = {}

    def add(index, review):
        if review.get("reviewType") != "MJ":
            return
        require(index is not None, "ABS decision without a pitch")
        require(isinstance(review.get("isOverturned"), bool)
                and not review.get("inProgress", False), "Unresolved ABS decision")
        result = (review["challengeTeamId"], review["player"]["id"], review["isOverturned"])
        require(index not in found or found[index] == result, "Conflicting ABS decisions")
        found[index] = result

    for event in play["playEvents"]:
        add(event["index"] if event.get("isPitch") else None, event.get("reviewDetails", {}))
    add(pitches[-1]["index"] if pitches else None, play.get("reviewDetails", {}))
    return found


def geometry_call(data):
    """Diagnostic only: ball of radius 1.45 in intersects zone at supplied Gameday point."""
    loc = data.get("coordinates", {})
    values = [loc.get("pX"), loc.get("pZ"), data.get("strikeZoneTop"), data.get("strikeZoneBottom")]
    if any(value is None for value in values):
        return ""
    horizontal, height, top, bottom = values
    require(bottom < top, "Invalid zone height")
    dx = max(abs(horizontal) - 8.5 / 12, 0)
    dz = max(bottom - height, height - top, 0)
    return "strike" if math.hypot(dx, dz) <= 1.45 / 12 else "ball"


def replay(game):
    meta, live = game["gameData"], game["liveData"]
    require(meta["game"]["type"] == "R" and meta["status"]["abstractGameState"] == "Final",
            "Expected a final regular-season game")
    require(live["linescore"]["currentInning"] == 9, "Sample is restricted to nine-inning games")
    teams = {side: meta["teams"][side]["id"] for side in SIDES}
    available = dict.fromkeys(SIDES, 2)
    wins, losses, pitches_thrown = Counter(), Counter(), Counter()
    rows, pitch_ids = [], set()
    for play in live["plays"]["allPlays"]:
        pitches = [event for event in play["playEvents"] if event.get("isPitch")]
        reviews = extract_reviews(play, pitches)
        about, matchup = play["about"], play["matchup"]
        bat, field = SIDES if about["isTopInning"] else SIDES[::-1]
        pitcher = matchup["pitcher"]["id"]
        pos = meta["players"][f"ID{pitcher}"]["primaryPosition"]["code"]
        balls, strikes = 0, 0
        for event in play["playEvents"]:
            after = event.get("count", {})
            before = (balls, strikes)
            balls, strikes = after.get("balls", balls), after.get("strikes", strikes)
            if not event.get("isPitch"):
                continue
            pitch_id = event["playId"]
            require(pitch_id not in pitch_ids, "Duplicate pitch")
            pitch_ids.add(pitch_id)
            pitches_thrown[field] += 1
            code = event["details"]["call"]["code"]
            require(code in TAKES or code in OTHER_PITCHES, f"Unmapped pitch code {code!r}")
            final = TAKES.get(code, "")
            original = final
            review = reviews.get(event["index"])
            if review:
                require(final != "", "ABS decision on a non-take")
                if review[2]:
                    original = "strike" if final == "ball" else "ball"
            adverse = (bat if original == "strike" else field) if original else None
            before_inventory = dict(available)
            if review:
                require(teams[adverse] == review[0], "Challenge by wrong team")
                require(pos == "1" and available[adverse] > 0, "Challenge not permitted")
                if review[2]:
                    wins[adverse] += 1
                else:
                    available[adverse] -= 1
                    losses[adverse] += 1
            if review:
                decision = "overturned" if review[2] else "confirmed"
            elif not adverse:
                decision = "non-take"
            elif pos != "1":
                decision = "pitcher-role-uncertain"
            elif not before_inventory[adverse]:
                decision = "no-inventory"
            else:
                decision = "presumed-pass"
            data = event.get("pitchData", {})
            loc = data.get("coordinates", {})
            rows.append(dict(game=game["gamePk"], pa=about["atBatIndex"] + 1,
                             inning=about["inning"], half=about["halfInning"], pitch=event["pitchNumber"],
                             pitch_id=pitch_id, batter=matchup["batter"]["id"], pitcher=pitcher,
                             balls_before=before[0], strikes_before=before[1], final_code=code,
                             original_call=original, final_call=final, adverse_team=teams.get(adverse, ""),
                             away_before=before_inventory["away"], home_before=before_inventory["home"],
                             adverse_before=before_inventory.get(adverse, ""), decision=decision,
                             challenger=review[1] if review else "",
                             x_ft=loc.get("pX", ""), z_ft=loc.get("pZ", ""),
                             zone_top_ft=data.get("strikeZoneTop", ""), zone_bottom_ft=data.get("strikeZoneBottom", ""),
                             geometry_proxy=geometry_call(data) if final else ""))
    counts = {}
    for side, team_id in teams.items():
        box = live["boxscore"]["teams"][side]["teamStats"]["pitching"]["numberOfPitches"]
        require(pitches_thrown[side] == box, f"{side} pitch count differs from box score")
        expected = meta["absChallenges"][side]
        actual = (wins[side], losses[side], available[side])
        require(actual == (expected["usedSuccessful"], expected["usedFailed"], expected["remaining"]),
                f"{side} inventory differs from official game totals")
        counts[side] = dict(team=meta["teams"][side]["abbreviation"], team_id=team_id,
                            pitches_thrown=box, overturned=wins[side], confirmed=losses[side],
                            remaining=available[side])
    return rows, counts


def summarize(rows):
    decisions = Counter(r["decision"] for r in rows)
    with_one = [r for r in rows if r["adverse_before"] == 1 and
                r["decision"] in ("confirmed", "overturned", "presumed-pass")]
    attempts = [r for r in rows if r["decision"] in ("confirmed", "overturned")]
    mismatches = [r["pitch_id"] for r in attempts if r["geometry_proxy"] and r["geometry_proxy"] != r["final_call"]]
    return dict(pitches=len(rows), decisions=dict(sorted(decisions.items())),
                one_remaining=dict(sorted(Counter(r["decision"] for r in with_one).items())),
                called_pitches=sum(bool(r["original_call"]) for r in rows),
                proxy_reviewed=sum(bool(r["geometry_proxy"]) for r in attempts),
                proxy_disagrees_with_abs=len(mismatches), disagreeing_pitch_ids=mismatches)


def csv_gz(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    # Make gzip headers portable across Python versions and operating systems.
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as archive:
        archive.write(stream.getvalue().encode())
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="directory of original MLB game-ID JSON feeds; otherwise use HTTPS")
    parser.add_argument("--output", type=Path, required=True, help="new, empty output directory")
    args = parser.parse_args()
    if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        parser.error("--output must be new or empty")
    entries, all_rows = [], []
    for game_id in GAMES:
        if args.cache:
            raw = (args.cache / f"{game_id}.json").read_bytes()
        else:
            with urlopen(URL.format(game_id), timeout=30) as response:
                raw = response.read()
        game = json.loads(raw)
        require(game["gamePk"] == game_id, "Unexpected game ID")
        rows, teams = replay(game)
        entries.append(dict(game=game_id, date=game["gameData"]["datetime"]["officialDate"],
                            feed=URL.format(game_id), source_sha256=hashlib.sha256(raw).hexdigest(),
                            teams=teams, summary=summarize(rows)))
        all_rows.extend(rows)
    export = csv_gz(all_rows)
    payload = dict(sample="First three games in MLB's September 15, 2026 schedule listing",
                   games=entries, total=summarize(all_rows),
                   csv_sha256=hashlib.sha256(gzip.decompress(export)).hexdigest())
    args.output.mkdir(exist_ok=True, parents=True)
    (args.output / "pitches.csv.gz").write_bytes(export)
    (args.output / "qualification.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload["total"], indent=2))


if __name__ == "__main__":
    main()
