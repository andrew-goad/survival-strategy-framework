"""Episode selection, time-cutoff boundaries and framework replication."""
import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/"labs/television"
spec = importlib.util.spec_from_file_location("grey_tv_study", LAB/"build_study.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def facts():
    with (LAB/"broadcast_dates.csv").open() as source:
        return list(csv.DictReader(source))


class TelevisionStudyTests(unittest.TestCase):
    def test_time_available_and_inclusive_event_date(self):
        r = facts()
        checks = [(date(2023,9,30), 135, 0), (date(2024,3,13), 300, 0), (date(2024,3,14), 301, 1)]
        for day, days, event in checks:
            row = study.observe(r, day)[-1]
            self.assertEqual((row["days_observed"],row["premiered"]), (days,event))
        with self.assertRaises(ValueError):
            study.observe(r + [r[-1]], date(2024,3,14))

    def test_specials_same_day_parts_and_missing_numbers(self):
        eps = []
        for s in range(1, 21):
            for n in [1,2,3]:
                eps.append({"season":s, "number":n, "type":"regular",
                            "airdate":f"{2000+s}-01-{'01' if n==1 else '05'}",
                            "_links":{"show":{"href":study.SERIES}}})
            eps.append({**eps[-1], "number":None, "airdate":f"{2000+s}-07-30", "type":"special"})
        parsed = study.extract(eps)
        self.assertEqual(len(parsed), 19)
        self.assertEqual(parsed[0]["finale_episode"],3)
        self.assertEqual(parsed[0]["finale_date"],"2001-01-05")
        with self.assertRaises(ValueError):
            study.extract(eps[:1] + eps[2:])

    def test_tied_risk_set_and_censoring(self):
        data = study.observe(facts(), study.FREEZE)
        curve, s = study.estimate(data, study.QUESTION)
        ninety = next(r for r in curve if r["time"] == 133)
        self.assertEqual((ninety["at_risk"],ninety["events"]),(12,10))
        self.assertAlmostEqual(s["event_free_at_horizon"],2/19)
        self.assertEqual(curve[-1]["at_risk"],1)
        latest = study.observe(facts(), study.REVEAL)
        self.assertEqual(sum(r["premiered"] for r in latest),19)

    def test_rebuild_and_generic_adapter(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"rebuilt"
            subprocess.run([sys.executable,str(LAB/"build_study.py"),"--output",str(out)],check=True,capture_output=True)
            for p in out.iterdir():
                self.assertEqual(p.read_bytes(),(LAB/p.name).read_bytes(),msg=p.name)
            for filename,events in [("cohort.csv",18),("full_reveal.csv",19)]:
                analysis = Path(d)/(filename+"-analysis")
                subprocess.run([sys.executable,str(ROOT/"labs/your_question/run_question.py"),"--config",
                    str(LAB/"question.json"),"--data",str(LAB/filename),"--output",str(analysis)],check=True,capture_output=True)
                result=json.loads((analysis/"result.json").read_bytes())["kaplan_meier"]
                self.assertEqual((result["records"],result["events"],result["median_event_time"]),(19,events,133))


if __name__ == "__main__":
    unittest.main()
