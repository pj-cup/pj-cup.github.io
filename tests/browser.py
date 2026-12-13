"""Drive the hand-written pages (docs/book/, docs/emojis/) in headless Chrome.

A local server serves docs/. A request for /<page>/__test__<id>.html returns
<page>/index.html from the same folder (so relative image paths still work), with
tests/js/harness.js injected at the top of <head> (API stubs + helpers on `T`) and the
test's own scenario script injected before </body>, after the page's code has run.
The scenario is the body of an async function; whatever it returns is written as
JSON into <pre id="__result">, which Chrome's --dump-dom hands back to Python.

The pages' JS is private (an IIFE / a block scope), so scenarios only use the DOM,
the URL and localStorage, like a person would.
"""

import html
import itertools
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tests.helpers import ROOT

DOCS = ROOT / "docs"
HARNESS_JS = (Path(__file__).parent / "js" / "harness.js").read_text(encoding="utf-8")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
HAVE_CHROME = bool(shutil.which(CHROME)) or Path(CHROME).is_file()
TEST_PATH = re.compile(r"^/(book|emojis)/__test__(\d+)\.html$")

requires_chrome = unittest.skipUnless(HAVE_CHROME, f"Chrome not found at {CHROME} (set CHROME=...)")


class _Handler(SimpleHTTPRequestHandler):
    scenarios = {}

    def do_GET(self):
        m = TEST_PATH.match(self.path.split("?", 1)[0])
        if not m:
            return super().do_GET()
        page, sid = m.groups()
        source = (DOCS / page / "index.html").read_text(encoding="utf-8")
        body = (
            "<script>(async()=>{try{T.done(await (async()=>{\n"
            + self.scenarios[sid]
            + "\n})())}catch(e){T.fail(e)}})();</script>"
        )
        source = source.replace("<head>", "<head><script>" + HARNESS_JS + "</script>", 1)
        source = source.replace("</body>", body + "</body>", 1)
        data = source.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class Browser:
    """One local server per test class; run() loads a page in a fresh (or given) Chrome profile."""

    _ids = itertools.count(1)

    def __init__(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Handler, directory=str(DOCS)))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.tmp = tempfile.TemporaryDirectory()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def profile(self):
        """A Chrome profile folder to share across run() calls (localStorage survives between them)."""
        return tempfile.mkdtemp(dir=self.tmp.name)

    def url(self, page, query=""):
        return f"{self.base}/{page}/index.html{query}"

    def run(self, page, js, query="", profile=None, budget=15000):
        """Load docs/<page>/ with `query`, run `js` (an async function body) and return its result."""
        sid = str(next(self._ids))
        _Handler.scenarios[sid] = js
        profile = profile or self.profile()
        proc = subprocess.run(
            [
                CHROME, "--headless=new", "--disable-gpu", "--no-first-run",
                "--no-default-browser-check", "--disable-extensions",
                "--autoplay-policy=no-user-gesture-required", "--mute-audio",
                f"--user-data-dir={profile}", f"--virtual-time-budget={budget}",
                "--window-size=1200,1000", "--dump-dom",
                f"{self.base}/{page}/__test__{sid}.html{query}",
            ],
            capture_output=True, text=True, timeout=120,
        )
        m = re.search(r'<pre id="__result">(.*?)</pre>', proc.stdout, re.S)
        if not m:
            raise AssertionError(
                f"no result from Chrome for {page}{query}\n--- stderr ---\n{proc.stderr[-2000:]}"
            )
        data = json.loads(html.unescape(m.group(1)))
        if not data["ok"]:
            raise AssertionError(f"scenario failed in {page}{query}:\n{data['error']}")
        return data["result"]


@requires_chrome
class BrowserTestCase(unittest.TestCase):
    page = None  # "book" or "emojis"

    @classmethod
    def setUpClass(cls):
        cls.browser = Browser()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()

    def run_js(self, js, query="", profile=None, budget=15000):
        return self.browser.run(self.page, js, query, profile, budget)
