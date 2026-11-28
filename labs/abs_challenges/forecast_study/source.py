"""Build and audit a regulation-only MLB ABS study from final Gameday and Statcast records."""
import argparse
import concurrent.futures
import csv
from collections import Counter, defaultdict
import gzip
import hashlib
import http.client
import io
import json
import math
from pathlib import Path
import re
import sqlite3
import threading
from time import sleep
from urllib.parse import urlparse
from urllib.request import getproxies, proxy_bypass, urlopen

SEASON = 2026
HOST = "statsapi.mlb.com"
SCHEDULE = ("https://statsapi.mlb.com/api/v1/schedule?sportId=1&season=2026&gameTypes=R"
            "&fields=dates,date,games,gamePk,gameType,status,abstractGameState")
PROJECTION = ("gamePk,gameData,game,pk,type,datetime,officialDate,teams,away,home,id,abbreviation,absChallenges,"
              "hasChallenges,usedSuccessful,usedFailed,remaining,status,abstractGameState,players,primaryPosition,code,"
              "liveData,plays,allPlays,about,inning,halfInning,atBatIndex,matchup,pitcher,batter,playEvents,index,"
              "isPitch,pitchNumber,playId,details,call,eventType,description,reviewDetails,reviewType,isOverturned,"
              "challengeTeamId,player,inProgress,linescore,currentInning,count,balls,strikes,boxscore,teamStats,pitching,numberOfPitches")
GAME = "https://" + HOST + "/api/v1.1/game/{}/feed/live?fields=" + PROJECTION
STATCAST = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/mlb_statcast/mlb_statcast_2026.csv.gz"
STATCAST_SHA = "aca948e85c7daa0759d0b2e119fd913dd2cc89e8b78323a4727a252cabbf702a"
OFF_VENUES = {823669, 823745, 825093, 825094}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def get_schedule(cache):
    file = cache / "schedule.json"
    if not file.exists():
        with urlopen(SCHEDULE, timeout=30) as response:
            data = response.read()
        require("dates" in json.loads(data), "Invalid MLB schedule")
        file.write_bytes(data)
    return sorted({game["gamePk"] for day in json.loads(file.read_bytes())["dates"]
                   for game in day["games"] if game["gameType"] == "R" and game["status"]["abstractGameState"] == "Final"})


def fetch_feeds(cache, game_ids, workers):
    """Bound parallel traffic and reuse connections to MLB; store the exact projected responses."""
    local = threading.local()
    proxy = getproxies().get("https") if not proxy_bypass(HOST) else None

    def connection():
        if proxy:
            proxy_config = urlparse(proxy)
            if proxy_config.scheme != "http" or proxy_config.username:
                return None  # urllib handles other system proxy configurations.
            con = http.client.HTTPSConnection(proxy_config.hostname, proxy_config.port or 80, timeout=35)
            con.set_tunnel(HOST, 443)
            return con
        return http.client.HTTPSConnection(HOST, timeout=35)

    def fetch(game):
        file = cache / f"{game}.json.gz"
        if file.exists():
            return
        url = GAME.format(game)
        for attempt in range(4):
            try:
                if not getattr(local, "con", None):
                    local.con = connection()
                if local.con:
                    local.con.request("GET", url.split(HOST, 1)[1])
                    response = local.con.getresponse()
                    raw = response.read()
                    require(response.status == 200, f"MLB returned {response.status} for {game}")
                else:
                    with urlopen(url, timeout=35) as response:
                        raw = response.read()
                require(json.loads(raw)["gamePk"] == game, "Wrong game")
                temp = file.with_suffix(".tmp")
                temp.write_bytes(gzip.compress(raw, compresslevel=5, mtime=0))
                temp.replace(file)
                return
            except (OSError, ValueError, http.client.HTTPException):
                if getattr(local, "con", None):
                    local.con.close()
                    local.con = None
                if attempt == 3:
                    raise
                sleep(2 ** attempt)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in pool.map(fetch, game_ids):
            pass


STAT_FIELDS = ("game_pk", "at_bat_number", "pitch_number", "batter", "pitcher", "fielder_2", "inning",
               "inning_topbot", "balls", "strikes", "outs_when_up", "on_1b", "on_2b", "on_3b", "away_score",
               "home_score", "description", "plate_x", "plate_z", "sz_bot", "sz_top", "stand", "p_throws",
               "pitch_type", "release_speed", "game_date")


def index_statcast(path, cache):
    """Use an on-disk index so one game at a time fits easily in memory."""
    require(sha(path) == STATCAST_SHA, "Statcast season archive digest differs from pinned version")
    db = cache / f"{STATCAST_SHA[:12]}-v1.sqlite"
    if db.exists():
        return db
    temp = db.with_suffix(".building")
    if temp.exists():
        temp.unlink()
    with sqlite3.connect(temp) as con, gzip.open(path, "rt", encoding="utf-8-sig", newline="") as file:
        con.execute("PRAGMA journal_mode=OFF")
        con.execute("PRAGMA synchronous=OFF")
        con.execute("CREATE TABLE pitches (" + ",".join(f"{k} TEXT" for k in STAT_FIELDS) + ")")
        reader = csv.reader(file)
        header = next(reader)
        phase = header.index("game_type")
        indexes = [header.index(k) for k in STAT_FIELDS]
        query = "INSERT INTO pitches VALUES (" + ",".join("?" for _ in STAT_FIELDS) + ")"
        con.executemany(query, ([r[i] for i in indexes] for r in reader if r[phase] == "R"))
        con.execute("CREATE INDEX game_idx ON pitches(game_pk)")
    temp.replace(db)
    return db


# P is a taken pitchout. Automatic balls/strikes, hit batters and swings are outside the risk set.
TAKES = {"B": "ball", "*B": "ball", "P": "ball", "I": "ball", "C": "strike"}
SC_TAKES = {"ball": "ball", "blocked_ball": "ball", "pitchout": "ball", "intent_ball": "ball", "called_strike": "strike"}
DATED_SCHEDULE = SCHEDULE.replace("gameType,status", "gameType,gameDate,resumeDate,resumeGameDate,resumedFrom,resumedFromDate,status")
FIELDS = ("game_date", "game_pk", "at_bat_number", "pitch_number", "pitch_id", "inning", "half", "away_team",
          "home_team", "batting_team", "fielding_team", "adverse_team", "away_inventory", "home_inventory",
          "adverse_inventory", "balls", "strikes", "outs", "base_mask", "away_score", "home_score", "initial_call",
          "final_call", "decision", "eligible", "eligible_reason", "tracked_call", "edge_inches", "challenger_id",
          "batter_id", "pitcher_id", "catcher_id", "stand", "p_throws", "pitch_type", "release_speed")


def suspended_games(cache):
    path = cache / "dated-schedule.json"
    if not path.exists():
        with urlopen(DATED_SCHEDULE, timeout=30) as result:
            data = result.read()
        require("dates" in json.loads(data), "Missing dated schedule")
        path.write_bytes(data)
    return {game["gamePk"] for day in json.loads(path.read_bytes())["dates"] for game in day["games"]
            if game.get("resumeDate") or game.get("resumedFromDate")}


def lookup_reviews(play, pitched):
    result = {}
    items = [(e["index"] if e.get("isPitch") else None, e.get("reviewDetails", {})) for e in play["playEvents"]]
    items.append((pitched[-1]["index"] if pitched else None, play.get("reviewDetails", {})))
    for index, review in items:
        if review.get("reviewType") != "MJ":
            continue
        require(index is not None and not review.get("inProgress")
                and isinstance(review.get("isOverturned"), bool), "Unresolved ABS review")
        outcome = (review["challengeTeamId"], review.get("player", {}).get("id", ""), review["isOverturned"])
        require(index not in result or result[index] == outcome, "Conflicting terminal/pitch reviews")
        result[index] = outcome
    return result


def proxy_call(row):
    if not all(row[k] for k in ("plate_x", "plate_z", "sz_top", "sz_bot")):
        return "", ""
    x, z, top, bottom = (float(row[k]) for k in ("plate_x", "plate_z", "sz_top", "sz_bot"))
    require(all(math.isfinite(v) for v in (x, z, top, bottom)) and bottom < top, "Invalid Statcast location")
    edge = math.hypot(max(abs(x) * 12 - 8.5, 0), 12 * max(bottom - z, z - top, 0)) - 1.45
    return ("ball" if edge > 0 else "strike"), round(edge, 5)


def replay(game, stats):
    meta, live = game["gameData"], game["liveData"]
    pk, date = game["gamePk"], meta["datetime"]["officialDate"]
    require(meta["game"]["type"] == "R" and meta["status"]["abstractGameState"] == "Final", "Game not final/regular season")
    official = meta.get("absChallenges", {})
    require(all(side in official for side in ("away", "home")), "No official ABS counters")
    teams = {s: meta["teams"][s]["id"] for s in ("away", "home")}
    standings = dict.fromkeys(teams, 2)
    won, lost, thrown = Counter(), Counter(), Counter()
    empty_tracking, geometry_wrong, tracked_reviews = 0, 0, 0
    by_pa = defaultdict(list)
    sc_takes_expected = 0
    for sc in stats:
        if int(sc["inning"]) > 9 or sc["description"] in ("automatic_ball", "automatic_strike"):
            continue
        by_pa[int(sc["at_bat_number"])].append(sc)
        sc_takes_expected += int(sc["description"] in SC_TAKES)
    seen = set()
    rows = []
    renumbered = sub_at_bats = 0
    last_inning = 0
    for play in live["plays"]["allPlays"]:
        about = play["about"]
        inning, half = about["inning"], about["halfInning"]
        if inning != last_inning and inning > 9:
            standings = {side: max(1, count) for side, count in standings.items()}
        last_inning = inning
        offense, defense = ("away", "home") if half == "top" else ("home", "away")
        pitched = [e for e in play["playEvents"] if e.get("isPitch")]
        reviews = lookup_reviews(play, pitched)
        counts = (0, 0)
        pa = about["atBatIndex"] + 1
        source_pa = sorted(by_pa.pop(pa, []), key=lambda r: int(r["pitch_number"]))
        if inning <= 9:
            require(len(pitched) == len(source_pa), "Physical pitch counts differ inside plate appearance")
            numbers = {int(r["pitch_number"]) for r in source_pa}
            require(len(numbers) == len(source_pa), "Duplicate Statcast physical-pitch key")
        crosswalk = {e["index"]: r for e, r in zip(pitched, source_pa)}
        terminal = {role: play["matchup"][role]["id"] for role in ("batter", "pitcher")}
        active = {role: int(source_pa[0][role]) for role in terminal} if source_pa else terminal.copy()
        observed_switch = False
        for event in play["playEvents"]:
            details = event["details"]
            if not event.get("isPitch"):
                kind = details.get("eventType", "")
                if kind == "pitching_substitution":
                    active["pitcher"] = event["player"]["id"]
                    observed_switch = True
                if kind == "offensive_substitution" and "pinch-hitter" in details.get("description", "").lower():
                    active["batter"] = event["player"]["id"]
                    observed_switch = True
            desc = details.get("description", "")
            if not event.get("isPitch") and re.search(r"\bABS\b|automated ball.?strike", desc, flags=re.I):
                # Without a guaranteed exact outage interval, an explicit system advisory disqualifies the entire game.
                if re.search(r"unavailab|malfunction|technical|restor|inoper|disabl|outage|is down|resume|suspend", desc, flags=re.I):
                    raise ValueError("Explicit technical availability advisory")
            before = counts
            after = event.get("count", {})
            counts = (after.get("balls", counts[0]), after.get("strikes", counts[1]))
            if not event.get("isPitch"):
                continue
            thrown[defense] += 1
            code = details.get("call", {}).get("code")
            final = TAKES.get(code)
            review = reviews.get(event["index"])
            require(not review or final, "Reviewed event has no ball/strike call")
            if inning <= 9:
                sc = crosswalk[event["index"]]
                require(SC_TAKES.get(sc["description"]) == final, "Statcast and Gameday final calls differ")
                require(all(int(sc[role]) == active[role] for role in terminal),
                        "Substitution or participant timeline differs")
                renumbered += int(int(sc["pitch_number"]) != event["pitchNumber"])
            if not final:
                continue
            initial = ("strike" if final == "ball" else "ball") if review and review[2] else final
            side = offense if initial == "strike" else defense
            pre = dict(standings)
            if review:
                require(review[0] == teams[side], "Challenging club conflicts with original call")
                require(pre[side] >= 1, "Challenge with empty inventory")
                if review[2]:
                    won[side] += 1
                else:
                    lost[side] += 1
                    standings[side] -= 1
            if inning > 9:
                continue
            key = pa, event["pitchNumber"]
            require(key not in seen, "Duplicate Gameday take")
            seen.add(key)
            require((int(sc["inning"]), sc["inning_topbot"].lower()[:3]) == (inning, half[:3])
                    and sc["game_date"] == date, "Inning or date differs")
            require((int(sc["balls"]), int(sc["strikes"])) == before, "Pre-pitch count differs")
            pitcher = meta["players"].get("ID" + sc["pitcher"], {}).get("primaryPosition", {}).get("code")
            require(bool(pitcher), "Unknown pitcher roster role")
            allowed_role = pitcher in ("1", "Y")
            require(not review or allowed_role, "Challenge with ambiguous pitcher role")
            eligible = allowed_role and pre[side] > 0
            reason = "reviewed" if review else "presumed" if eligible else "position-player" if not allowed_role else "no-inventory"
            tracked, edge = proxy_call(sc)
            empty_tracking += int(not tracked)
            if review and tracked:
                tracked_reviews += 1
                geometry_wrong += int(tracked != final)
            bases = sum(mask for k, mask in (("on_1b", 1), ("on_2b", 2), ("on_3b", 4)) if sc[k])
            row = (date, pk, *key, event.get("playId", ""), inning, half, teams["away"], teams["home"],
                   teams[offense], teams[defense], teams[side], pre["away"], pre["home"], pre[side],
                   *before, int(sc["outs_when_up"]), bases, int(sc["away_score"]), int(sc["home_score"]),
                   initial, final, "overturned" if review and review[2] else "confirmed" if review else "pass",
                   int(eligible), reason, tracked, edge, review[1] if review else "",
                   sc["batter"], sc["pitcher"], sc["fielder_2"], sc["stand"], sc["p_throws"], sc["pitch_type"], sc["release_speed"])
            require(len(row) == len(FIELDS), "Ledger schema mismatch")
            rows.append(row)
        if inning <= 9 and pitched:
            require(active == terminal, "Terminal plate-appearance participant differs")
            sub_at_bats += int(observed_switch and any(int(source_pa[0][r]) != terminal[r] for r in terminal))
    require(not by_pa and len(seen) == sc_takes_expected, "Unmatched Statcast physical pitch or take")
    extra_stock_difference = 0
    for side in teams:
        expected = official[side]
        require((won[side], lost[side]) == (expected["usedSuccessful"], expected["usedFailed"]),
                "Reviews do not balance to final team win/loss counters")
        stock_diff = standings[side] - expected["remaining"]
        # The regular-season feed can omit one unused extra-inning renewal from its final display.
        # Both lifetime win/loss counters and every actual debit must still balance.
        require(stock_diff == 0 or (last_inning > 9 and stock_diff == 1),
                "End inventory differs outside unused extra-inning renewal")
        extra_stock_difference += stock_diff
        require(thrown[side] == live["boxscore"]["teams"][side]["teamStats"]["pitching"]["numberOfPitches"],
                "Pitches thrown differ from final box score")
    require(rows, "Empty regulation ledger")
    return rows, dict(regular_takes=len(rows), reviews_all_innings=sum(won.values()) + sum(lost.values()),
                      tracked_regulation_reviews=tracked_reviews, geometry_disagreements=geometry_wrong,
                      missing_tracking=empty_tracking, last_inning=last_inning,
                      renumbered_physical_pitches=renumbered, mid_pa_substitutions=sub_at_bats,
                      extra_final_stock_difference=extra_stock_difference)


def build(args, ids):
    require(args.output and (not args.output.exists() or not any(args.output.iterdir())), "Output must be new or empty")
    args.output.mkdir(exist_ok=True, parents=True)
    db = index_statcast(args.statcast, args.cache)
    suspended = suspended_games(args.cache)
    receipts = []
    excluded = Counter()
    data = []
    with sqlite3.connect(db) as con:
        con.row_factory = sqlite3.Row
        for pk in ids:
            path = args.cache / f"{pk}.json.gz"
            with gzip.open(path, "rb") as handle:
                raw = handle.read()
            g = json.loads(raw)
            meta = g["gameData"]
            date = meta["datetime"]["officialDate"]
            record = {"game_pk": pk, "game_date": date, "away_team": meta["teams"]["away"]["id"],
                      "home_team": meta["teams"]["home"]["id"], "source_sha256": hashlib.sha256(raw).hexdigest()}
            try:
                require(pk not in OFF_VENUES, "No ABS at non-equipped venue")
                require(pk not in suspended, "Resumed on later date")
                stats = con.execute("SELECT * FROM pitches WHERE game_pk = ?", (str(pk),))
                rows, counters = replay(g, stats)
                record.update(counters)
                record["disposition"] = "included"
                data.append((date, pk, rows))
            except ValueError as err:
                record["disposition"] = str(err)
                excluded[str(err)] += 1
            receipts.append(record)
    total = sum(len(rows) for _, _, rows in data)
    with (args.output / "takes.csv.gz").open("wb") as binary:
        with gzip.GzipFile(fileobj=binary, filename="", mode="wb", mtime=0) as packed:
            with io.TextIOWrapper(packed, encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow(FIELDS)
                for _, _, rows in sorted(data):
                    writer.writerows(rows)
    receipt_fields = ("game_date", "game_pk", "away_team", "home_team", "disposition", "regular_takes",
                      "reviews_all_innings", "tracked_regulation_reviews", "geometry_disagreements",
                      "missing_tracking", "last_inning", "renumbered_physical_pitches", "mid_pa_substitutions",
                      "extra_final_stock_difference", "source_sha256")
    with (args.output / "game-audit.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, receipt_fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(receipts, key=lambda r: (r["game_date"], r["game_pk"])))
    summary = dict(games=len(ids), included_games=len(data), excludes=excluded, regulation_takes=total,
                   statcast_source=STATCAST, statcast_sha256=STATCAST_SHA, game_source=GAME,
                   ledger_sha256=sha(args.output / "takes.csv.gz"), game_audit_sha256=sha(args.output/"game-audit.csv"))
    (args.output / "source-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


def stage():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--statcast", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=6)
    parser.add_argument("--mode", choices=("download", "index", "build"), required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    ids = get_schedule(args.cache)
    if args.mode == "download":
        fetch_feeds(args.cache, ids, args.workers)
        print(f"{len(ids)} final MLB game feeds cached")
    elif args.mode == "index":
        print(index_statcast(args.statcast, args.cache))
    else:
        build(args, ids)


if __name__ == "__main__":
    stage()
