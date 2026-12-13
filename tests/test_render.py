"""HTML fragments from build.py: standings, head-to-head, progress, links, compare data."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import GRID, PLAYERS, PREV_STANDINGS, STANDINGS
from tests.test_stats import LATEST, PREV, rows

import build


def cells(table_html, row_name):
    """The <td> contents of the standings row for `row_name`, keyed by column key."""
    for tr in re.findall(r"<tr>(.*?)</tr>", table_html):
        if f">{row_name}<" in tr:
            return dict(re.findall(r'<td class="col-(\w+)[^"]*">(.*?)</td>', tr))
    raise AssertionError(f"no row for {row_name}")


class RenderTest(unittest.TestCase):
    def setUp(self):
        # No emoji files, so links are plain names (the real docs/emojis isn't consulted).
        self.tmp = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(build, "EMOJI_DIR", Path(self.tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)
        self.moves = build.compute_rank_moves(LATEST, PREV)
        self.data = build.compute_player_data(LATEST, PLAYERS, GRID, self.moves)

    def test_standings_values_verbatim_plus_derived_columns(self):
        html_ = build.render_standings_table(LATEST, self.data, "en", self.moves, "1 Jan 2026")
        headers = re.findall(r'<th class="col-(\w+)', html_)
        self.assertEqual(headers, [k for k, _ in build.STANDINGS_COLUMNS])
        ann = cells(html_, "Ann")
        for key, value in {"mp": "2", "w": "1", "d": "1", "l": "0", "gf": "13", "ga": "9",
                           "gd": "4", "pts": "4", "ppm": "2.00", "left": "1", "max": "7"}.items():
            self.assertEqual(ann[key], value, key)
        self.assertIn('href="#player-ann"', ann["name"])
        self.assertIn('<td class="col-pts num">', html_)
        self.assertIn('<td class="col-name">', html_)

    def test_rank_moves(self):
        html_ = build.render_standings_table(LATEST, self.data, "en", self.moves, "1 Jan 2026")
        self.assertIn('rank-move up', cells(html_, "Cat")["rank"])
        self.assertIn("▲2", cells(html_, "Cat")["rank"])
        self.assertIn("▼1", cells(html_, "Bob")["rank"])
        self.assertIn('rank-move same', cells(html_, "Ann")["rank"])
        self.assertIn("1 Jan 2026", cells(html_, "Cat")["rank"])  # date only in the tooltip
        plain = build.render_standings_table(LATEST, self.data, "en")
        self.assertNotIn("rank-move", plain)

    def test_h2h_grid(self):
        html_ = build.render_h2h_table(PLAYERS, GRID, "en", linked=set(PLAYERS))
        self.assertIn('<td class="cell-result win"><a class="match-link" href="#match-ann-vs-bob">4-1, 4-2</a></td>', html_)
        self.assertIn('<td class="cell-result loss"><a class="match-link" href="#match-bob-vs-ann">1-4, 2-4</a></td>', html_)
        self.assertIn('class="cell-result draw"', html_)
        self.assertRegex(html_, r'<td class="cell-ongoing" title="[^"]+"><a class="match-link" href="#match-bob-vs-cat">3-2</a>')
        self.assertRegex(html_, r'<td class="cell-tba" title="[^"]+">TBA</td>')
        self.assertEqual(html_.count('class="cell-diag"'), 4)
        self.assertIn('href="#player-dan"', html_)

    def test_h2h_thai_tba(self):
        html_ = build.render_h2h_table(PLAYERS, GRID, "th")
        self.assertIn(f">{build.t('th', 'tba_text')}</td>", html_)
        self.assertNotIn("player-link", html_)  # nothing linked

    def test_league_progress(self):
        html_ = build.render_league_progress(PLAYERS, GRID, "en")
        self.assertIn("2 / 6 matches played (33%)", html_)
        self.assertIn("width:33%", html_)

    def test_rules_section(self):
        html_ = build.render_rules_section(LATEST, "en")
        self.assertIn('<span class="badge">2 Set</span>', html_)
        self.assertEqual(build.render_rules_section(rows(PREV_STANDINGS), "en"), "")

    def test_player_link_escapes_and_uses_emoji_when_present(self):
        self.assertEqual(
            build.render_player_link("A&B"),
            '<a class="player-link" href="#player-a-b">A&amp;B</a>',
        )
        self.assertNotIn("<img", build.render_player_link("Ann", emoji=True))
        for px in (64, 128):
            (Path(self.tmp.name) / f"ann-{px}.png").write_bytes(b"")
        link = build.render_player_link("Ann", emoji=True)
        self.assertIn('class="player-link with-emoji"', link)
        self.assertIn('src="emojis/ann-64.png"', link)
        self.assertIn('srcset="emojis/ann-128.png 2x"', link)
        self.assertIn("<span>Ann</span>", link)

    def test_redirect_keeps_hash(self):
        page = build.render_redirect("./")
        self.assertIn('location.replace("./" + location.hash)', page)
        self.assertIn('content="0; url=./"', page)
        self.assertIn('name="robots" content="noindex"', page)

    def test_compare_data(self):
        data = build.build_compare_data(LATEST, PLAYERS, GRID, self.data, self.moves, "8 Jan 2026", "en")
        payload = json.loads(json.dumps(data))
        self.assertEqual(set(payload["players"]), {"ann", "bob", "cat", "dan"})
        ann = payload["players"]["ann"]
        self.assertEqual((ann["pts"], ann["mp"], ann["sets_w"], ann["move"]), (4, 2, 3, 0))
        self.assertEqual(payload["h2h"]["ann"]["bob"], ["result", "4-1, 4-2", "win"])
        self.assertEqual(payload["h2h"]["bob"]["cat"], ["ongoing", "3-2", ""])
        self.assertNotIn("dan", payload["h2h"].get("cat", {}))  # TBA isn't a cell to compare
        self.assertEqual(len(payload["axes"]), 6)
        rendered = build.render_compare(data, "en")
        blob = re.search(r'<script type="application/json" id="compare-data">(.*)</script>', rendered).group(1)
        self.assertEqual(json.loads(blob)["date"], "8 Jan 2026")


if __name__ == "__main__":
    unittest.main()
