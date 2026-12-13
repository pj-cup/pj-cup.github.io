"""Snapshot discovery and parsing (build.parse_snapshot, classify_cell, ...)."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tests.helpers import GRID, PLAYERS, STANDINGS, standing, write_league, write_snapshot

import build


class ParseSnapshotTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_both_tables(self):
        path = write_snapshot(self.dir, "20260108.csv", STANDINGS, PLAYERS, GRID)
        standings, players, grid = build.parse_snapshot(path)
        self.assertEqual([s["name"] for s in standings], ["Ann", "Cat", "Bob", "Dan"])
        self.assertEqual(players, PLAYERS)
        ann = standings[0]
        self.assertEqual(
            {k: ann[k] for k in ("rank", "mp", "w", "d", "l", "gf", "ga", "gd", "pts")},
            {"rank": "1", "mp": "2", "w": "1", "d": "1", "l": "0",
             "gf": "13", "ga": "9", "gd": "4", "pts": "4"},
        )
        self.assertEqual(ann["rules"], "📌2 Set")
        self.assertEqual(standings[1]["rules"], "")

    def test_quoted_cells_and_asymmetric_grid_kept_as_is(self):
        path = write_snapshot(self.dir, "20260108.csv", STANDINGS, PLAYERS, GRID)
        _, _, grid = build.parse_snapshot(path)
        self.assertEqual(grid["Ann"]["Bob"], "4-1, 4-2")  # contains a comma, needs csv quoting
        self.assertEqual(grid["Bob"]["Ann"], "1-4, 2-4")  # the mirror, not merged
        self.assertEqual(grid["Cat"]["Dan"], "TBA")
        self.assertEqual(grid["Ann"]["Dan"], "")
        self.assertEqual(grid["Ann"]["Ann"], "")

    def test_utf8_bom(self):
        path = write_snapshot(self.dir, "20260108.csv", STANDINGS, PLAYERS, GRID, bom=True)
        standings, players, _ = build.parse_snapshot(path)
        self.assertEqual(standings[0]["name"], "Ann")
        self.assertEqual(players[0], "Ann")

    def test_warns_when_player_lists_differ(self):
        rows = STANDINGS + [standing(5, "Eve")]
        path = write_snapshot(self.dir, "20260108.csv", rows, PLAYERS, GRID)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            build.parse_snapshot(path)
        self.assertIn("warning", err.getvalue())
        self.assertIn("Eve", err.getvalue())

    def test_no_warning_when_lists_match(self):
        path = write_snapshot(self.dir, "20260108.csv", STANDINGS, PLAYERS, GRID)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            build.parse_snapshot(path)
        self.assertEqual(err.getvalue(), "")


class ClassifyCellTest(unittest.TestCase):
    def test_kinds(self):
        cases = {
            "": "empty",
            "TBA": "tba",
            "tba": "tba",
            "2-3": "ongoing",
            "4-0, 4-0": "result",
            "4-2, 1-4": "result",
        }
        for raw, kind in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(build.classify_cell(raw, "A", "B")[0], kind)

    def test_diagonal(self):
        self.assertEqual(build.classify_cell("4-0, 4-0", "A", "A"), ("diag", "", None))

    def test_text_and_titles(self):
        self.assertEqual(build.classify_cell("", "A", "B"), ("empty", "", None))
        self.assertEqual(build.classify_cell("4-0, 4-1", "A", "B"), ("result", "4-0, 4-1", None))
        cls, text, title = build.classify_cell("2-3", "A", "B")
        self.assertEqual(text, "2-3")
        self.assertEqual(title, build.t("en", "ongoing_title"))

    def test_thai_changes_text_not_kind(self):
        for raw in ("", "TBA", "2-3", "4-0, 4-0"):
            with self.subTest(raw=raw):
                en, th = build.classify_cell(raw, "A", "B"), build.classify_cell(raw, "A", "B", "th")
                self.assertEqual(en[0], th[0])
        self.assertEqual(build.classify_cell("TBA", "A", "B", "th")[1], build.t("th", "tba_text"))


class SnapshotDiscoveryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def touch(self, *names):
        for n in names:
            write_snapshot(self.dir, n, STANDINGS, PLAYERS, GRID)

    def test_latest_and_previous(self):
        self.touch("20260101.csv", "20260215.csv", "20260108.csv", "notes.csv", "2026-03-01.csv")
        latest = build.find_latest_snapshot(self.dir)
        self.assertEqual(latest.name, "20260215.csv")
        self.assertEqual(build.find_previous_snapshot(self.dir, latest).name, "20260108.csv")

    def test_no_previous_with_one_snapshot(self):
        self.touch("20260101.csv")
        latest = build.find_latest_snapshot(self.dir)
        self.assertIsNone(build.find_previous_snapshot(self.dir, latest))

    def test_no_snapshot_exits(self):
        with self.assertRaises(SystemExit):
            build.find_latest_snapshot(self.dir)

    def test_rank_history(self):
        write_league(self.dir)
        # A third snapshot where Dan is missing and Cat's rank is not a number.
        rows = [standing(1, "Ann"), standing("=", "Cat"), standing(2, "Bob")]
        write_snapshot(self.dir, "20260115.csv", rows, ["Ann", "Bob", "Cat"], {})
        with contextlib.redirect_stderr(io.StringIO()):
            labels, history = build.load_rank_history(self.dir)
        self.assertEqual(labels, ["1/1", "8/1", "15/1"])
        self.assertEqual(history["Ann"], [1, 1, 1])
        self.assertEqual(history["Cat"], [4, 2, None])
        self.assertEqual(history["Dan"], [3, 4, None])


class FormatDateTest(unittest.TestCase):
    def test_english_and_thai(self):
        path = Path("20260919.csv")
        self.assertEqual(build.format_snapshot_date(path), "19 Sep 2026")
        self.assertEqual(build.format_snapshot_date(path, "th"), "19 ก.ย. 2569")
        self.assertEqual(build.format_snapshot_date(Path("20260105.csv")), "5 Jan 2026")


if __name__ == "__main__":
    unittest.main()
