"""Fast published-exhibit invariants, plus optional independent refits via the lab CLI."""
import json
import unittest
from pathlib import Path


LAB = Path(__file__).resolve().parents[1] / "labs" / "retention"


class RetentionExhibitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((LAB / "reference-result.json").read_text(encoding="utf-8"))

    def test_offline_reader_uses_identical_data(self):
        script = (LAB / "reference-result.js").read_text(encoding="utf-8")
        prefix = "window.SurvivalRetentionLab = "
        self.assertTrue(script.startswith(prefix) and script.endswith(";\n"))
        self.assertEqual(json.loads(script[len(prefix):-2]), self.result)

    def test_capacity_comparison_uses_identical_exposure(self):
        self.assertEqual(self.result["cohort"]["accounts"], 7500)
        self.assertEqual(self.result["capacity"]["selected_total"], 1875)
        models = {row["id"]: row for row in self.result["models"]}
        self.assertIsNone(models["km"]["event_capture_25pct"])
        for name in ["cox", "cox_light", "aft", "forest"]:
            self.assertEqual(models[name]["flag_count"], 1875)
            self.assertEqual(sum(r["n"] for r in self.result["calibration_bins"] if r["model"] == name), 7500)
        self.assertEqual(models["forest"]["overlap_vs_cox"], 1626)
        self.assertGreater(models["forest"]["brier_12"], models["cox"]["brier_12"])
        self.assertEqual([r["month"] for r in models["cox"]["by_horizon"]], [6,12,18])
        self.assertEqual(self.result["support"][-1], {"month": 24, "at_risk": 0})

    def test_tied_failures_change_scores_in_the_fixed_lab(self):
        import sys
        import numpy as np
        import pandas as pd
        from sksurv.util import Surv
        sys.path.insert(0, str(LAB))
        from models import MONTHS, evaluate

        # At 6 two failures precede two censorings, leaving G(6−)=1 and G(6)=1/3.
        train = Surv.from_arrays([True, True, False, False, True], [6, 6, 6, 6, 22])
        t = np.array([6, 7, 7, 8, 20])
        e = np.array([True, True, False, True, False])
        p = np.array([.8, .65, .4, .45, .6])
        frame = pd.DataFrame({"months_observed": t, "attrition_event": e})
        result, losses12 = evaluate(train, frame, np.tile(p[:, None], (1, len(MONTHS))), 1, "fixture")
        # The three observed failures use G(6−), G(7−) and G(8−), respectively.
        case_weight = {0: 1, 1: 3, 3: 3}
        all_brier = []
        n_pair = d_pair = 0
        for i, w in case_weight.items():
            for j in range(len(t)):
                if t[j] > t[i] or (t[j] == t[i] and not e[j]):
                    n_pair += w*w*(p[i] < p[j])
                    d_pair += w*w
        self.assertAlmostEqual(result["Uno_C_through_18"], n_pair/d_pair)
        for month in MONTHS:
            cases = [i for i in case_weight if t[i] <= month]
            past = [j for j in range(len(t)) if t[j] > month]
            losses = [case_weight[i]*p[i]**2 if i in cases else
                      3*(1-p[i])**2 if i in past else 0 for i in range(len(t))]
            all_brier.append(sum(losses)/len(t))
            if int(month) in (6, 12, 18):
                self.assertAlmostEqual(result[f"IPCW_Brier_{int(month)}"], all_brier[-1])
                pairs = sum(case_weight[i]*(p[i]<p[j]) for i in cases for j in past)
                self.assertAlmostEqual(result[f"dynamic_AUC_{int(month)}"],
                                       pairs/(sum(case_weight[i] for i in cases)*len(past)))
            if month == 12:
                np.testing.assert_allclose(losses12, losses)
        self.assertAlmostEqual(result["IBS_6_to_18_monthly"], np.trapezoid(all_brier, MONTHS)/12)

    def test_disagreements_actually_cross_the_cutoff(self):
        cases = self.result["disagreements"]
        self.assertEqual({"cox_only", "forest_only"}, {case["change"] for case in cases})
        self.assertEqual(len(cases), len({case["id"] for case in cases}))
        for case in cases:
            self.assertNotEqual(case["cox_rank"] <= 375, case["forest_rank"] <= 375)

    def test_distinct_experiments_keep_their_own_denominators(self):
        onboarding = self.result["onboarding"]
        self.assertEqual((onboarding["eligible"],onboarding["capacity"],onboarding["shared_ids"]), (1875,250,0))
        self.assertAlmostEqual(onboarding["rules"]["modeled_change_first"]["mean_modeled_difference_pp"], 14.56183, places=4)
        self.assertEqual(self.result["stress"]["test"], 2000)
        models = {row["id"]: row for row in self.result["stress"]["models"]}
        forest = models["forest"]["curves"]
        self.assertLess(forest["high_friction"][0]["survival"], forest["other"][0]["survival"])
        self.assertGreater(forest["high_friction"][-1]["survival"], forest["other"][-1]["survival"])
        self.assertLess(models["forest"]["ibs_6_18"], models["cox"]["ibs_6_18"])


if __name__ == "__main__":
    unittest.main()
