"""Full build.main() runs into a temp folder: outputs, structure, idempotence, docs/ up to date."""

import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, write_league

import build

PAGES = ["index.html", "th.html", "en.html", "beta.html"]
STATIC = ["style.css", "theme.js", "player-card.js", "forecast.js", "beta.css", "beta.js", "logo.png"]


def run_build(csv_dir, docs_dir):
    """build.main() with its input and output folders redirected; returns (stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    # ROOT is only used for relative paths in the log lines; "/" fits any temp folder.
    with mock.patch.object(build, "ROOT", Path("/")), \
            mock.patch.object(build, "CSV_DIR", Path(csv_dir)), \
            mock.patch.object(build, "DOCS_DIR", Path(docs_dir)), \
            mock.patch.object(build, "BOOK_IMG_DIR", Path(docs_dir) / "book" / "img"), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        build.main()
    return out.getvalue(), err.getvalue()


def tree_bytes(folder):
    folder = Path(folder)
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


class SyntheticBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.csv, cls.docs = root / "csv", root / "docs"
        cls.csv.mkdir()
        write_league(cls.csv)
        cls.stdout, cls.stderr = run_build(cls.csv, cls.docs)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, name):
        return (self.docs / name).read_text(encoding="utf-8")

    def test_reports_snapshot_and_no_warnings(self):
        self.assertIn("Using latest snapshot:", self.stdout)
        self.assertIn("20260108.csv", self.stdout)
        self.assertIn("Comparing ranks with:", self.stdout)
        self.assertIn("20260101.csv", self.stdout)
        self.assertEqual(self.stderr, "")

    def test_all_outputs_written(self):
        for name in PAGES + STATIC:
            self.assertTrue((self.docs / name).is_file(), name)
        for name in build.BOOK_ASSETS:
            self.assertTrue((self.docs / "book" / "img" / name).is_file(), name)

    def test_static_files_copied_verbatim(self):
        for src, dst in [("style.css.tmpl", "style.css"), ("theme.js", "theme.js"),
                         ("player-card.js", "player-card.js"), ("forecast.js", "forecast.js"),
                         ("beta.css.tmpl", "beta.css"), ("beta.js", "beta.js")]:
            self.assertEqual((self.docs / dst).read_bytes(), (build.TEMPLATE_DIR / src).read_bytes(), dst)
        self.assertEqual((self.docs / "logo.png").read_bytes(), build.LOGO_SOURCE.read_bytes())

    def test_no_unfilled_placeholders(self):
        for name in ("index.html", "th.html", "beta.html"):
            with self.subTest(page=name):
                leftovers = re.findall(r"\$\{?[a-z_]+\}?", self.page(name))
                self.assertEqual(leftovers, [])

    def test_languages(self):
        self.assertIn('<html lang="en"', self.page("index.html"))
        self.assertIn('<html lang="th"', self.page("th.html"))
        self.assertIn('<html lang="en"', self.page("beta.html"))
        self.assertIn("8 Jan 2026", self.page("index.html"))
        self.assertIn("8 ม.ค. 2569", self.page("th.html"))
        self.assertIn('hreflang="x-default"', self.page("index.html"))
        self.assertIn('location.replace("./" + location.hash)', self.page("en.html"))

    def test_index_structure(self):
        for name in ("index.html", "th.html"):
            with self.subTest(page=name):
                html_ = self.page(name)
                self.assertEqual(html_.count('<dialog class="player-card"'), 4)
                for key in ("ann", "bob", "cat", "dan"):
                    self.assertIn(f'id="player-{key}"', html_)
                blob = re.search(r'<script type="application/json" id="compare-data">(.*?)</script>', html_, re.S)
                self.assertEqual(set(json.loads(blob.group(1))["players"]), {"ann", "bob", "cat", "dan"})
                self.assertIn('id="match"', html_)
                self.assertIn('id="compare"', html_)
                self.assertIn('class="standings"', html_)
                self.assertIn('class="h2h"', html_)
                self.assertIn('id="forecast"', html_)
                self.assertIn("beta.html", html_)  # header menu

    def test_hidden_sections_follow_flags(self):
        html_ = self.page("index.html")
        self.assertEqual('class="latest' in html_, build.SHOW_LATEST_RESULTS)
        self.assertEqual('class="rank-chart' in html_, build.SHOW_RANK_CHART)

    def test_beta_page(self):
        html_ = self.page("beta.html")
        self.assertIn('name="robots" content="noindex"', html_)
        self.assertIn('class="board"', html_)
        for name in ("Ann", "Bob", "Cat", "Dan"):
            self.assertIn(name, html_)
        self.assertIn('href="./"', html_)

    def test_idempotent(self):
        before = tree_bytes(self.docs)
        run_build(self.csv, self.docs)
        self.assertEqual(tree_bytes(self.docs), before)


class CommittedDocsTest(unittest.TestCase):
    """Building the real csv/ must reproduce the committed docs/ pages (catches a forgotten rebuild)."""

    def test_docs_up_to_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            stdout, stderr = run_build(ROOT / "csv", tmp)
            self.assertEqual(stderr, "")
            for name in PAGES + STATIC:
                with self.subTest(file=name):
                    self.assertEqual(
                        (Path(tmp) / name).read_bytes(), (ROOT / "docs" / name).read_bytes(),
                        f"docs/{name} is stale: run python3 build.py",
                    )


if __name__ == "__main__":
    unittest.main()
