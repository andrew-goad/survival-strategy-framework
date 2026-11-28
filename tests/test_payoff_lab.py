"""Regression tests for the frozen MSBF payoff exhibit. Run with unittest discovery."""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs" / "msbf"
SPEC = importlib.util.spec_from_file_location("payoff_lab", LAB / "payoff_lab.py")
lab = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lab)


class PayoffLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = lab.build(LAB / "data")

    def test_large_funding_denominators(self):
        self.assertEqual(self.result["selection"]["large"], {
            "baseline": {"funded": 3337, "open": 176}, "stress": {"funded": 1005, "open": 43},
            "paired": {"funded": 1005, "baselineOpen": 36, "stressOpen": 43}})

    def test_local_five_term_matching_and_timing(self):
        self.assertEqual(self.result["selection"]["local"],
                         dict(applications=750, baselineFunded=115, stressFunded=35, paired=35, matchingTerms=34))
        matched = self.result["groups"]["matchingTerms"]
        self.assertEqual(sum(m["matchingTerms"] for m in self.result["merchants"]), matched["n"])
        for side, counts, rmst in (("baseline", [11, 25, 32, 34], 47.352941),
                                   ("stress", [11, 25, 31, 33], 48.088235)):
            metrics = matched[side]
            self.assertEqual([metrics["curve"][d]["payoffs"] for d in (30, 60, 90, 120)], counts)
            self.assertEqual(metrics["medianDay"], 47)
            self.assertAlmostEqual(metrics["restrictedMeanDays"], rmst, places=5)
        full = self.result["groups"]["jointlyFunded"]
        self.assertEqual((full["baseline"]["paid"], full["stress"]["paid"]), (35, 34))

    def test_two_traces_and_merchant_timelines(self):
        merchants = {m["id"]: m for m in self.result["merchants"]}
        for merchant, baseline, stress, balance in (("M000462", 111, None, 3743.44), ("M000499", 63, 62, 0)):
            row = merchants[merchant]
            self.assertTrue(row["matchingTerms"])
            self.assertEqual((row["baseline"]["payoffDay"], row["stress"]["payoffDay"],
                              row["stress"]["balance120"]), (baseline, stress, balance))
            trace = self.result["traces"][merchant]
            self.assertEqual([r["day"] for r in trace], list(range(121)))
            for side in lab.SIDES:
                self.assertEqual(next((r["day"] for r in trace if r[f"{side}Balance"] == 0), None),
                                 row[side]["payoffDay"])
        self.assertEqual(set(self.result["traces"]), {"M000462", "M000499"})
        self.assertEqual(len(merchants), 35)

    def test_curve_arithmetic_and_last_day_censoring(self):
        # A payoff at final-day close is observed; an open account is censored after that close.
        for days, median, opens in (([None, None, None], None, 3), ([1, 2, None, None], 2, 2)):
            result = lab.summarize_payoffs(days, cutoff=2)
            self.assertEqual((result["medianDay"], result["open"]), (median, opens))
        curve = lab.summarize_payoffs([1, 2, None], cutoff=2)["curve"]
        self.assertEqual([r["atRisk"] for r in curve], [3, 3, 2])
        self.assertEqual([r["paidFraction"] for r in curve], [0, 1/3, 2/3])
        with self.assertRaises(ValueError):
            lab.summarize_payoffs([0, 121])
        for group in self.result["groups"].values():
            for side in lab.SIDES:
                observations = group[side]["curve"]
                self.assertEqual(len(observations), 121)
                for prior, day in zip(observations, observations[1:]):
                    self.assertLessEqual(prior["payoffs"], day["payoffs"])
                    self.assertEqual(day["atRisk"], group["n"] - prior["payoffs"])
                    self.assertEqual(day["paidFraction"], day["payoffs"] / group["n"])
                self.assertAlmostEqual(sum(1 - row["paidFraction"] for row in observations[:-1]),
                                       group[side]["restrictedMeanDays"], places=10)

    def test_rebuilt_files_match_reference(self):
        result, javascript = lab.serialize(self.result)
        self.assertEqual((LAB / "reference-result.json").read_bytes(), result)
        self.assertEqual((ROOT / "docs/showcase/msbf-data.js").read_bytes(), javascript)
        self.assertEqual(json.loads(javascript.decode().removeprefix("window.MSBF_PAYOFF=").removesuffix(";\n")),
                         json.loads(result))
        # Integrity proof is portable and independent of running Python version.
        receipt = json.loads((LAB / "reference-receipt.json").read_text())
        self.assertEqual(receipt["resultSha256"], hashlib.sha256(result).hexdigest())
        self.assertEqual(receipt["browserSha256"], hashlib.sha256(javascript).hexdigest())
        self.assertEqual(receipt, json.loads((ROOT / "docs/showcase/msbf-receipt.json").read_text()))

    def test_failed_source_validation_preserves_previous_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            source = base / "data"
            output = base / "run"
            shutil.copytree(LAB / "data", source)
            output.mkdir()
            command = [sys.executable, str(LAB / "payoff_lab.py"), "--data", str(source),
                       "--output-dir", str(output)]
            subprocess.run(command, capture_output=True, check=True)
            before = {path.name: path.read_bytes() for path in output.iterdir()}
            filename = source / "jointly_funded_terms_and_payoff.csv"
            with filename.open("ab") as stream:
                stream.write(b"\n")
            attempt = subprocess.run(command, capture_output=True)
            self.assertNotEqual(attempt.returncode, 0)
            self.assertIn(b"Input SHA-256 mismatch", attempt.stderr)
            self.assertEqual(before, {path.name: path.read_bytes() for path in output.iterdir()})
            # A coordinated edit to data + its hash still fails against the pinned upstream manifest.
            manifest = source / "study_extract_sha256.json"
            hashes = json.loads(manifest.read_bytes())
            hashes[filename.name] = hashlib.sha256(filename.read_bytes()).hexdigest()
            manifest.write_text(json.dumps(hashes))
            attempt = subprocess.run(command, capture_output=True)
            self.assertNotEqual(attempt.returncode, 0)
            self.assertIn(b"Unexpected source manifest", attempt.stderr)
            self.assertEqual(before, {path.name: path.read_bytes() for path in output.iterdir()})


if __name__ == "__main__":
    unittest.main()
