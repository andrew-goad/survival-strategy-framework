"""Treasury quote order, missingness, cutoff and source-replay checks."""
import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/treasury"
sys.path.insert(0, str(LAB))
from build_study import episodes, read_quotes, study


def points(spreads):
    return [{"date": f"2024-01-{i:02}", "spread": spread} for i, spread in enumerate(spreads, 1)]


class TreasuryStudyTests(unittest.TestCase):
    def test_inclusive_zero_right_censor_and_left_edge(self):
        rows = episodes(points([-1, -2, 0, -1, 0, -2, -3]))
        self.assertEqual([(r["start_date"], r["elapsed_quotes"], r["ended"]) for r in rows],
                         [("2024-01-04", 1, 1), ("2024-01-06", 1, 0)])
        self.assertEqual(episodes(points([0, -1]))[0]["elapsed_quotes"], 0)

    def test_missing_quote_breaks_continuity(self):
        rows = episodes(points([1, -1, -2, None, -7, 0, -1, 2]))
        self.assertEqual([(r["elapsed_quotes"], r["end_reason"]) for r in rows],
                         [(1, "missing_paired_quote"), (1, "nonnegative")])
        for bad in ("2024-01-01,3.023,2.01", "2024-01-01,3.00,2.01\n2024-01-01,3.01,2.01"):
            with self.assertRaises(ValueError):
                read_quotes(("date,two_year_pct,ten_year_pct\n"+bad).encode())

    def test_source_and_cutoff(self):
        quotes = read_quotes((LAB/"daily_rates.csv").read_bytes())
        result, rows, earlier = study(quotes)
        self.assertEqual(result["through"], "2026-11-27")
        self.assertEqual((result["latest"]["twoYear"], result["latest"]["tenYear"], result["latest"]["spread"]), (4.69, 4.94, 25))
        self.assertEqual((len(quotes),result["summary"]["validQuotes"]), (9233,9232))
        self.assertEqual([(len(r),sum(row["ended"] for row in r)) for r in (rows,earlier)], [(25,25),(23,22)])
        self.assertEqual((result["interim"]["caseElapsed"],result["example"]["sessions"],result["example"]["calendarDays"]), (372,537,783))
        self.assertEqual(result["summary"]["medianSessions"], 5)
        self.assertEqual(result["summary"]["horizons"][-1]["atRisk"], 3)
        self.assertAlmostEqual(result["summary"]["horizons"][-1]["survival"], .12)
        self.assertEqual(max(r["last_date"] for r in earlier), "2023-12-29")

    def test_rebuild_and_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            directory=Path(t)
            out=directory/"verified"
            command=[sys.executable,str(LAB/"build_study.py"),"--output",str(out)]
            subprocess.run(command,check=True,capture_output=True)
            for name in ("question.json","question_2023.json","episodes.csv","episodes_2023.csv","reference-result.json","treasury-data.js"):
                self.assertEqual((out/name).read_bytes(),(LAB/name).read_bytes())
            corrupt=directory/"corrupt.csv"
            corrupt.write_bytes((LAB/"daily_rates.csv").read_bytes().replace(b"2026-11-27,4.69,4.94", b"2026-11-27,4.99,4.94"))
            failed=directory/"failed"
            run=subprocess.run([sys.executable,str(LAB/"build_study.py"),"--quotes",str(corrupt),"--output",str(failed)],capture_output=True)
            self.assertNotEqual(run.returncode,0)
            self.assertFalse(failed.exists())

    def test_both_workbench_presets_match_their_dated_ledgers(self):
        raw = (ROOT / "docs/showcase/field-study-inputs.js").read_text(encoding="utf-8")
        latest = json.loads(raw.removeprefix("window.SurvivalFieldStudies = ").removesuffix(";\n"))["treasury"]
        for preset, cutoff, suffix, count, event_count, elapsed, ended in (
            (latest["historical"], "2023-12-29", "_2023", 23, 22, "372", "0"),
            (latest, "2026-11-27", "", 25, 25, "537", "1"),
        ):
            with self.subTest(cutoff=cutoff):
                full_csv = (LAB / f"episodes{suffix}.csv").read_bytes()
                config = (LAB / f"question{suffix}.json").read_bytes()
                self.assertEqual(preset["source_sha256"], hashlib.sha256(full_csv).hexdigest())
                self.assertEqual(preset["config_sha256"], hashlib.sha256(config).hexdigest())
                self.assertEqual(preset["question"], json.loads(config))
                self.assertEqual(preset["as_of_date"], cutoff)
                self.assertIn(cutoff, preset["question"]["censor"])
                full = list(csv.DictReader(io.StringIO(full_csv.decode())))
                projected = list(csv.DictReader(io.StringIO(preset["csv"])))
                cols = ("episode_id", "elapsed_quotes", "ended")
                self.assertEqual([tuple(r[k] for k in cols) for r in full],
                                 [tuple(r[k] for k in cols) for r in projected])
                self.assertEqual({r["as_of_date"] for r in projected}, {cutoff})
                self.assertLessEqual(max(r["last_date"] for r in full), cutoff)
                self.assertEqual((len(projected), sum(int(r["ended"]) for r in projected)), (count, event_count))
                long_spell = next(r for r in projected if r["episode_id"] == "INV-2022-07-06")
                self.assertEqual((long_spell["elapsed_quotes"], long_spell["ended"]), (elapsed, ended))


if __name__ == "__main__":
    unittest.main()
