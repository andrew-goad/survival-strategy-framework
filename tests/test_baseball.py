import csv
from collections import Counter
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/baseball"
spec = importlib.util.spec_from_file_location("baseball_study", LAB / "build_study.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


class BaseballStudyTests(unittest.TestCase):
    def test_all_games_reconcile_both_clocks(self):
        with (LAB / "games.csv").open(newline="") as f:
            games = list(csv.DictReader(f))
        first = Counter()
        for game in games:
            halves = list(map(int, game["runs_by_half"].split()))
            first.update([next(half for half, runs in enumerate(halves, 1) if runs > 0)])
        self.assertEqual(len(games), 71)
        self.assertEqual(len({g["season"] for g in games}), 12)
        self.assertEqual((sum(first[t] for t in (1,2)), sum(n for t,n in first.items() if t>10)), (37,5))
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp) / "study"
            study.study(LAB/"games.csv", LAB/"sources.json", out)
            for source in out.iterdir():
                self.assertEqual(source.read_bytes(), (LAB/source.name).read_bytes())

    def test_tenth_half_run_is_observed_but_eleventh_is_censored(self):
        def game(half):
            runs = [0] * 18
            runs[half-1] = 1
            return {"game_id":"demo", "runs_by_half":" ".join(map(str, runs)),
                    "away_final":sum(runs[::2]), "home_final":sum(runs[1::2])}
        self.assertEqual(study.observe(game(10),10), {"game_id":"demo","halves":10,"scored":1})
        self.assertEqual(study.observe(game(11),10), {"game_id":"demo","halves":10,"scored":0})
        self.assertEqual(study.observe(game(11))["halves"], 11)

    def test_ledger_identity_precedes_output(self):
        with tempfile.TemporaryDirectory() as temp:
            changed=Path(temp)/"changed.csv"
            changed.write_bytes((LAB/"games.csv").read_bytes().replace(b"Chicago",b"Altered",1))
            out=Path(temp)/"result"
            with self.assertRaisesRegex(ValueError, "manifest"):
                study.study(changed, LAB/"sources.json", out)
            self.assertFalse(out.exists())
