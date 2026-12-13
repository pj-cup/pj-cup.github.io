"""verify.py: mirror-matrix and standings reconciliation, plus every real snapshot."""

import contextlib
import io
import unittest

from tests.helpers import GRID, PLAYERS, ROOT, standing
from tests.test_stats import LATEST, rows

import build
import verify


class VerifyFunctionsTest(unittest.TestCase):
    def test_reverse_scoreline(self):
        self.assertEqual(verify.reverse_scoreline("4-1, 2-4"), "1-4, 4-2")
        self.assertEqual(verify.reverse_scoreline("3-2"), "2-3")

    def test_consistent_league(self):
        self.assertEqual(verify.check_mirror_matrix(PLAYERS, GRID), [])
        computed = verify.recompute_standings(PLAYERS, GRID)
        self.assertEqual(verify.check_standings(LATEST, computed), [])

    def test_recompute(self):
        computed = verify.recompute_standings(PLAYERS, GRID)
        self.assertEqual(computed["Ann"], {"mp": 2, "w": 1, "d": 1, "l": 0,
                                           "gf": 13, "ga": 9, "gd": 4, "pts": 4})
        # Bob's in-progress match with Cat and Cat's TBA with Dan aren't counted.
        self.assertEqual(computed["Bob"]["mp"], 1)
        self.assertEqual(computed["Dan"]["mp"], 0)

    def test_wrong_mirror(self):
        grid = {**GRID, "Bob": {**GRID["Bob"], "Ann": "1-4, 4-2"}}
        errors = verify.check_mirror_matrix(PLAYERS, grid)
        self.assertEqual(len(errors), 1)
        self.assertIn("should mirror to '1-4, 2-4'", errors[0])

    def test_kind_mismatch(self):
        grid = {**GRID, "Dan": {"Cat": ""}}  # Cat says TBA, Dan's cell is empty
        errors = verify.check_mirror_matrix(PLAYERS, grid)
        self.assertEqual(len(errors), 1)
        self.assertIn("cell kind mismatch", errors[0])

    def test_standings_mismatch(self):
        bad = rows([standing(1, "Ann", mp=2, w=1, d=1, gf=13, ga=9, pts=5)])
        errors = verify.check_standings(bad, verify.recompute_standings(PLAYERS, GRID))
        self.assertEqual(errors, ["Ann pts: CSV=5 computed-from-completed-matches=4"])
        missing = verify.check_standings(rows([standing(1, "Eve")]), {})
        self.assertEqual(missing, ["Eve: not found in head-to-head grid"])


class RealSnapshotsTest(unittest.TestCase):
    """Every committed snapshot must pass verify.py (guards future CSV edits)."""

    def test_all_snapshots(self):
        snapshots = sorted(p for p in (ROOT / "csv").glob("*.csv") if build.SNAPSHOT_RE.match(p.name))
        self.assertTrue(snapshots)
        for path in snapshots:
            with self.subTest(snapshot=path.name):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    standings, players, grid = build.parse_snapshot(path)
                self.assertEqual(err.getvalue(), "")
                self.assertEqual(verify.check_mirror_matrix(players, grid), [])
                self.assertEqual(
                    verify.check_standings(standings, verify.recompute_standings(players, grid)), []
                )


if __name__ == "__main__":
    unittest.main()
