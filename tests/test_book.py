"""Session card maker (docs/book/index.html): URL state, form, calendar link, per-court memory."""

import datetime
import re
import unittest
from urllib.parse import parse_qs, quote, urlsplit

from tests.browser import BrowserTestCase
from tests.helpers import ROOT

import build

BOOK = ROOT / "docs" / "book" / "index.html"
EMOJI_PAGE = ROOT / "docs" / "emojis" / "index.html"
SS_MAP = "https://maps.app.goo.gl/gNpTvNGNqLHkrDJo8"
PJ_PLACE = "สนามเทนนิสการรถไฟฯ รร.วิศวกรรมรถไฟ"


def tomorrow():
    return (datetime.date.today() + datetime.timedelta(days=1)).isoformat()


def js_component(s):
    """JavaScript's encodeURIComponent."""
    return quote(s, safe="-_.!~*'()")


def enc_name(s):
    """The page's encName(): URL-encoded twice, '~' included."""
    return js_component(js_component(s).replace("~", "%7E"))


# Prepended to every scenario: a snapshot of what the page shows.
STATE = r"""
const state = () => ({
  search: location.search,
  href: location.href,
  cal: T.$('#cal').href,
  seats: T.$$('#seats li').map(li => {
    const seg = li.querySelector('.seg'), inp = li.querySelector('input.nm');
    return {
      name: seg ? seg.getAttribute('aria-label').replace(/ seat$/, '') : null,
      open: seg ? li.querySelector('[data-act=open]').getAttribute('aria-pressed') === 'true' : null,
      input: inp ? inp.value : null,
      placeholder: inp ? inp.placeholder : null,
      empty: !!li.querySelector('.empty'),
      extra: li.querySelectorAll('svg, script, b').length,
    };
  }),
  count: T.text('#count'),
  less: T.$('#less').disabled,
  more: T.$('#more').disabled,
  court: (T.$('.court[aria-pressed=true]') || {dataset: {}}).dataset.c,
  date: T.$('#date').value, start: T.$('#start').value, end: T.$('#end').value,
  disabledEnds: T.$$('#end option').filter(o => o.disabled).map(o => +o.value),
  toast: T.text('#toast'),
  label: T.$('#card').getAttribute('aria-label'),
});
const settle = () => T.wait(400);
"""


class BookTestCase(BrowserTestCase):
    page = "book"

    def run_js(self, js, query="", profile=None, budget=15000):
        return super().run_js(STATE + js, query, profile, budget)

    def state(self, query="", profile=None):
        return self.run_js("await settle(); return state();", query, profile)

    def assertMembers(self, state, expected):
        """expected: [(name, open)] for the filled seats, in order."""
        got = [(s["name"], s["open"]) for s in state["seats"] if not s["empty"]]
        self.assertEqual(got, expected)


class UrlStateTest(BookTestCase):
    def test_defaults(self):
        s = self.state()
        self.assertEqual(s["search"], f"?c=pj&d={tomorrow()}&h=18-20&n=4")
        self.assertEqual(len(s["seats"]), 4)
        self.assertTrue(all(seat["empty"] for seat in s["seats"]))
        self.assertEqual(s["court"], "pj")
        self.assertEqual((s["start"], s["end"], s["count"]), ("18", "20", "4"))

    def test_query_round_trip(self):
        query = "?c=ss&d=2026-12-20&h=9-11&n=6&m=diew,zid~o,guest-boy~~Tom"
        s = self.state(query)
        self.assertEqual(s["search"], query)
        self.assertEqual(s["court"], "ss")
        self.assertEqual(s["date"], "2026-12-20")
        self.assertMembers(s, [("Diew", False), ("Zid", True), ("Tom", False)])
        self.assertEqual(s["seats"][2]["input"], "Tom")
        self.assertEqual(sum(seat["empty"] for seat in s["seats"]), 3)
        self.assertEqual(s["count"], "6")

    def test_bad_values_are_cleaned(self):
        s = self.state("?c=zz&d=2026-1-5&h=23-25&n=11&m=diew,diew,nobody,zid~~Bob,guest-girl,guest-girl,arm")
        # Unknown court, bad date, out-of-range hours and seat count fall back to the defaults;
        # the duplicate crew member and the unknown key are dropped, the crew member's name is
        # ignored, guests may repeat, and the list is cut to the seat count.
        self.assertEqual(s["search"], f"?c=pj&d={tomorrow()}&h=18-20&n=4&m=diew,zid,guest-girl,guest-girl")

    def test_hours_and_seat_limits(self):
        cases = {
            "?c=pj&h=5-7&n=1": "h=18-20&n=4",  # before the first hour, too few seats
            "?c=pj&h=10-9&n=10": "h=10-20&n=10",  # end before start → default end
            "?c=pj&h=22-&n=2": "h=22-23&n=2",  # no end → start + 1
            "?c=pj&h=6-23&n=3": "h=6-23&n=3",  # widest valid range
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                self.assertIn(expected, self.state(query)["search"])

    def test_guest_names_survive_the_url(self):
        name = "Ann, B~C & 100% ไทย"
        query = f"?c=pj&d=2026-12-20&h=18-20&n=4&m=guest-boy~o~{enc_name(name)}"
        first = self.state(query)
        self.assertEqual(first["search"], query)
        self.assertEqual(first["seats"][0]["input"], name)
        self.assertTrue(first["seats"][0]["open"])
        again = self.state(first["search"])  # reload the link the page wrote
        self.assertEqual(again["seats"][0]["input"], name)
        self.assertIn(f"Players: {name} (open)", parse_qs(urlsplit(again["cal"]).query)["details"][0])

    def test_guest_name_cleaned_and_capped(self):
        raw = "\u0001  " + "x" * 30
        s = self.state(f"?c=pj&m=guest-boy~~{enc_name(raw)}")
        self.assertEqual(s["seats"][0]["input"], "x" * 20)

    def test_guest_labels(self):
        one = self.state("?c=pj&m=guest-boy")
        self.assertMembers(one, [("Guest", False)])
        two = self.state("?c=pj&m=guest-boy,guest-girl,diew")
        self.assertMembers(two, [("Guest 1", False), ("Guest 2", False), ("Diew", False)])
        self.assertEqual(two["seats"][1]["placeholder"], "Guest 2")

    def test_guest_name_is_not_html(self):
        payload = "<svg onload=__xss=1>"  # 20 chars, the name limit
        js = "await settle(); return {...state(), xss: window.__xss || null};"
        s = self.run_js(js, f"?c=pj&m=guest-girl~~{enc_name(payload)}")
        self.assertEqual(s["seats"][0]["input"], payload)
        self.assertEqual(s["seats"][0]["extra"], 0)
        self.assertIsNone(s["xss"])
        self.assertIn(payload, s["label"])


class CalendarLinkTest(BookTestCase):
    def test_calendar_link(self):
        s = self.state("?c=ss&d=2026-12-20&h=9-11&n=6&m=diew,zid~o,guest-boy~~Tom")
        url = urlsplit(s["cal"])
        self.assertEqual((url.netloc, url.path), ("calendar.google.com", "/calendar/render"))
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        self.assertEqual(q["action"], "TEMPLATE")
        self.assertEqual(q["text"], "Tennis · Serve & Social")
        self.assertEqual(q["dates"], "20261220T090000/20261220T110000")
        self.assertEqual(q["ctz"], "Asia/Bangkok")
        self.assertEqual(q["location"], "Serve & Social Bangkok Tennis Club")
        parts = q["details"].split("\n\n")
        self.assertEqual(parts[0], f"Serve & Social · {SS_MAP}")
        self.assertEqual(parts[1], "Players: Diew, Zid (open), Tom")
        self.assertEqual(parts[2], "4 open seats")
        self.assertTrue(parts[3].startswith("Card: "))
        self.assertTrue(parts[3].endswith("?c=ss&d=2026-12-20&h=9-11&n=6&m=diew,zid~o,guest-boy~~Tom"))

    def test_calendar_link_empty_session(self):
        s = self.state("?c=pj&d=2026-12-21&h=7-8&n=2")
        q = {k: v[0] for k, v in parse_qs(urlsplit(s["cal"]).query).items()}
        self.assertEqual(q["location"], PJ_PLACE)
        self.assertEqual(q["dates"], "20261221T070000/20261221T080000")
        self.assertNotIn("Players:", q["details"])
        self.assertIn("2 open seats", q["details"])


class FormTest(BookTestCase):
    def test_crew_tiles(self):
        js = """
        const out = {};
        T.click('.mate[data-k=diew]'); out.added = state();
        T.click('.mate[data-k=diew]'); out.removed = state();
        for (const k of ['diew', 'zid', 'nine', 'fight']) T.click(`.mate[data-k=${k}]`);
        T.click('.mate[data-k=moo]'); out.fullCrew = state();
        T.click('.mate[data-k=guest-boy]'); out.fullGuest = state();
        return out;
        """
        r = self.run_js(js, "?c=pj&d=2026-12-20&h=18-20&n=4")
        self.assertIn("&m=diew", r["added"]["search"])
        self.assertMembers(r["added"], [("Diew", False)])
        self.assertNotIn("&m=", r["removed"]["search"])
        self.assertTrue(r["fullCrew"]["search"].endswith("&m=diew,zid,nine,fight"))
        self.assertIn("All 4 seats are taken", r["fullCrew"]["toast"])
        self.assertEqual(r["fullGuest"]["search"], r["fullCrew"]["search"])

    def test_guest_tile_adds_several_seats(self):
        r = self.run_js("T.click('.mate[data-k=guest-boy]'); T.click('.mate[data-k=guest-boy]'); return state();", "?c=pj")
        self.assertTrue(r["search"].endswith("&m=guest-boy,guest-boy"))

    def test_seat_count(self):
        js = """
        const out = {};
        for (const k of ['diew', 'zid', 'nine', 'fight']) T.click(`.mate[data-k=${k}]`);
        T.click('#less'); out.three = state();
        T.click('#less'); T.click('#less'); out.min = state();
        for (let i = 0; i < 12; i++) T.click('#more');
        out.max = state();
        return out;
        """
        r = self.run_js(js, "?c=pj&d=2026-12-20&h=18-20&n=4")
        self.assertTrue(r["three"]["search"].endswith("&n=3&m=diew,zid,nine"))
        self.assertIn("&n=2&m=diew,zid", r["min"]["search"])
        self.assertTrue(r["min"]["less"])
        self.assertFalse(r["min"]["more"])
        self.assertIn("&n=10&", r["max"]["search"])
        self.assertTrue(r["max"]["more"])
        self.assertEqual(len(r["max"]["seats"]), 10)

    def test_seat_buttons(self):
        js = """
        T.click('#seats [data-act=open][data-i="0"]'); const open = state();
        T.click('#seats [data-act=fixed][data-i="0"]'); const fixed = state();
        T.click('#seats [data-act=rm][data-i="1"]'); const removed = state();
        return {open, fixed, removed};
        """
        r = self.run_js(js, "?c=pj&n=4&m=diew,zid,nine")
        self.assertTrue(r["open"]["search"].endswith("&m=diew~o,zid,nine"))
        self.assertTrue(r["fixed"]["search"].endswith("&m=diew,zid,nine"))
        self.assertTrue(r["removed"]["search"].endswith("&m=diew,nine"))

    def test_typing_a_guest_name(self):
        js = """
        const inp = T.$('#seats input.nm');
        inp.focus(); T.set(inp, 'Tom', 'input');
        return {...state(), focused: document.activeElement === inp};
        """
        r = self.run_js(js, "?c=pj&m=diew,guest-boy")
        self.assertTrue(r["search"].endswith("&m=diew,guest-boy~~Tom"))
        self.assertTrue(r["focused"])  # the seat list wasn't rebuilt under the cursor
        self.assertIn("Players: Diew, Tom", parse_qs(urlsplit(r["cal"]).query)["details"][0])

    def test_date_and_hours(self):
        js = """
        T.set('#start', '21'); const late = state();
        T.set('#end', '23'); const end = state();
        T.set('#date', '2027-01-02'); const date = state();
        return {late, end, date};
        """
        r = self.run_js(js, "?c=pj&d=2026-12-20&h=18-20&n=4")
        self.assertIn("&h=21-22&", r["late"]["search"])  # end pushed past the new start
        self.assertEqual(r["late"]["disabledEnds"], list(range(7, 22)))
        self.assertIn("&h=21-23&", r["end"]["search"])
        self.assertIn("d=2027-01-02", r["date"]["search"])

    def test_copy_link(self):
        r = self.run_js("T.click('#link'); await T.wait(50); return {...state(), copied: __copied};",
                        "?c=ss&d=2026-12-20&h=9-11&n=6&m=diew")
        self.assertEqual(r["copied"], [r["href"]])
        self.assertTrue(r["copied"][0].endswith("?c=ss&d=2026-12-20&h=9-11&n=6&m=diew"))


class MemoryTest(BookTestCase):
    def test_each_court_remembers_its_session(self):
        js = """
        const out = {};
        T.click('.mate[data-k=diew]'); T.set('#start', '9'); out.pj = state();
        T.click('.court[data-c=ss]'); out.ssNew = state();
        T.click('.mate[data-k=zid]'); T.click('#more'); out.ssEdited = state();
        T.click('.court[data-c=pj]'); out.pjBack = state();
        T.click('.court[data-c=ss]'); out.ssBack = state();
        out.store = JSON.parse(localStorage.getItem('pj-book-courts'));
        return out;
        """
        r = self.run_js(js, "?c=pj&d=2026-12-20&h=18-20&n=4")
        self.assertEqual(r["pj"]["search"], "?c=pj&d=2026-12-20&h=9-20&n=4&m=diew")
        # A court with nothing saved keeps the current session.
        self.assertEqual(r["ssNew"]["search"], "?c=ss&d=2026-12-20&h=9-20&n=4&m=diew")
        self.assertEqual(r["ssEdited"]["search"], "?c=ss&d=2026-12-20&h=9-20&n=5&m=diew,zid")
        self.assertEqual(r["pjBack"]["search"], "?c=pj&d=2026-12-20&h=9-20&n=4&m=diew")
        self.assertEqual(r["ssBack"]["search"], "?c=ss&d=2026-12-20&h=9-20&n=5&m=diew,zid")
        self.assertEqual(set(r["store"]), {"pj", "ss"})
        self.assertEqual([m["k"] for m in r["store"]["ss"]["m"]], ["diew", "zid"])

    def test_session_restored_on_reload(self):
        profile = self.browser.profile()
        query = "?c=ss&d=2026-12-20&h=9-11&n=6&m=diew"
        # Opening a link doesn't save it; the first change does.
        edited = self.run_js("T.click('.mate[data-k=zid]'); await settle(); return state();", query, profile)
        self.assertEqual(edited["search"], query + ",zid")
        self.assertEqual(self.state("", profile)["search"], query + ",zid")  # no query → saved session
        # A link still wins over the saved session.
        self.assertEqual(self.state("?c=pj&d=2026-12-21", profile)["search"], "?c=pj&d=2026-12-21&h=18-20&n=4")


class CardTest(BookTestCase):
    def test_card_is_drawn(self):
        js = """
        await T.wait(1500);
        const c = T.$('#card'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
        const colours = new Set();
        for (let i = 0; i < d.length; i += 4 * 997) colours.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2] + ',' + d[i + 3]);
        return {...state(), colours: colours.size, size: [c.width, c.height]};
        """
        r = self.run_js(js, "?c=ss&d=2026-12-20&h=9-11&n=6&m=diew,zid~o,guest-boy~~Tom")
        self.assertEqual(r["size"], [1080, 1350])
        self.assertEqual(
            r["label"],
            "Session card: Serve & Social, Sun 20 Dec 2026 · 09:00–11:00 · 2 hours, Diew, Zid (open), Tom, 4 open",
        )
        self.assertGreater(r["colours"], 20)  # not a blank canvas


class ErrorsTest(BookTestCase):
    def test_no_script_errors(self):
        js = "await T.wait(800); return window.__errors || [];"
        self.assertEqual(self.run_js(js, "?c=ss&n=10&m=diew,zid~o,guest-boy~~Tom,guest-girl"), [])


class StaticTest(unittest.TestCase):
    """No browser needed: the book page's lists agree with the emoji page and the shipped images."""

    @classmethod
    def setUpClass(cls):
        cls.book = BOOK.read_text(encoding="utf-8")
        cls.emoji = EMOJI_PAGE.read_text(encoding="utf-8")

    def test_crew_matches_emoji_page(self):
        crew = re.findall(r'"(\w+)"', re.search(r"var CREW = \[(.*?)\]", self.book).group(1))
        lbl = re.findall(r"'(\w+)'", re.search(r"const LBL=\[(.*?)\]", self.emoji).group(1))
        self.assertEqual(crew, lbl)

    def test_every_face_has_pngs(self):
        crew = re.findall(r'"(\w+)"', re.search(r"var CREW = \[(.*?)\]", self.book).group(1))
        guests = re.findall(r'key: "([\w-]+)", name: "Guest"', self.book)
        self.assertEqual(guests, ["guest-boy", "guest-girl"])
        for key in [build.compare_key(n) for n in crew] + guests:
            for px in (64, 128, 256):
                with self.subTest(file=f"{key}-{px}.png"):
                    self.assertTrue((ROOT / "docs" / "emojis" / f"{key}-{px}.png").is_file())

    def test_court_images_exist(self):
        images = re.findall(r'(?:banner|logo): "img/([^"]+)"', self.book)
        self.assertEqual(len(images), 4)
        self.assertEqual(sorted(images), sorted(build.BOOK_ASSETS))
        for name in images:
            self.assertTrue((ROOT / "docs" / "book" / "img" / name).is_file(), name)
            self.assertTrue((build.ASSETS_DIR / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
