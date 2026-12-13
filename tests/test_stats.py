"""Derived, display-only numbers: rank moves, latest changes, match stats, insights."""

import unittest

from tests.helpers import GRID, PLAYERS, PREV_GRID, PREV_STANDINGS, STANDINGS, standing

import build


def rows(raw_rows):
    """Standings rows as parse_snapshot returns them, from helpers.standing() lists."""
    keys = ["rank", "name", "mp", "w", "d", "l", "gf", "ga", "gd", "pts", "rules"]
    return [dict(zip(keys, r)) for r in raw_rows]


LATEST, PREV = rows(STANDINGS), rows(PREV_STANDINGS)


class RankMovesTest(unittest.TestCase):
    def test_moves(self):
        self.assertEqual(
            build.compute_rank_moves(LATEST, PREV), {"Ann": 0, "Cat": 2, "Bob": -1, "Dan": -1}
        )

    def test_new_player_and_non_integer_rank_skipped(self):
        latest = rows([standing(1, "Ann"), standing(2, "Eve"), standing("=", "Bob")])
        prev = rows([standing(2, "Ann"), standing(1, "Bob")])
        self.assertEqual(build.compute_rank_moves(latest, prev), {"Ann": 1})


class LatestChangesTest(unittest.TestCase):
    def test_sample_league(self):
        self.assertEqual(
            build.compute_latest_changes(PLAYERS, GRID, PREV_GRID),
            [
                {"kind": "result", "a": "Ann", "b": "Cat", "text": "4-2, 1-4", "outcome": "draw"},
                {"kind": "ongoing", "a": "Bob", "b": "Cat", "text": "3-2", "outcome": ""},
            ],
        )

    def test_nothing_new(self):
        self.assertEqual(build.compute_latest_changes(PLAYERS, GRID, GRID), [])

    def test_winner_row_and_results_first(self):
        players = ["Ann", "Bob", "Cat"]
        grid = {
            "Ann": {"Bob": "2-1"},  # started (pair Ann-Bob comes first)
            "Bob": {"Ann": "1-2", "Cat": "1-4, 2-4"},  # Bob lost to Cat...
            "Cat": {"Bob": "4-1, 4-2"},  # ...so the change is shown from Cat's row
        }
        self.assertEqual(
            build.compute_latest_changes(players, grid, {}),
            [
                {"kind": "result", "a": "Cat", "b": "Bob", "text": "4-1, 4-2", "outcome": "win"},
                {"kind": "ongoing", "a": "Ann", "b": "Bob", "text": "2-1", "outcome": ""},
            ],
        )

    def test_corrected_result_not_listed(self):
        fixed = {**GRID, "Ann": {**GRID["Ann"], "Bob": "4-0, 4-2"}}
        self.assertEqual(build.compute_latest_changes(PLAYERS, fixed, GRID), [])

    def test_pair_status_prefers_result(self):
        grid = {"A": {"B": "2-1"}, "B": {"A": "1-4, 2-4"}}
        self.assertEqual(build.pair_status(grid, "A", "B"), (2, ("B", "A")))
        self.assertEqual(build.pair_status({}, "A", "B"), (0, None))


class CellOutcomeTest(unittest.TestCase):
    def test_outcomes(self):
        self.assertEqual(build.cell_outcome("4-0, 4-1"), "win")
        self.assertEqual(build.cell_outcome("0-4, 1-4"), "loss")
        self.assertEqual(build.cell_outcome("4-2, 1-4"), "draw")
        self.assertEqual(build.cell_outcome("TBA"), "")
        self.assertEqual(build.cell_outcome(""), "")


class MatchStatsTest(unittest.TestCase):
    def test_ann(self):
        s = build.player_match_stats("Ann", PLAYERS, GRID)
        self.assertEqual(
            {k: s[k] for k in ("sets_w", "sets_l", "games_w", "games_l", "close_w", "close_l", "dominant_w")},
            {"sets_w": 3, "sets_l": 1, "games_w": 13, "games_l": 9,
             "close_w": 0, "close_l": 0, "dominant_w": 1},
        )
        self.assertEqual(s["results"], [("Bob", "4-1, 4-2", "win"), ("Cat", "4-2, 1-4", "draw")])
        self.assertEqual(s["remaining"], [("Dan", "empty")])
        self.assertEqual(s["ongoing"], [])

    def test_remaining_counts_empty_tba_and_ongoing(self):
        s = build.player_match_stats("Cat", PLAYERS, GRID)
        self.assertEqual(s["remaining"], [("Bob", "ongoing"), ("Dan", "tba")])
        self.assertEqual(s["ongoing"], [("Bob", "2-3")])
        self.assertEqual(s["sets_w"] + s["sets_l"], 2)  # the in-progress set isn't counted

    def test_close_sets(self):
        s = build.player_match_stats("A", ["A", "B"], {"A": {"B": "4-3, 3-4"}})
        self.assertEqual((s["close_w"], s["close_l"]), (1, 1))

    def test_pts_per_match_and_max(self):
        by_name = {r["name"]: r for r in LATEST}
        stats = {n: build.player_match_stats(n, PLAYERS, GRID) for n in PLAYERS}
        self.assertEqual(build.format_pts_per_match(by_name["Ann"]), "2.00")
        self.assertEqual(build.format_pts_per_match(by_name["Dan"]), "–")
        self.assertEqual(build.format_max_points(by_name["Ann"], stats["Ann"]), "7")
        self.assertEqual(build.format_max_points(by_name["Bob"], stats["Bob"]), "6")
        self.assertEqual(build.format_max_points(by_name["Dan"], stats["Dan"]), "9")


class InsightsTest(unittest.TestCase):
    def insights(self, name, move):
        row = {r["name"]: r for r in LATEST}[name]
        return dict(build.player_insights(row, build.player_match_stats(name, PLAYERS, GRID), move))

    def test_axes_order(self):
        axes = [a for a, _ in build.player_insights(LATEST[0], build.player_match_stats("Ann", PLAYERS, GRID), 0)]
        self.assertEqual(tuple(axes), build.INSIGHT_AXES)

    def test_ann(self):
        got = self.insights("Ann", 0)
        self.assertAlmostEqual(got["ATTACK"], 13 / 4 / 4 * 10)
        self.assertAlmostEqual(got["DEFENSE"], (1 - 9 / 4 / 4) * 10)
        self.assertAlmostEqual(got["DOMINANCE"], 2.5)
        self.assertIsNone(got["CLUTCH"])  # no 1-game sets
        self.assertAlmostEqual(got["FORM"], 4 / 2 / 3 * 10)
        self.assertEqual(got["MOVEMENT"], 5)

    def test_no_data(self):
        got = self.insights("Dan", None)
        self.assertTrue(all(v is None for v in got.values()))

    def test_movement_clamped(self):
        self.assertEqual(self.insights("Ann", 9)["MOVEMENT"], 10)
        self.assertEqual(self.insights("Ann", -8)["MOVEMENT"], 0)

    def test_top_axis(self):
        insights = build.player_insights(LATEST[0], build.player_match_stats("Ann", PLAYERS, GRID), 0)
        self.assertEqual(build.top_axis(insights), build.INSIGHT_AXES.index("ATTACK"))
        self.assertIsNone(build.top_axis([(a, None) for a in build.INSIGHT_AXES]))
        self.assertEqual(build.top_axis([("A", 3), ("B", 3)]), 0)  # first on ties


class SlugAndTextTest(unittest.TestCase):
    def test_slugs(self):
        self.assertEqual(build.player_slug("Diew"), "player-diew")
        self.assertEqual(build.player_slug("Ann  Lee!"), "player-ann-lee")
        self.assertEqual(build.player_slug("ไทย"), "player-x")
        self.assertEqual(build.compare_key("Ann Lee"), "ann-lee")

    def test_both_languages_have_the_same_keys(self):
        self.assertEqual(set(build.TEXT["en"]), set(build.TEXT["th"]))

    def test_t_and_te(self):
        self.assertEqual(build.t("en", "since", date="1 Jan 2026"), "Since 1 Jan 2026")
        self.assertEqual(build.t("en", "tba_text"), "TBA")
        self.assertNotIn("&", build.t("en", "tba_title").replace("&", ""))  # plain text
        build.TEXT["en"]["_probe"] = "<b>{x}</b>"
        try:
            self.assertEqual(build.te("en", "_probe", x="&"), "&lt;b&gt;&amp;&lt;/b&gt;")
        finally:
            del build.TEXT["en"]["_probe"]

    def test_record_and_letters(self):
        self.assertEqual(build.record_text(LATEST[0], "en"), "1W · 1D · 0L")
        self.assertEqual(build.outcome_letter("win", "en"), "W")
        self.assertEqual(build.outcome_letter("", "en"), "?")


if __name__ == "__main__":
    unittest.main()
