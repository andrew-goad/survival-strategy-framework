"""Check every published starting week and the three annual score comparisons using SQLite."""
import argparse
import csv
import json
import sqlite3
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATES = """
WITH calendar AS (
    SELECT day, bp, row_number() OVER (ORDER BY day) AS n, lag(bp, 4) OVER (ORDER BY day) AS prev
    FROM mortgage
),
starts AS (
    SELECT m.*, max(t.day) AS recent
    FROM calendar AS m LEFT JOIN treasury AS t ON t.day < m.day
    GROUP BY m.day
),
timing AS (
    SELECT s.*, (SELECT max(day) FROM treasury WHERE day < s.recent) AS lagged
    FROM starts AS s
)
SELECT a.day AS origin, max(b.day) AS fourth_release, a.bp < a.prev AS mortgage_fell,
       recent.bp < (SELECT bp FROM treasury WHERE day <= date(a.day, '-29 days') ORDER BY day DESC LIMIT 1)
           AS treasury_fell,
       lagged.bp < (SELECT bp FROM treasury WHERE day <= date(a.lagged, '-28 days') ORDER BY day DESC LIMIT 1)
           AS treasury_fell_lag2,
       coalesce(min(CASE WHEN a.bp - b.bp >= 25 THEN b.n - a.n END), 4) AS releases_seen,
       max(a.bp - b.bp >= 25) AS hit
FROM timing AS a JOIN calendar AS b ON b.n BETWEEN a.n + 1 AND a.n + 4
JOIN treasury AS recent ON recent.day=a.recent JOIN treasury AS lagged ON lagged.day=a.lagged
WHERE a.prev IS NOT NULL
GROUP BY a.day HAVING count(*)=4 ORDER BY a.day
"""
SCORE = """
WITH training AS (
    SELECT * FROM cohort WHERE fourth_release < :start
),
probs AS (
    SELECT t.hit,
           (1.0 + sum(earlier.hit)) / (2 + count(*)) AS p
    FROM cohort AS t JOIN training AS earlier ON {match}
    WHERE t.origin >= :start AND t.fourth_release <= :end
    GROUP BY t.origin
)
SELECT count(*) AS starts, sum(hit) AS hits, avg((p-hit)*(p-hit)) AS error FROM probs
"""


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--mortgage", type=Path, required=True)
    args.add_argument("--treasury", type=Path, required=True)
    files = args.parse_args()
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    for table, series, start, path in (
        ("mortgage", "MORTGAGE30US", "2022-11-17", files.mortgage),
        ("treasury", "DGS10", "2022-10-01", files.treasury)
    ):
        con.execute(f"CREATE TABLE {table}(day TEXT PRIMARY KEY, bp INTEGER NOT NULL)")
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                day = row.get("observation_date") or row["DATE"]
                if start <= day <= "2026-11-25" and row[series].strip() not in ("", "."):
                    con.execute(f"INSERT INTO {table} VALUES (?,?)", (day, int(100 * Decimal(row[series]))))
    con.execute("CREATE TABLE cohort AS " + DATES)
    observed = [dict(r) for r in con.execute("SELECT * FROM cohort ORDER BY origin")]
    with (ROOT / "origins.csv").open(newline="") as f:
        expected = list(csv.DictReader(f))
    if [{k: str(v) for k, v in r.items()} for r in observed] != expected:
        raise ValueError("The SQL histories differ from the distributed starting-week records")
    pilot = json.loads((ROOT / "replay.json").read_text())["pilot"]
    for result in [*pilot["previous_tests"], pilot["later"]]:
        year = result["year"]
        period = {"start": f"{year}-01-01", "end": f"{year}-12-31"}
        for key, fields in (("base_brier", ()), ("mortgage_only_brier", ("mortgage_fell",)),
                            ("with_treasury_brier", ("mortgage_fell", "treasury_fell")),
                            ("lagged_treasury_brier", ("mortgage_fell", "treasury_fell_lag2"))):
            match = " AND ".join(f"earlier.{f}=t.{f}" for f in fields) or "1=1"
            actual = con.execute(SCORE.format(match=match), period).fetchone()
            if (actual["starts"], actual["hits"], round(actual["error"], 8)) != (
                    result["starts"], result["hits"], result[key]):
                raise ValueError(f"SQL test disagrees in {year} for {key}")
    con.close()
    print(f"SQL independently reproduced {len(observed)} dated starts, every event time and flag, and all 12 annual error scores.")


if __name__ == "__main__":
    main()
