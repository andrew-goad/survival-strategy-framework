"""Regression tests for fold censor support, dated integration and PH comparisons."""
from dataclasses import replace
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import survival_strategy_framework as framework


class TimingMetricsTests(unittest.TestCase):
    def test_censor_reference_is_training_only_and_handles_ties(self):
        # At time 2 the training risk set has five customers. Remove the two who
        # fail before the two tied censorings. Training G(2) = 1 - 2/(5-2).
        score = framework.ipcw_brier_score(
            [2, 4], [1, 0], [.2, .7], 3,
            training_durations=[2, 2, 2, 2, 5], training_events=[1, 1, 0, 0, 1],
        )
        self.assertAlmostEqual(score, (.2**2 + .3**2 * 3) / 2)
        self.assertNotEqual(score, framework.ipcw_brier_score([2, 4], [1, 0], [.2, .7], 3))

    def test_ties_prefer_three_quarters_forecast(self):
        for p, expected in [(.50, 1/3), (.75, .25)]:
            score = framework.ipcw_brier_score(
                [2, 4, 2], [1, 0, 0], [p]*3, 3,
                training_durations=[2, 2, 2, 2, 5], training_events=[1, 1, 0, 0, 1])
            self.assertAlmostEqual(score, expected)

    def test_last_observation_alone_cannot_support_horizon(self):
        score = framework.ipcw_brier_score(
            [1, 2], [1, 0], [.3, .7], 2,
            training_durations=[1, 3], training_events=[1, 0],
        )
        self.assertTrue(np.isnan(score))

    def test_calibration_requires_every_fold_and_contiguous_support(self):
        config = replace(framework.build_default_retention_config(), cross_validation_folds=2,
                         calibration_groups=1, calibration_horizons=(1.0, 2.0, 3.0, 4.0))
        rows = pd.DataFrame({"CV_Fold": [1, 1, 2, 2], "CV_Training_Rows": [2]*4,
                             config.duration_col: [1, 3, 1.5, 3.5], config.event_col: [1, 0, 1, 0],
                             "OOF_Partial_Hazard": [2, .3, 1, .6]})
        for horizon in config.calibration_horizons:
            rows[f"OOF_Survival_At_{framework.horizon_token(horizon)}"] = [.4, .9, .6, .7]
        metrics, groups = framework.build_calibration_evidence(rows, config)
        self.assertEqual(metrics.Horizon_Supported.tolist(), [True, True, False, False])
        self.assertEqual(metrics.Included_In_Integration.tolist(), [True, True, False, False])
        self.assertEqual(metrics.Integration_Intervals.unique().tolist(), ["1–2"])
        self.assertTrue(metrics.loc[2:, "IPCW_Brier_Score"].isna().all())
        self.assertTrue(groups.loc[groups.Horizon >= 3, "Observed_KM_Survival"].isna().all())
        single, _ = framework.build_calibration_evidence(rows, replace(config, calibration_horizons=(1.0,)))
        self.assertTrue(single.Integrated_Brier_Score.isna().all())
        incomplete, _ = framework.build_calibration_evidence(rows.iloc[:3], config)
        self.assertTrue(incomplete.Calibration_Status.eq("UNSUPPORTED").all())

    def test_reference_retention_censor_support_and_stratified_target(self):
        config = framework.build_default_retention_config()
        source = framework.generate_synthetic_retention_data()
        model = framework.fit_cox_model(source, config)
        metrics = model.calibration_metrics.set_index("Horizon")
        self.assertEqual(metrics.loc[24, "Calibration_Status"], "UNSUPPORTED")
        self.assertTrue(np.isnan(metrics.loc[24, "IPCW_Brier_Score"]))
        self.assertEqual(metrics.loc[24, "At_Risk_At_Horizon"], 0)
        self.assertEqual(metrics.loc[12, "Integration_Intervals"], "6–12, 12–18")
        self.assertGreater(metrics.loc[12, "Integrated_Brier_Score"], .125)
        self.assertLess(metrics.loc[12, "Integrated_Brier_Score"], .127)
        personas = SimpleNamespace(scored_data=pd.DataFrame(
            {"Segment_ID": 0, "Persona": "all"}, index=source.index))
        risk = framework.score_and_stratify_population(source, personas, model, config)
        definitions = framework.build_default_retention_scenarios()
        scenarios = framework.simulate_scenarios(source, config, definitions, model, risk)
        actual = framework.run_ph_sensitivity_analysis(source, config, model, risk, definitions,
                                                       scenarios.summary).set_index("Feature").loc["auto_renew_flag"]
        self.assertEqual(actual["Fit_Status"], "PASS")
        self.assertAlmostEqual(actual["Target_Cohort_Overlap_Rate"], 1853/1875)
        self.assertLess(abs(actual["Concordance_Delta"]), .001)
        self.assertTrue(actual["Scenario_Rank_Exact_Match"])
        self.assertEqual(actual["Sensitivity_Best_Improvement"], "Combined Retention Strategy")


if __name__ == "__main__":
    unittest.main()
