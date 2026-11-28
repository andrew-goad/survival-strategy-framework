"""Regression checks for the pre-forecast MLB qualification sample."""
import csv
import gzip
import hashlib
import json
import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parents[1] / "labs" / "abs_challenges"
sys.path.insert(0, str(LAB))
from check_tracking import compare, edge_inches, read_rows, tracking_rows
from qualify import extract_reviews


class AbsQualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sample = LAB / "sample"
        cls.games = json.loads((sample / "qualification.json").read_text())
        cls.check = json.loads((sample / "tracking-check.json").read_text())
        with read_rows(sample / "pitches.csv.gz") as f:
            cls.pitches = list(csv.DictReader(f))
        cls.tracking = list(tracking_rows(sample / "statcast.csv.gz", {r["game"] for r in cls.pitches}))

    def test_full_sample_reconciles_per_game_and_inventory(self):
        rows = self.pitches
        self.assertEqual(len(rows), 825)
        self.assertEqual(hashlib.sha256(gzip.decompress((LAB / "sample/pitches.csv.gz").read_bytes())).hexdigest(),
                         self.games["csv_sha256"])
        for game in self.games["games"]:
            clubs = {t["team_id"]: t for t in game["teams"].values()}
            n = sum(t["pitches_thrown"] for t in clubs.values())
            subset = [r for r in rows if r["game"] == str(game["game"])]
            self.assertEqual(len(subset), n)
            stock = dict.fromkeys(clubs, 2)
            for row in subset:
                for side in ("away", "home"):
                    team_id = game["teams"][side]["team_id"]
                    self.assertEqual(stock[team_id], int(row[side + "_before"]))
                if row["decision"] == "confirmed":
                    stock[int(row["adverse_team"])] -= 1
            self.assertEqual(stock, {key: team["remaining"] for key, team in clubs.items()})

    def test_all_regular_season_counters_and_published_difference(self):
        folder = LAB / "sample" / "season"
        receipt = json.loads((folder / "season-reconciliation.json").read_text())
        data = folder / "season-game-totals.csv"
        self.assertEqual(hashlib.sha256(data.read_bytes()).hexdigest(), receipt["game_csv_sha256"])
        with data.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len({r["game_pk"] for r in rows}), 2430)
        complete = [r for r in rows if all(r.values())]
        incomplete = {int(r["game_pk"]) for r in rows if not all(r.values())}
        self.assertEqual(incomplete, {823669, 823745, 825093, 825094})
        self.assertEqual(len(complete), 2426)
        won = sum(int(r["home_won"]) + int(r["away_won"]) for r in complete)
        lost = sum(int(r["home_lost"]) + int(r["away_lost"]) for r in complete)
        self.assertEqual((won, lost), (5686, 4872))
        self.assertEqual((won - receipt["leaderboard_overturned"], lost - receipt["leaderboard_confirmed"]), (0, 1))
        self.assertFalse(receipt["complete_match"])

    def test_late_parent_decision_and_duplicate_conflict(self):
        review = dict(reviewType="MJ", challengeTeamId=139, player={"id": 1}, isOverturned=True)
        pitch = {"index": 2, "isPitch": True}
        play = {"playEvents": [pitch], "reviewDetails": review}
        self.assertEqual(extract_reviews(play, [pitch]), {2: (139, 1, True)})
        pitch["reviewDetails"] = dict(review, isOverturned=False)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            extract_reviews(play, [pitch])
        pitch["reviewDetails"] = {"reviewType": "MF"}
        self.assertEqual(extract_reviews(play, [pitch]), {2: (139, 1, True)})

    def test_two_coordinate_sources_and_pass_estimates(self):
        result = compare(self.pitches, self.tracking)
        self.assertEqual(result, self.check["result"])
        self.assertEqual((result["reviewed_checked"], result["reviewed_disagreements"]), (15, 0))
        self.assertEqual((result["passed_checked"], result["estimated_misses"]), (407, 13))
        self.assertEqual((result["passed_with_one"], result["estimated_misses_with_one"]), (123, 6))
        self.assertEqual(self.games["total"]["proxy_disagrees_with_abs"], 4)
        with self.assertRaisesRegex(ValueError, "Missing or duplicate"):
            compare(self.pitches, self.tracking[1:])

    def test_tampa_bay_replay_follows_team_across_halves(self):
        def pitch(pa):
            row = next(r for r in self.pitches if (r["game"], r["pa"], r["pitch"]) == ("822925", pa, "1"))
            sc = next(r for r in self.tracking if (r["game_pk"], r["at_bat_number"], r["pitch_number"]) == ("822925", pa, "1"))
            self.assertEqual((row["adverse_team"], row["adverse_before"], row["decision"]), ("139", "1", "presumed-pass"))
            self.assertEqual((sc["balls"], sc["strikes"], sc["home_score"], sc["away_score"]), ("0", "0", "1", "1"))
            self.assertEqual((sc["on_1b"], sc["on_2b"], sc["on_3b"]), ("", "", ""))
            return row, sc
        first, sc1 = pitch("44")
        later, sc2 = pitch("61")
        self.assertEqual((first["original_call"], later["original_call"]), ("ball", "strike"))
        self.assertEqual((sc1["outs_when_up"], sc2["outs_when_up"]), ("1", "0"))
        self.assertAlmostEqual(edge_inches(sc1), 2.86, places=2)
        self.assertAlmostEqual(edge_inches(sc2), 2.06, places=2)
        self.assertEqual((first["half"], later["half"]), ("top", "bottom"))
        self.assertGreater(.55 - .47, .30 - .24)


if __name__ == "__main__":
    unittest.main()
