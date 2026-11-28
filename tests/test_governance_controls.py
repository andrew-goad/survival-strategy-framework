"""Controlled regressions for source eligibility, cohort selection and portable evidence."""
from dataclasses import replace
from pathlib import Path
import contextlib
import csv
import io
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import survival_strategy_framework as engine
import verify_run


class GovernanceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        cls.config = replace(engine.build_default_retention_config(cls.root), verify_reproducibility=False)
        cls.data = engine.generate_synthetic_retention_data(500, 42)
        cls.scenarios = engine.build_default_retention_scenarios()
        # A pandas row index is incidental. Distinct governed IDs may have duplicate row labels.
        independent_index = cls.data.copy()
        independent_index.index = np.zeros(len(independent_index), dtype=int)
        cls.result = engine.run_survival_strategy_framework(independent_index, cls.config, cls.scenarios)

    def test_unavailable_predictors_and_descendants(self):
        c, d = self.config, self.data.copy()
        name = c.duration_col + "_sq"
        d[name] = d[c.duration_col] ** 2
        deeper = name + "_sq"
        d[deeper] = d[name] ** 2
        for role, field in [("model_features", deeper), ("segmentation_features", c.event_col)]:
            with self.subTest(role=role):
                config = replace(c, **{role: getattr(c, role) + (field,)})
                self.assertTrue(engine.validate_survival_input(d, config, self.scenarios).has_errors)
        custom = replace(c, unavailable_at_scoring=(c.model_features[0],))
        self.assertTrue(engine.validate_survival_input(d, custom, self.scenarios).has_errors)

    def test_native_input_rejects_renamed_outcome_copies_in_fit_or_personas(self):
        c, d = self.config, self.data.copy()
        for role in ["model_features", "segmentation_features"]:
            d["renamed"] = d[c.duration_col]
            cfg = replace(c, **{role: getattr(c, role) + ("renamed",)})
            with self.subTest(role=role):
                self.assertTrue(engine.validate_survival_input(d, cfg, self.scenarios).has_errors)

    def test_missing_profiles_and_no_scenarios_fail_before_allocation(self):
        dest = self.root / "rejected"
        for config, scenarios in [(replace(self.config, profile_features=("missing",)), self.scenarios),
                                  (self.config, ())]:
            with self.assertRaises(ValueError):
                engine.run_survival_strategy_framework(self.data, replace(config, output_root=dest), scenarios)
        self.assertFalse(dest.exists())

    def test_schema_identity_and_row_invariant_folds(self):
        d, c = self.data, self.config
        other = d.sample(frac=1, random_state=7)
        fp = engine.dataframe_fingerprint
        self.assertEqual(fp(d, c.id_col), fp(other, c.id_col))
        self.assertNotEqual(fp(d, c.id_col), fp(d.rename(columns={c.model_features[0]: "renamed"}), c.id_col))
        converted = d.copy()
        converted[c.event_col] = d[c.event_col].astype(float)
        self.assertNotEqual(fp(d, c.id_col), fp(converted, c.id_col))
        _, first = engine.cross_validate_cox_model(d, c)
        _, shuffled = engine.cross_validate_cox_model(other, c)
        pd.testing.assert_frame_equal(first, shuffled)

    def test_single_predictor_tied_portfolio_obeys_capacity(self):
        c = replace(self.config, model_features=("auto_renew_flag",))
        m = engine.fit_cox_model(self.data, c)
        r = engine.score_and_stratify_population(self.data, self.result.personas, m, c)
        self.assertEqual(r.scored_data.Partial_Hazard.nunique(), 2)
        self.assertEqual(len(r.target_cohort), 125)
        ordered = r.scored_data.sort_values(["Partial_Hazard", c.id_col], ascending=[False, True])
        self.assertEqual(set(r.target_cohort[c.id_col]), set(ordered.head(125)[c.id_col]))
        r2 = engine.score_and_stratify_population(self.data, self.result.personas, m, replace(c, target_capacity=13))
        self.assertEqual(len(r2.target_cohort), 13)

    def test_rounded_domains(self):
        d, c = self.data, self.config
        def scenario(lo, hi):
            change = engine.FeatureChange("onboarding_completion", "replace", 0.7, lo, hi, 0)
            return engine.ScenarioDefinition("Bounds", "Bound test", (change,), "TECHNICAL", "UNSPECIFIED")
        impossible = scenario(.25, .75)
        self.assertTrue(engine.validate_survival_input(d, c, [impossible]).has_errors)
        with self.assertRaises(ValueError):
            engine.apply_feature_change(d, d.index, impossible.changes[0], impossible)
        valid = scenario(.25, 1.75)
        output, _ = engine.apply_feature_change(d, d.index, valid.changes[0], valid)
        self.assertTrue(output.onboarding_completion.eq(1).all())

    def test_all_expected_scenario_target_pairs(self):
        r = self.result
        names = [s.name for s in self.scenarios]
        targets = r.risk.target_cohort[self.config.id_col]
        scores = r.scenarios.target_scores
        valid = lambda s: engine.complete_target_grid(s, targets, names, self.config.id_col)
        self.assertTrue(valid(scores))
        self.assertFalse(valid(scores[scores.Scenario_Name.ne(names[-1])]))
        self.assertFalse(valid(scores.iloc[0:0]))
        self.assertFalse(valid(pd.concat([scores.iloc[1:], scores.iloc[1:2]])))

    def test_manifest_is_portable_and_checked_with_optional_trust_anchor(self):
        copy = self.root / "relocated"
        shutil.copytree(self.result.run_directory, copy)
        manifest_hash = verify_run.sha256(copy / "artifact_manifest.json")
        verified = verify_run.verify_run(copy, manifest_hash)
        self.assertEqual(verified["scenario_target_rows"], 750)
        self.assertEqual(json.loads((copy / "run_metadata.json").read_text())["generator_seed"], 42)
        # Dropping a whole scenario is invalid even if a local manifest is rebuilt.
        table = copy / "scenario_target_scores.csv"
        with table.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream); columns = reader.fieldnames
            rows = [row for row in reader if row["Scenario_Name"] != self.scenarios[-1].name]
        with table.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, columns); writer.writeheader(); writer.writerows(rows)
        with self.assertRaisesRegex(ValueError, "hash or size"):
            verify_run.verify_run(copy)
        engine.write_json(copy / "artifact_manifest.json", engine.build_manifest(copy))
        with self.assertRaisesRegex(ValueError, "supplied SHA-256"):
            verify_run.verify_run(copy, manifest_hash)
        with self.assertRaisesRegex(ValueError, "Missing"):
            verify_run.verify_run(copy)

    def test_failed_run_marker_and_existing_package_preserved(self):
        root = self.root / "broken"
        valid_manifest = self.result.run_directory / "artifact_manifest.json"
        before = verify_run.sha256(valid_manifest)
        with patch.object(engine, "fit_personas", side_effect=RuntimeError("controlled stop")):
            with self.assertRaisesRegex(RuntimeError, "controlled stop"):
                engine.run_survival_strategy_framework(self.data, replace(self.config, output_root=root), self.scenarios)
        state = json.loads(next(root.rglob("run_state.json")).read_text())
        self.assertEqual(state["state"], "FAILED")
        self.assertFalse(list(root.rglob("artifact_manifest.json")))
        self.assertEqual(verify_run.sha256(valid_manifest), before)

    def test_cli_records_generation_seed_and_returns_nonzero_for_failed_gate(self):
        root = self.root / "contrary_direction"
        scenarios = tuple(replace(x, expected_direction="ADVERSE") if x.name == "Combined Retention Strategy" else x
                          for x in self.scenarios)
        args = ["framework", "--records", "500", "--seed", "17", "--output-root", str(root)]
        with patch.object(engine, "build_default_retention_scenarios", return_value=scenarios), patch.object(sys, "argv", args):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(engine.main(), 2)
        meta = json.loads(next(root.rglob("run_metadata.json")).read_text())
        self.assertEqual(meta["generator_seed"], 17)
        self.assertEqual(meta["random_state"], 42)
        self.assertEqual(meta["acceptance_status"], "FAIL")
        with self.assertRaisesRegex(ValueError, "incomplete, failed"):
            verify_run.verify_run(next(root.rglob("run_metadata.json")).parent)


if __name__ == "__main__":
    unittest.main()
