"""Shared helpers for the PJ Cup tests: repo paths and a tiny snapshot CSV writer."""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

STANDINGS_HEADER = ["#", "SS1", "MP", "W", "D", "L", "GF", "GA", "GD", "Pts", "Rules", ""]


def standing(rank, name, mp=0, w=0, d=0, l=0, gf=0, ga=0, pts=None, rules=""):
    """One standings row as the CSV holds it (GD and Pts derived unless given)."""
    if pts is None:
        pts = 3 * w + d
    return [str(rank), name, str(mp), str(w), str(d), str(l), str(gf), str(ga),
            str(gf - ga), str(pts), rules, ""]


def write_snapshot(directory, name, standings, players, grid, bom=False):
    """Write a snapshot in the real two-table format: standings, a `,,,,` blank row, the vs grid.

    `grid` is {row_player: {col_player: cell}}; missing cells are written empty.
    """
    path = Path(directory) / name
    with path.open("w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(STANDINGS_HEADER)
        for row in standings:
            w.writerow(row)
        w.writerow([""] * len(STANDINGS_HEADER))
        w.writerow(["vs", *players])
        for p in players:
            w.writerow([p, *(grid.get(p, {}).get(q, "") for q in players)])
    return path


# A small, internally consistent league (verify.py passes on it).
#   Ann beat Bob 4-1, 4-2; Ann drew Cat 4-2, 1-4; Bob vs Cat in progress (3-2); Cat vs Dan TBA.
PLAYERS = ["Ann", "Bob", "Cat", "Dan"]
GRID = {
    "Ann": {"Bob": "4-1, 4-2", "Cat": "4-2, 1-4"},
    "Bob": {"Ann": "1-4, 2-4", "Cat": "3-2"},
    "Cat": {"Ann": "2-4, 4-1", "Bob": "2-3", "Dan": "TBA"},
    "Dan": {"Cat": "TBA"},
}
STANDINGS = [
    standing(1, "Ann", mp=2, w=1, d=1, gf=13, ga=9, rules="📌2 Set"),
    standing(2, "Cat", mp=1, d=1, gf=6, ga=5),
    standing(3, "Bob", mp=1, l=1, gf=3, ga=8),
    standing(4, "Dan"),
]
# The matchday before: only Ann-Bob played, and Cat was last.
PREV_GRID = {"Ann": {"Bob": "4-1, 4-2"}, "Bob": {"Ann": "1-4, 2-4"}}
PREV_STANDINGS = [
    standing(1, "Ann", mp=1, w=1, gf=8, ga=3),
    standing(2, "Bob", mp=1, l=1, gf=3, ga=8),
    standing(3, "Dan"),
    standing(4, "Cat"),
]


def write_league(directory):
    """Two snapshots of the sample league; returns (previous_path, latest_path)."""
    prev = write_snapshot(directory, "20260101.csv", PREV_STANDINGS, PLAYERS, PREV_GRID)
    latest = write_snapshot(directory, "20260108.csv", STANDINGS, PLAYERS, GRID)
    return prev, latest
