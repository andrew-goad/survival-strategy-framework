"""Check the fictional pilot cohort and its evidence cutoffs against sourced episode facts."""
from copy import deepcopy
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs" / "dexter"
RUNNER = ROOT / "labs" / "your_question" / "run_question.py"
spec = importlib.util.spec_from_file_location("dexter_cohort_builder", LAB / "build.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def rows(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


class OriginalSeriesCohort(unittest.TestCase):
    def test_full_and_earlier_receipts_and_tied_exits(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            builder.build(folder)
            for name in ("question.json", "cohort.csv", "cohort-episode-95.csv", "exhibit.json"):
                self.assertEqual((folder / name).read_bytes(), (LAB / name).read_bytes())
            for name, t, count, censored, fraction in [
                    ("cohort.csv", 96, 4, 2, 2/6), ("cohort-episode-95.csv", 95, 3, 3, 3/6)]:
                dest = folder / ("out" + str(t))
                subprocess.run([sys.executable, str(RUNNER), "--config", str(folder / "question.json"),
                                "--data", str(folder / name), "--output", str(dest)], check=True, capture_output=True)
                summary = json.loads((dest / "result.json").read_text())["kaplan_meier"]
                self.assertEqual((summary["records"], summary["events"], summary["censored"],
                                  summary["median_event_time"]), (6, count, censored, 84))
                last = rows(dest / "curve.csv")[-1]
                self.assertEqual((float(last["time"]), int(last["at_risk"])), (t, 3))
                self.assertAlmostEqual(float(last["event_free"]), fraction)
                self.assertAlmostEqual(summary["event_free_at_horizon"], 4/6)

    def test_episode_outcomes_exclusions_and_midpoint_denominators(self):
        final = {r["character_id"]: (int(r["episodes_observed"]), int(r["death_confirmed"]))
                 for r in rows(LAB / "cohort.csv")}
        self.assertEqual(final, {"DX01": (96, 0), "DX02": (48, 1), "DX03": (96, 1),
                                 "DX04": (24, 1), "DX05": (84, 1), "DX06": (96, 0)})
        eligible = len(final)
        events = [t for t, e in final.values() if e]
        early = sum(t <= 48 for t in events)
        self.assertEqual((early, len(events), eligible), (2, 4, 6))
        replay = {r["character_id"]: (int(r["episodes_observed"]), int(r["death_confirmed"]))
                  for r in rows(LAB / "cohort-episode-95.csv")}
        self.assertEqual({k for k in final if final[k] != replay[k]}, {"DX01", "DX03", "DX06"})
        self.assertTrue(all(replay[k] == (95, 0) for k in ("DX01", "DX03", "DX06")))

    def test_missing_observation_is_rejected(self):
        source = rows(LAB / "roster.csv")
        references = json.loads((LAB / "sources.json").read_text())
        for col, value, msg in [("episode95_source", "", "episode 95 observation"),
                                ("final_source", "missing", "documentary evidence"),
                                ("episode", "11", "finale censor")]:
            missing = deepcopy(source)
            missing[0][col] = value
            with self.assertRaisesRegex(ValueError, msg):
                builder.build_cohort(missing, references, 95)
        with self.assertRaisesRegex(ValueError, "Documented"):
            builder.build_cohort(source, references, 85)


if __name__ == "__main__":
    unittest.main()
