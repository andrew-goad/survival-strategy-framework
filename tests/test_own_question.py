"""End-to-end checks of the custom CSV contract and the product-limit calculation."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

LAB = Path(__file__).resolve().parents[1]/"labs"/"your_question"
sys.path.insert(0, str(LAB))
import run_question as app


class OwnQuestionTests(unittest.TestCase):
    def setUp(self):
        self.contract = app.read_contract((LAB/"question.json").read_bytes())
        self.contract.update(id_col="subject", duration_col="elapsed", event_col="happened",
                             predictors=[], horizon=4)
        self.contents = b"subject,elapsed,happened\n001,2,1\n002,2,0\n003,4,1\n004,5,0\n"

    def analyze(self, data=None):
        rows = app.read_cohort(self.contents if data is None else data, self.contract)
        return app.estimate(rows, self.contract)

    def test_tied_exits_and_inclusive_horizon(self):
        curve, result = self.analyze()
        self.assertEqual(curve[0], dict(time=2, at_risk=4, events=1, censored=1, event_free=.75))
        self.assertEqual(result["at_risk_before_horizon"], 2)
        self.assertEqual(result["event_free_at_horizon"], .375)
        self.assertEqual(result["median_event_time"], 4)
        rows = app.read_cohort(self.contents, self.contract)
        self.assertEqual(rows[0]["subject"], "001")

    def test_first_crossing_when_the_product_rounds_above_one_half(self):
        for size, tail_event, expected in [(24, 0, 12), (24, 1, 12), (25, 1, 300), (25, 0, None)]:
            with self.subTest(size=size, tail_event=tail_event):
                rows = [dict(elapsed=i + 1, happened=1) for i in range(12)]
                rows += [dict(elapsed=300 + i, happened=tail_event) for i in range(size - 12)]
                self.assertEqual(app.estimate(rows, self.contract)[1]["median_event_time"], expected)
        # The fallback must distinguish a genuine near-half from an exact half,
        # even when both convert to 0.5 in floating point.
        risk = 2**54
        self.assertFalse(app.median_crossed([dict(at_risk=risk, events=risk//2 - 1)], 0.5))
        self.assertTrue(app.median_crossed([dict(at_risk=risk, events=risk//2)], 0.5))

    def test_shared_predictor_guard_covers_copies_and_named_derivatives(self):
        import pandas as pd
        data = pd.DataFrame(dict(subject=["01", "02", "03"], elapsed=[4, 5, 9],
                                 happened=[1, 1, 0], baseline=[4.1, 4.9, 8.7]))
        for name, values in [("copy_subject", [1,2,3]), ("copy_event", [1,1,0]), ("copy_time", [4,5,9]),
                             ("elapsed_sq_sq", [8,10,12]), ("baseline_x_happened_sq", [2,3,4])]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "outcome or ID"):
                app.check_predictors(data.assign(**{name:values}), self.contract | {"predictors":[name]})
        app.check_predictors(data, self.contract | {"predictors":["baseline"]})

    def test_horizon_support_and_censored_tail(self):
        self.contract["horizon"] = 1
        self.assertEqual(self.analyze()[1]["event_probability_by_horizon"], 0)
        self.contract["horizon"] = 5
        self.assertEqual(self.analyze()[1]["event_free_at_horizon"], .375)
        self.contract["horizon"] = 6
        self.assertIsNone(self.analyze()[1]["event_free_at_horizon"])
        self.assertEqual(self.analyze()[1]["at_risk_before_horizon"], 0)
        self.contract["horizon"] = 4
        result = self.analyze(b"subject,elapsed,happened\nx,4,0\ny,9,0\n")[1]
        self.assertEqual(result["event_free_at_horizon"], 1)
        self.assertIsNone(result["median_event_time"])

    def test_reject_invalid_inputs_and_leakage(self):
        for content in (
            b"subject,elapsed,happened\nx,3,0\nx,4,1\n",
            b"subject,elapsed,happened\nx,0,0\n", b"subject,elapsed,happened\nx,nan,1\n",
            b"subject,elapsed,happened\nx,4,NA\n", b"subject,elapsed,elapsed\nx,2,1\n",
            b"subject,elapsed,happened\n,2,1\n", b"subject,elapsed,happened\nx,2,1,extra\n",
        ):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.analyze(content)
        for changes in ({"predictors":["happened"]}, {"horizon":True}, {"id_col":"elapsed"},
                        {"predictors":"subject"}, {"horizon":float("inf")}, {"entry":""}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                app.read_contract(json.dumps(self.contract | changes).encode())

    def test_ticket_deadline_changes_only_when_the_analyst_selects_one(self):
        example = LAB / "input-example"
        question = json.loads((example / "question.json").read_bytes())
        question.pop("horizon")
        prefix = json.dumps(question)[:-1]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "question.json"
            for horizon, expected in [(5, 1.0), (10, 2 / 3)]:
                with self.subTest(horizon=horizon):
                    config.write_text(json.dumps(question | {"horizon": horizon}), encoding="utf-8")
                    result = app.run(config, example / "tickets.csv", root / f"day-{horizon}")
                    self.assertAlmostEqual(result["kaplan_meier"]["event_free_at_horizon"], expected)
            for first, second in [(5, 10), (10, 5), (5, 5)]:
                with self.subTest(first=first, second=second):
                    config.write_text(prefix + f', "horizon": {first}, "horizon": {second}}}', encoding="utf-8")
                    output = root / "rejected"
                    with self.assertRaisesRegex(ValueError, "Duplicate question property 'horizon'.*Keep one"):
                        app.run(config, example / "tickets.csv", output)
                    self.assertFalse(output.exists())

    def test_launcher_forwards_the_question_error(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "question.json"
            config.write_text('{"horizon": 10, "horizon": 5}', encoding="utf-8")
            output = root / "results"
            cli = LAB.parents[1] / "tools" / "run_showcase.py"
            run = subprocess.run([sys.executable, str(cli), "--config", str(config),
                                  "--data", str(LAB / "input-example" / "tickets.csv"),
                                  "--output-directory", str(output)], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("Duplicate question property 'horizon'", run.stderr)
            self.assertNotIn("Traceback", run.stderr)
            self.assertFalse(output.exists())

    def test_question_property_names_are_checked_after_json_decoding(self):
        with self.assertRaisesRegex(ValueError, "Duplicate question property 'unit'"):
            app.read_contract(br'{"unit": "days", "u\u006eit": "hours"}')

    def test_shipped_example_output_and_preservation(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)/"my question"
            args = [sys.executable, str(LAB/"run_question.py"), "--config", str(LAB/"question.json"),
                    "--data", str(LAB/"equipment.csv"), "--output", str(output)]
            subprocess.run(args, check=True, capture_output=True)
            saved = (output/"result.json").read_bytes()
            result = json.loads(saved)["kaplan_meier"]
            self.assertEqual((result["records"], result["events"], result["censored"]), (180, 96, 84))
            self.assertEqual(result["at_risk_before_horizon"], 111)
            self.assertAlmostEqual(result["event_free_at_horizon"], .6771048950654889)
            self.assertEqual(result["median_event_time"], 47)
            with (output/"curve.csv").open() as file:
                self.assertEqual(sum(int(r["events"]) for r in csv.DictReader(file)), 96)
            self.assertIn("Estimated event-free probability", (output/"curve.svg").read_text())
            self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
            self.assertEqual((output/"result.json").read_bytes(), saved)
            bad = Path(folder)/"bad.csv"
            bad.write_text("id,time,event\n1,2,1\n")
            invalid = Path(folder)/"new location"
            with self.assertRaises(ValueError):
                app.run(LAB/"question.json", bad, invalid)
            self.assertFalse(invalid.exists())


if __name__ == "__main__":
    unittest.main()
