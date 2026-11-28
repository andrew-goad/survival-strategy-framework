"""Regressions for Senate clock origins, terminal outcomes and historical replay."""
import csv
from datetime import date
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs" / "politics"
RUNNER = ROOT / "labs" / "your_question" / "run_question.py"
sys.path.insert(0, str(LAB))
spec = importlib.util.spec_from_file_location("senate_nomination_build", LAB / "build.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


class SenateStudy(unittest.TestCase):
    def test_files_reproduce_and_runner_accepts_both_snapshots(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            builder.build(home)
            for name in ("cohort.csv", "cohort-2020-10-15.csv", "question.json", "exhibit.json"):
                self.assertEqual((home / name).read_bytes(), (LAB / name).read_bytes())
            for name, total, uncensored, probability, median in [
                    ("cohort.csv", 20, 20, .65, 66), ("cohort-2020-10-15.csv", 19, 18, 13/18, 69)]:
                out = home / (name + "-run")
                subprocess.run([sys.executable, str(RUNNER), "--config", str(home / "question.json"),
                                "--data", str(home / name), "--output", str(out)], check=True, capture_output=True)
                record = json.loads((out / "result.json").read_text(encoding="utf-8"))["kaplan_meier"]
                self.assertEqual((record["records"], record["events"], record["median_event_time"]),
                                 (total, uncensored, median))
                self.assertAlmostEqual(record["event_free_at_horizon"], probability)

    def test_distinct_submissions_and_terminal_outcomes(self):
        cohort = {r["nomination_id"]: r for r in read_csv(LAB / "cohort.csv")}
        self.assertEqual(len(cohort), 20)
        for identifier, days, state in [
                ("PN786-109", 39, "withdrawn"), ("PN801-109", 23, "confirmed"),
                ("PN978-109", 21, "withdrawn"), ("PN487-100", 108, "rejected"),
                ("PN1258-114", 293, "returned")]:
            row = cohort[identifier]
            self.assertEqual((row["days_pending"], row["disposed"], row["status_as_of"]),
                             (str(days), "1", state))
        rows = builder.cohort_as_of(read_csv(LAB / "nominations.csv"), builder.LAST)
        self.assertEqual(builder.day_60(rows), {"confirmed": 5, "another_disposition": 2, "pending": 13})

    def test_as_of_only_observes_what_has_happened(self):
        source = read_csv(LAB / "nominations.csv")
        def by_id(cutoff):
            return {r["nomination_id"]: r for r in builder.cohort_as_of(source, cutoff)}
        replay = by_id(builder.EARLIER)
        self.assertNotIn("PN1783-117", replay)
        self.assertEqual(replay["PN2252-116"], {"nomination_id": "PN2252-116", "days_pending": 16,
                                              "disposed": 0, "status_as_of": "pending"})
        self.assertEqual(by_id(date(2020, 10, 26))["PN2252-116"]["disposed"], 1)
        self.assertEqual(by_id(date(2020, 10, 25))["PN2252-116"]["disposed"], 0)
        with self.assertRaisesRegex(ValueError, "Incomplete 60-day"):
            builder.day_60(replay.values())


if __name__ == "__main__":
    unittest.main()
