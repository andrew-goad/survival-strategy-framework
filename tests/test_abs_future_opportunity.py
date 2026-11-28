"""Counterexamples for official verdicts, the terminal clock, and half-inning run value."""
import csv
from pathlib import Path
import tempfile
import unittest

from labs.abs_challenges.forecast_study import targets, value


def take(pa, *, original="strike", edge="-2", count=(0, 0), outs=1, mask=0,
         decision="pass", eligible=1, inventory=1, club="A", half="top", pitch=1, **kw):
    other = "B" if club == "A" else "A"
    batting, fielding = (club, other) if original == "strike" else (other, club)
    final = ({"strike": "ball", "ball": "strike"}[original]
             if decision == "overturned" else original)
    return dict(game_date="2026-04-09", game_pk="1", at_bat_number=str(pa), pitch_number=str(pitch),
                inning=7, half=half, batting_team=batting, fielding_team=fielding,
                adverse_team=club, home_team="A", away_team="B", balls=count[0], strikes=count[1],
                outs=outs, base_mask=mask, home_score=0, away_score=0, adverse_inventory=inventory,
                initial_call=original, final_call=final, eligible=eligible, decision=decision,
                edge_inches=edge, **kw)


def first(*rows):
    matched, _ = targets.game_labels(rows)
    return matched[0]


class ABSValueAndLaterOpportunity(unittest.TestCase):
    def test_frozen_run_matrix_and_full_count_edges(self):
        self.assertEqual(len(value.matrix()), 288)
        self.assertEqual(value.alternatives(1, 0, 0, 2), (22, 10))
        self.assertEqual(value.alternatives(2, 7, 3, 2), (176, 0))
        self.assertEqual(value.alternatives(0, 7, 3, 2), (332, 157))
        self.assertEqual(value.alternatives(1, 2, 3, 2), (93, 32))
        self.assertEqual([value.walk(x) for x in range(8)],
                         [(1, 0), (3, 0), (3, 0), (7, 0), (5, 0), (7, 0), (7, 0), (7, 1)])
        self.assertEqual((value.potential(1, 0, 0, 0), value.potential(0, 0, 0, 0)), (6, 8))
        self.assertTrue(all(value.potential(*key) > 0 for key in value.matrix()))
        with self.assertRaises(ValueError):
            value.potential(3, 0, 0, 0)

    def test_strictly_higher_same_club_either_role_including_passes(self):
        result = first(take(2, edge="1"), take(3, edge="1"),  # equal values
                       take(4, edge="1", outs=2),  # lower
                       take(5, count=(0, 2), edge="1", club="B"),
                       take(6, count=(0, 2), original="ball", edge="-1", eligible=0),
                       take(7, count=(0, 2), original="ball", edge="-1", half="bottom"))
        self.assertEqual((result["target"], result["end_at_bat_number"], result["next_role"],
                          result["next_value_runs"]), (1, 7, "fielding", "0.12"))
        self.assertEqual(first(take(1), take(2, edge="2"))["ending"], "regulation_end")

    def test_final_challenge_loss_and_official_verdict_precedence(self):
        # The geometry would disagree with each official decision.
        loss = first(take(1), take(2, count=(0, 2), decision="confirmed", edge="2"),
                     take(3, count=(0, 2), edge="2", inventory=0, eligible=0))
        self.assertEqual((loss["target"], loss["ending"], loss["stock_at_regulation_end"]), (0, "exhausted", 0))
        win = first(take(1), take(2, count=(0, 2), decision="overturned", edge="-2"))
        self.assertEqual((win["target"], win["end_at_bat_number"], win["target_narrow"]), (1, 2, 1))
        equal_success = first(take(1), take(2, decision="overturned", edge="-2"),
                              take(3, count=(0, 2), edge="2"))
        self.assertEqual(equal_success["end_at_bat_number"], 3)
        with self.assertRaisesRegex(ValueError, "Final challenge changed"):
            first(take(1), take(2, inventory=0, eligible=0))

    def test_unknown_future_call_is_bracketed_and_later_known_event_is_retained(self):
        unknown = take(2, count=(0, 2), edge="")
        row = first(take(1), unknown, take(3, count=(0, 2), decision="confirmed"))
        self.assertEqual((row["target"], row["target_lower"], row["target_upper"],
                          row["ending"]), ("", 0, 1, "indeterminate_tracking"))
        certain = first(take(1), unknown, take(3, count=(0, 2), edge="2"))
        self.assertEqual((certain["target"], certain["possible_earlier_untracked"]), (1, 1))
        self.assertEqual(first(take(1), take(2, edge=""))["target"], 0)  # uncertain tie cannot qualify

    def test_zone_shifts_and_tangency(self):
        near = first(take(1), take(2, count=(0, 2), edge="0.05"))
        self.assertEqual((near["target"], near["target_zone_small010"], near["target_zone_large010"],
                          near["target_narrow"], near["target_wide"]), (1, 1, 0, 0, 1))
        other = first(take(1), take(2, count=(0, 2), original="ball", edge="0.15"))
        self.assertEqual((other["target"], other["target_wide"], other["target_permissive025"]), (0, 0, 1))
        self.assertFalse(targets.incorrectly_called("strike", 0, 0))
        self.assertTrue(targets.incorrectly_called("ball", 0, 0))

    def test_same_pitch_never_labels_itself_and_missing_coverage_is_not_new_game(self):
        row = first(take(1, edge="2", count=(0, 2)))
        self.assertEqual((row["target"], row["ending"]), (0, "regulation_end"))
        with self.assertRaisesRegex(ValueError, "Duplicate pitch"):
            first(take(1), take(1))
        with self.assertRaisesRegex(ValueError, "extra innings"):
            first(take(1), dict(take(2), inning=10))
