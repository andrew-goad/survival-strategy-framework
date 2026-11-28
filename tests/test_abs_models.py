"""Hand-check the ABS probability estimator, its game-level scoring, and information cutoff."""
import sys
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1] / "labs" / "abs_challenges" / "forecast_study"
sys.path.insert(0, str(STUDY))
import model


class AbsForecastTests(unittest.TestCase):
    def test_cell_smoothing_and_unseen_cell_fallback(self):
        train = pd.DataFrame({"inning":[7,7,7,7,8], "side":["batting"]*5, "value_bin":[1,1,2,2,1],
                              "target":[1,1,0,0,0]})
        rate = model.RateModel(train, "target", "later")
        query = pd.DataFrame({"inning":[7,7,9], "side":["batting"]*3, "value_bin":[1,3,1]})
        baseline, display = rate.predict(query)
        overall = 2.5/6
        inning_seven = (2 + 20*overall)/24
        np.testing.assert_allclose(baseline, [inning_seven, inning_seven, overall])
        np.testing.assert_allclose(display, [(2 + 20*inning_seven)/22, inning_seven, overall])

    def test_aggregate_score_retains_all_passes_and_resamples_games(self):
        df = pd.DataFrame({"game_pk":[1,1,1,2], "target":[0,0,0,1],
                           "benchmark":[.5]*4, "display":[.2,.2,.2,.8], "state_model":[.25,.25,.25,.75]})
        scores = model.score_group(df)
        self.assertEqual((scores["rows"], scores["games"], scores["events"]), (4,2,1))
        self.assertAlmostEqual(scores["observed"], .25)
        self.assertAlmostEqual(scores["models"]["display"]["brier"], .04)
        np.testing.assert_allclose(scores["improvement_interval"], [.21, .21])

    def test_future_fields_do_not_change_forecasts(self):
        n=40
        data=pd.DataFrame({"inning":np.tile([6,7],20), "initial_call":np.tile(["strike","ball"],20),
                           "balls":0,"strikes":np.tile([1,2,0,1],10),"outs":0,"base_mask":0,
                           "adverse_team":1,"home_team":2,"home_score":0,"away_score":0,
                           "value_runs":np.tile([.08,.12,.15,.23],10), "target":np.tile([0,1,1,0],10)})
        observed = model.derived(data)
        forecaster = model.StateModel(observed, "target", "later")
        changed = observed.assign(target=1-observed.target, game_pk=123, tracked_call="ball",
                                  edge_inches=99, decision="overturned", next_value_runs=99)
        np.testing.assert_array_equal(forecaster.predict(observed), forecaster.predict(changed))

    def test_foreign_dates_are_rejected(self):
        training=pd.DataFrame({"game_date":["2026-08-02"],"game_pk":[1],"target":[1]})
        holdout=pd.DataFrame({"game_date":["2026-08-01"],"game_pk":[2],"target":[0]})
        with self.assertRaisesRegex(ValueError, "nonchronological"):
            model.fit_vintage(training,holdout,None,"later","case",[])
        holdout["game_date"]="2026-08-03"
        holdout["game_pk"]=1
        with self.assertRaisesRegex(ValueError,"Game leakage"):
            model.fit_vintage(training,holdout,None,"later","case",[])
        holdout["game_pk"]=model.CASE_GAME
        with self.assertRaisesRegex(ValueError,"Case game"):
            model.fit_vintage(training,holdout,None,"later","case",[])


if __name__ == "__main__":
    unittest.main()
