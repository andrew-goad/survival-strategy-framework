"""Football scoring-clock boundaries, scope and offline replay."""
import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/sports"
spec = importlib.util.spec_from_file_location("thanksgiving_study", LAB/"build_study.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


class FootballStudyTests(unittest.TestCase):
    def test_quarter_membership_at_same_elapsed_second(self):
        self.assertEqual(study.observation(1, "0:00"), (900, 1))
        self.assertEqual(study.observation(2, "15:00"), (900, 0))
        self.assertEqual(study.elapsed(2, "14:32"), 928)
        for clock in ["15:01", "-1:00", "2:60", ""]:
            with self.assertRaises(ValueError):
                study.elapsed(1, clock)

    def test_tied_events_drop_together_and_curve_stops_at_cutoff(self):
        self.assertEqual(study.plot_series([60, 60, 901, 901], 900),
                         [[0, 1.0], [1.0, .5], [15.0, .5]])

    def test_scope_and_score_inconsistency(self):
        with (LAB/"game_facts.csv").open() as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(study.checked_facts(rows)), 35)
        inclusion = next(r for r in rows if r["game_id"] == "400791509")
        self.assertEqual(inclusion["score_type"], "Interception Return Touchdown")
        with self.assertRaises(ValueError):
            study.checked_facts(rows[:-1])
        with self.assertRaises(ValueError):
            study.checked_facts([{**rows[0], "date": "2015-11-27"}, *rows[1:]])
        with self.assertRaises(ValueError):
            study.checked_facts([{**rows[0], "first_period": 2}, *rows[1:]])

    def test_offline_rebuild_and_framework_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)/"rebuild"
            subprocess.run([sys.executable, str(LAB/"build_study.py"), "--output", str(output)],
                           check=True, capture_output=True)
            for p in output.iterdir():
                self.assertEqual(p.read_bytes(), (LAB/p.name).read_bytes(), msg=p.name)
            adapter = ROOT/"labs/your_question/run_question.py"
            dest = Path(temp)/"analysis"
            subprocess.run([sys.executable, str(adapter), "--config", str(LAB/"question.json"),
                            "--data", str(LAB/"cohort.csv"), "--output", str(dest)], check=True, capture_output=True)
            with (dest/"result.json").open() as receipt:
                result = json.load(receipt)["kaplan_meier"]
            self.assertEqual(result["median_event_time"], 334)
            self.assertAlmostEqual(result["event_free_at_horizon"], 4/35)
            self.assertEqual(result["at_risk_before_horizon"], 4)


if __name__ == "__main__":
    unittest.main()
