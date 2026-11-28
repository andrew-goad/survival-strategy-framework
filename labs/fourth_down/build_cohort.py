"""Reconstruct fourth-down decisions from nflverse's public, season-level play by play."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.request import urlopen
import shutil

import pandas as pd

YEARS = range(2015, 2026)
URL = "https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{}.csv.gz"
SOURCE_COLUMNS = ["game_id", "season", "season_type", "week", "game_date", "play_id", "order_sequence", "fixed_drive",
                  "play_deleted", "qtr", "down", "posteam", "play_type", "play_type_nfl", "quarter_seconds_remaining",
                  "score_differential", "posteam_timeouts_remaining", "defteam_timeouts_remaining", "yardline_100", "ydstogo"]
ACTION = {"field_goal": "field_goal", "punt": "punt", "pass": "go", "run": "go"}
SCRIMMAGE = {"pass", "run", "qb_spike", "qb_kneel"}
FEATURES = ["seconds", "off_timeouts", "def_timeouts", "score_margin", "yards_to_goal", "yards_to_go", "action"]
HERE = Path(__file__).resolve().parent


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def extract_game(frame, counts):
    """A different cleaned drive is necessary; a new first down within a drive cannot count."""
    q = frame.loc[(frame.qtr == 4) & (frame.play_deleted == 0)].sort_values(["order_sequence", "play_id"])
    if q.empty:
        return []
    # The final game marker may be in overtime. Overtime observations never enter the event.
    if not (frame.play_type_nfl == "END_GAME").any():
        counts["games_without_end_marker"] += 1
        return []
    if q.duplicated(["order_sequence", "play_id"]).any():
        raise ValueError(f"Duplicate event sequence in {q.game_id.iloc[0]}")
    records = list(q.itertuples(index=False))
    rows = []
    for index, p in enumerate(records):
        if p.down != 4 or pd.isna(p.score_differential) or abs(p.score_differential) > 8:
            continue
        counts["fourth_down_rows_within_eight"] += 1
        action = ACTION.get(p.play_type)
        if action is None:
            counts["excluded_" + str(p.play_type)] += 1
            continue
        source = [p.quarter_seconds_remaining, p.posteam_timeouts_remaining, p.defteam_timeouts_remaining,
                  p.score_differential, p.yardline_100, p.ydstogo, p.fixed_drive, p.posteam]
        if any(pd.isna(item) for item in source) or p.quarter_seconds_remaining <= 0:
            counts["incomplete_entry_or_zero_clock"] += 1
            continue
        # Ignore kickoff, returns, conversion plays, nullified plays and same-drive continuations.
        # A kneel or spike DOES count as a later possession's official offensive play.
        future = [r for r in records[index+1:] if r.posteam == p.posteam and r.play_type in SCRIMMAGE
                  and pd.notna(r.down) and r.fixed_drive > p.fixed_drive]
        next_snap = next(iter(future), None)
        if next_snap and (pd.isna(next_snap.quarter_seconds_remaining) or pd.isna(next_snap.yardline_100)):
            counts["incomplete_first_return_observation"] += 1
            continue
        if next_snap and next_snap.quarter_seconds_remaining > p.quarter_seconds_remaining:
            counts["increasing_clock_on_return"] += 1
            continue
        second = int(next_snap.quarter_seconds_remaining) if next_snap else -1
        rows.append({"season":int(p.season), "game_id":p.game_id, "game_date":p.game_date,
                     "game_type":p.season_type, "play_id":int(p.play_id), "team":p.posteam,
                     "drive":int(p.fixed_drive), "seconds":int(p.quarter_seconds_remaining), "action":action,
                     "off_timeouts":int(p.posteam_timeouts_remaining), "def_timeouts":int(p.defteam_timeouts_remaining),
                     "score_margin":int(p.score_differential), "yards_to_goal":int(p.yardline_100), "yards_to_go":int(p.ydstogo),
                     "return_play":int(next_snap.play_id) if next_snap else -1,
                     "return_drive":int(next_snap.fixed_drive) if next_snap else -1,
                     "return_seconds":second, "return_yards_to_goal":int(next_snap.yardline_100) if next_snap else -1,
                     "return_type":next_snap.play_type if next_snap else "", "any_return":int(next_snap is not None),
                     "minute_return":int(second >= 60)})
    return rows


def build(output, cache):
    if output.exists():
        raise ValueError("Choose a fresh output directory.")
    frozen = json.loads((HERE / "sources.json").read_bytes())
    expected = {s["season"]: s["sha256"] for s in frozen["source_seasons"]}
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"ready"
        stage.mkdir()
        manifest, all_rows = [], []
        for year in YEARS:
            url = URL.format(year)
            path=cache / f"{year}.csv.gz" if cache else Path(tmp)/f"{year}.csv.gz"
            if not cache:
                with urlopen(url,timeout=90) as source, path.open("wb") as target:
                    shutil.copyfileobj(source,target)
            actual_digest = sha(path)
            if actual_digest != expected[year]:
                raise ValueError(f"{year} raw archive differs from the frozen source receipt.")
            # NFL rows are wide. Tokenize short chunks and retain only the selected columns.
            with pd.read_csv(path, usecols=SOURCE_COLUMNS, chunksize=2500) as reader:
                frame = pd.concat(reader, ignore_index=True)
            if set(frame.season.dropna().unique())!={year}:
                raise ValueError("Unexpected season identity.")
            if not set(frame.season_type.dropna()).issubset({"REG", "POST"}):
                raise ValueError("Unexpected season type.")
            counts=Counter()
            year_rows=[]
            for _, game in frame.groupby("game_id",sort=True):
                year_rows.extend(extract_game(game,counts))
            all_rows.extend(year_rows)
            manifest.append({"season":year,"url":url,"sha256":actual_digest,"source_rows":len(frame),
                             "games_in_feed":int(frame.game_id.nunique()),"decisions":len(year_rows),"scope_counts":dict(counts)})
            if not cache:
                path.unlink()
        data=pd.DataFrame(all_rows).sort_values(["season","game_date","game_id","play_id"])
        if data.duplicated(["game_id","play_id"]).any():
            raise ValueError("Duplicate decision.")
        dest=stage/"decisions.csv"
        data.to_csv(dest,index=False,lineterminator="\n")
        if sha(dest) != frozen["decisions_sha256"]:
            raise ValueError("Reconstructed decision ledger differs from the frozen study.")
        receipt={"provider":"nflverse / nflfastR","license":"CC BY 4.0",
                 "license_url":"https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md",
                 "scope":"2015–2025 completed regular-season and postseason games; Q4 possession team tied or within eight points; positive regulation clock.",
                 "source_seasons":manifest,"decisions_sha256":sha(dest),"n":len(data)}
        (stage/"sources.json").write_text(json.dumps(receipt,indent=2)+"\n")
        stage.rename(output)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--source-dir",type=Path,help="Optional directory containing YYYY.csv.gz from the frozen URLs.")
    a=p.parse_args()
    build(a.output,a.source_dir)
