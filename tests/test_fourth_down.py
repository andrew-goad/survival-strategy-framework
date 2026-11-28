import importlib.util
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/fourth_down"
def load(name):
    spec=importlib.util.spec_from_file_location("fourth_"+name,LAB/(name+".py"))
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
builder=load("build_cohort")
forecast=load("forecast")


def play(pid, team, drive, down, kind, seconds, *, qtr=4, raw="RUSH", deleted=0):
    return dict(game_id="test", season=2020, game_date="2021-01-01", season_type="POST", play_id=pid,
                order_sequence=pid, fixed_drive=drive, qtr=qtr, down=down, posteam=team, play_type=kind,
                play_type_nfl=raw, quarter_seconds_remaining=seconds, posteam_timeouts_remaining=3,
                defteam_timeouts_remaining=2, score_differential=-3, yardline_100=12, ydstogo=3, play_deleted=deleted)


class FourthDownTests(unittest.TestCase):
    def test_return_requires_distinct_possession_eligible_snap_and_boundary(self):
        game=[play(2,"A",7,4,"run",150),play(3,"A",7,1,"pass",142),play(4,"B",8,1,"run",123),
              play(5,"A",9,None,"kickoff",88),play(6,"A",9,1,"no_play",74,raw="PENALTY"),
              play(7,"A",9,1,"qb_spike",60),play(8,"A",9,None,None,0,raw="END_GAME")]
        decision=builder.extract_game(pd.DataFrame(game),Counter())[0]
        self.assertEqual((decision["return_play"],decision["any_return"],decision["minute_return"]),(7,1,1))
        game[5]["quarter_seconds_remaining"]=59
        self.assertEqual(builder.extract_game(pd.DataFrame(game),Counter())[0]["minute_return"],0)

    def test_defensive_score_and_overtime_are_not_return_snaps(self):
        game=[play(2,"A",7,4,"punt",150),play(3,"B",8,1,"pass",119),play(4,"A",9,None,"extra_point",103),
              play(5,"B",10,1,"pass",99),play(6,"B",10,3,"qb_kneel",18),play(7,"A",11,1,"run",584,qtr=5),
              play(8,None,13,None,None,0,qtr=5,raw="END_GAME")]
        decision=builder.extract_game(pd.DataFrame(game),Counter())[0]
        self.assertEqual((decision["return_play"],decision["any_return"],decision["minute_return"]),(-1,0,0))
        game.insert(5,play(5.5,"A",11,1,"qb_kneel",72))
        self.assertEqual(builder.extract_game(pd.DataFrame(game),Counter())[0]["return_type"],"qb_kneel")

    def test_changed_public_archive_fails_before_any_output_is_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            (cache / "2015.csv.gz").write_bytes(b"wrong public snapshot")
            with self.assertRaisesRegex(ValueError, "2015 raw archive"):
                builder.build(cache / "results", cache)
            self.assertFalse((cache / "results").exists())

    def test_predictions_ignore_outcomes_and_respect_clock(self):
        data=pd.read_csv(LAB/"decisions.csv")
        train=data[data.season<=2019]
        model=forecast.ReturnForecast(train)
        case=data[(data.game_id=="2020_20_TB_GB") & (data.play_id==3728)].copy()
        expected=model.predict(case)
        case=case.assign(return_seconds=900,any_return=1,minute_return=1,return_yards_to_goal=1)
        for name, values in model.predict(case).items():
            self.assertTrue((values==expected[name]).all())
        for values in model.predict(case.assign(seconds=22)).values():
            self.assertEqual(values[0,1],0)
            self.assertTrue(0<=values[0,0]<=1)

    def test_holdout_matches_empirical_brier_and_no_game_leaks(self):
        data=pd.read_csv(LAB/"decisions.csv")
        pred=pd.read_csv(LAB/"holdout_predictions.csv")
        receipt=json.loads((LAB/"result.json").read_bytes())
        self.assertFalse(set(data[data.season<=2019].game_id)&set(pred.game_id))
        self.assertEqual(set(pred.season),set(range(2020,2026)))
        self.assertEqual(len(pred),len(data[data.season>=2020]))
        for endpoint in forecast.LABELS:
            for model in ("clock","clock_action","state"):
                brier=((pred[endpoint]-pred[model+"_"+endpoint])**2).mean()
                self.assertAlmostEqual(brier,receipt["holdout"]["all"]["endpoints"][endpoint]["models"][model]["brier"],9)
        case=pred[(pred.game_id=="2020_20_TB_GB") & (pred.play_id==3728)].iloc[0]
        self.assertEqual((case.seconds,case.off_timeouts,case.score_margin,case.yards_to_goal,case.any_return),(129,3,-8,8,0))
