"""Check the portable models at the normal CLI boundary using an independent risk-set calculation."""
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


LAB = Path(__file__).resolve().parents[1] / "labs" / "your_question"
MODELS = ("km", "cox", "aft", "forest")
sys.path.insert(0, str(LAB))


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_rows(path, rows, columns):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def invoke(config, data, dest):
    env = os.environ.copy()
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        env[key] = "1"
    return subprocess.run([sys.executable, str(LAB / "compare_models.py"), "--config", str(config),
                           "--data", str(data), "--output", str(dest)], env=env, capture_output=True,
                          text=True, check=False)


def probability(rows, time, reverse=False, before=False):
    """Evaluate KM or reverse KM, resolving tied failures ahead of same-time censoring."""
    subjects = [(float(row["duration"]), int(row["event"])) for row in rows]
    at_risk = len(subjects)
    estimate = 1.0
    for end in sorted({t for t, _ in subjects if t < time or (not before and t == time)}):
        events = sum(t == end and e == 1 for t, e in subjects)
        censors = sum(t == end and e == 0 for t, e in subjects)
        if reverse and censors:
            estimate *= 1.0 - censors / (at_risk - events)
        elif not reverse:
            estimate *= 1.0 - events / at_risk
        at_risk -= events + censors
    return estimate


def reference_scores(training, held_out, horizon, model):
    """Retain early censors in the Brier denominator; AUC compares event/control pairs."""
    losses, cases, controls = [], [], []
    for row in held_out:
        duration, event = float(row["duration"]), int(row["event"])
        s = float(row[f"event_free_{model}"])
        if event and duration <= horizon:
            w = 1 / probability(training, duration, reverse=True, before=True)
            losses.append(w * s * s)
            cases.append((s, w))
        elif duration > horizon:
            w = 1 / probability(training, horizon, reverse=True)
            losses.append(w * (1-s)**2)
            controls.append(s)
        else:
            losses.append(0.0)
    concordant = sum(w * (0.5 if s == case else float(case < s))
                     for case, w in cases for s in controls)
    auc = concordant / (sum(w for _, w in cases) * len(controls)) if cases and controls else None
    return sum(losses) / len(held_out), auc


def digest_folder(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


class PortableComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.workspace.cleanup)
        cls.folder = Path(cls.workspace.name)
        cls.output = cls.folder / "equipment"
        cls.config = json.loads((LAB / "question.json").read_text())
        cls.source = read_rows(LAB / "equipment.csv")
        run = invoke(LAB / "question.json", LAB / "equipment.csv", cls.output)
        if run.returncode:
            raise AssertionError(run.stderr or run.stdout)
        cls.predictions = read_rows(cls.output / "predictions.csv")
        cls.result = json.loads((cls.output / "result.json").read_text())

    def test_cohort_and_every_held_out_score(self):
        input_by_id = {r["device_id"]: r for r in self.source}
        ids = [r["subject_id"] for r in self.predictions]
        self.assertEqual(len(ids), 180)
        self.assertEqual(set(ids), set(input_by_id))
        folds = Counter(r["fold"] for r in self.predictions)
        self.assertEqual(sorted(folds.values()), [36]*5)
        for row in self.predictions:
            original = input_by_id[row["subject_id"]]
            self.assertEqual(float(row["duration"]), float(original["days_observed"]))
            self.assertEqual(int(row["event"]), int(original["interrupted"]))
            for model in MODELS:
                self.assertTrue(0 <= float(row[f"event_free_{model}"]) <= 1)
        for key, filename in [("input_sha256", LAB/"equipment.csv"), ("config_sha256", LAB/"question.json"),
                              ("predictions_sha256", self.output/"predictions.csv")]:
            self.assertEqual(self.result[key], hashlib.sha256(filename.read_bytes()).hexdigest())
        reported = {r["id"]: r for r in self.result["models"]}
        for model in MODELS:
            fold_scores = []
            for fold in folds:
                training = [r for r in self.predictions if r["fold"] != fold]
                test = [r for r in self.predictions if r["fold"] == fold]
                if model == "km":
                    for row in test:
                        self.assertAlmostEqual(float(row["event_free_km"]), probability(training, 30), places=10)
                        duration, event = float(row["duration"]), int(row["event"])
                        if duration > 30:
                            expected_weight = 1/probability(training, 30, reverse=True)
                        elif event:
                            expected_weight = 1/probability(training, duration, reverse=True, before=True)
                        else:
                            expected_weight = 0.0
                        self.assertAlmostEqual(float(row["ipcw_weight"]), expected_weight, places=10)
                fold_scores.append(reference_scores(training, test, 30, model))
            self.assertAlmostEqual(reported[model]["brier"], sum(t[0] for t in fold_scores)/5, places=9)
            self.assertAlmostEqual(reported[model]["dynamic_auc"], sum(t[1] for t in fold_scores)/5, places=8)

    def test_permutation_and_custom_column_names(self):
        mapping = dict(device_id="order code", days_observed="days to last observation", interrupted="closed?",
                       baseline_load="Intercept", age_at_install="age at entry (years)")
        config = dict(self.config, id_col=mapping["device_id"], event_col=mapping["interrupted"],
                      duration_col=mapping["days_observed"], predictors=[mapping[c] for c in self.config["predictors"]])
        path = self.folder / "alternative schema.csv"
        write_rows(path, [{mapping[k]: v for k, v in row.items()} for row in reversed(self.source)],
                   list(reversed(mapping.values())))
        config_path = self.folder / "alternative.json"
        config_path.write_text(json.dumps(config))
        target = self.folder / "alternative fit"
        run = invoke(config_path, path, target)
        self.assertEqual(run.returncode, 0, run.stderr)
        original = {r["subject_id"]: r for r in self.predictions}
        for row in read_rows(target / "predictions.csv"):
            prior = original[row["subject_id"]]
            self.assertEqual(row["fold"], prior["fold"])
            for model in MODELS:
                self.assertAlmostEqual(float(row[f"event_free_{model}"]), float(prior[f"event_free_{model}"]), places=8)

    def test_rejected_inputs_and_existing_results(self):
        original = digest_folder(self.output)
        self.assertTrue(original)
        self.assertNotEqual(invoke(LAB / "question.json", LAB / "equipment.csv", self.output).returncode, 0)
        for i, patch in enumerate([{"horizon": 1000}, {"predictors": []},
                                   {"predictors": ["interrupted"]}, {"predictors": ["days_observed"]},
                                   {"predictors": ["unknown"]}]):
            config = self.folder / f"invalid_{i}.json"
            config.write_text(json.dumps(dict(self.config, **patch)))
            target = self.folder / f"invalid_{i}"
            self.assertNotEqual(invoke(config, LAB / "equipment.csv", target).returncode, 0, patch)
            self.assertFalse(target.exists())
        self.assertEqual(digest_folder(self.output), original)

    def test_tied_censoring_reference(self):
        train = [{"duration": 2, "event": i} for i in [1, 1, 0, 0]] + [{"duration": 5, "event": 1}]
        test = [dict(duration=2, event=1, event_free_km=.2), dict(duration=4, event=0, event_free_km=.7),
                dict(duration=2, event=0, event_free_km=.95)]
        brier, auc = reference_scores(train, test, 3, "km")
        self.assertAlmostEqual(probability(train, 2, reverse=True), 1/3)
        self.assertAlmostEqual(brier, (.2**2 + 3*.3**2)/3)
        self.assertEqual(auc, 1)
        from compare_models import horizon_evidence, score
        import numpy as np
        from sksurv.util import Surv
        ty = Surv.from_arrays([bool(r["event"]) for r in train], [r["duration"] for r in train])
        t = np.array([r["duration"] for r in test], dtype=float)
        cases, controls, weights, _, obs = horizon_evidence(ty, t, np.array([bool(r["event"]) for r in test]), 3)
        actual = score(np.array([r["event_free_km"] for r in test]), cases, controls, weights, obs)
        np.testing.assert_allclose(weights, [1, 3, 0])
        for probability_, expected in [(.5, 1/3), (.75, .25)]:
            scored = score(np.full(3, probability_), cases, controls, weights, obs)
            self.assertAlmostEqual(scored["brier"], expected)
        self.assertAlmostEqual(actual["brier"], brier)
        self.assertEqual(actual["dynamic_auc"], auc)

    def test_predictors_copying_outcomes_and_flat_fold(self):
        from compare_models import run
        for name, transform in (
            ("cached_setting", lambda r: r["interrupted"]),
            ("snapshot_timestamp", lambda r: r["days_observed"]),
            ("interrupted_sq", lambda r: 42),
            ("unchanging_at_entry", lambda r: 7.2),
        ):
            with self.subTest(predictor=name):
                data = self.folder / (name + ".csv")
                mapped = [dict(row, **{name: transform(row)}) for row in self.source]
                write_rows(data, mapped, list(mapped[0]))
                config = self.folder / (name + ".json")
                config.write_text(json.dumps(dict(self.config, predictors=[name])))
                destination = self.folder / ("rejected-" + name)
                with self.assertRaises(ValueError):
                    run(config, data, destination)
                self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
