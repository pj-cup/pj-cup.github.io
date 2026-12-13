"""Emoji maker (docs/emojis/index.html) and render_emojis.py: option keys, committed faces,
share links, persistence and the crew dance."""

import struct
import unittest

from tests.browser import BrowserTestCase, requires_chrome
from tests.helpers import ROOT

import render_emojis
from build import compare_key

EMOJI_DIR = ROOT / "docs" / "emojis"
OPTION_SETS = ["HAIR", "EYES", "BROWS", "NOSE", "MOUTH", "EARS", "BEARD", "GL", "CH", "HAT"]

# Runs the page's own face code (the block render_emojis.py extracts) and reports its data.
UNIT_PAGE = """<!doctype html><meta charset="utf-8"><body><pre id="out"></pre><script>
{
%s
try{
  const sets={%s};
  const out={
    keys:Object.fromEntries(Object.entries(sets).map(([n,o])=>[n,Object.keys(o)])),
    colours:{SKIN:SKIN.map(c=>c[0]),HC:HC.map(c=>c[0]),EC:EC.map(c=>c[0])},
    defKeys:Object.keys(DEF), valKeys:Object.keys(VAL),
    lbl:LBL, glbl:GLBL, crew:CREW0, guests:GUEST0,
    cleanSame:CREW0.concat(GUEST0).map(f=>JSON.stringify(clean(f,DEF))===JSON.stringify(f)),
    svgs:CREW0.map(f=>render(f)), gsvgs:GUEST0.map(f=>render(f)),
  };
  document.getElementById('out').textContent=JSON.stringify({ok:true,out});
}catch(e){document.getElementById('out').textContent=JSON.stringify({ok:false,error:String(e)})}
}
</script>"""


def page_data():
    js = render_emojis.extract_js(render_emojis.MAKER_PAGE.read_text(encoding="utf-8"))
    return render_emojis.run_chrome(UNIT_PAGE % (js, ",".join(OPTION_SETS)))


def enc(face, keys):
    """The page's enc(): every field, '#' dropped from colours, joined by '.'."""
    return ".".join(face[k].replace("#", "", 1) for k in keys)


def png_size(path):
    data = path.read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", data[16:24])


@requires_chrome
class FaceDataTest(unittest.TestCase):
    """The rules CLAUDE.md sets for the option keys, and the committed emoji files."""

    @classmethod
    def setUpClass(cls):
        cls.data = page_data()

    def test_option_keys_are_link_safe(self):
        for name, keys in self.data["keys"].items():
            for key in keys:
                with self.subTest(set=name, key=key):
                    self.assertNotIn(".", key)
                    self.assertNotIn("~", key)
                    self.assertTrue(key)

    def test_colours_are_hex(self):
        for name, values in self.data["colours"].items():
            for value in values:
                with self.subTest(list=name, value=value):
                    self.assertRegex(value, r"^#[0-9a-fA-F]{6}$")

    def test_faces_use_known_options_only(self):
        self.assertEqual(self.data["defKeys"], self.data["valKeys"])
        self.assertTrue(all(self.data["cleanSame"]), "a CREW0/GUEST0 face uses an unknown option key")
        for face in self.data["crew"] + self.data["guests"]:
            self.assertEqual(list(face), self.data["defKeys"])

    def test_labels_match_faces(self):
        self.assertEqual(len(self.data["lbl"]), len(self.data["crew"]))
        self.assertEqual(len(self.data["glbl"]), len(self.data["guests"]))
        self.assertEqual(len(set(self.data["lbl"])), len(self.data["lbl"]))

    def test_committed_svgs_match_the_page(self):
        names = self.data["lbl"] + self.data["glbl"]
        for name, svg in zip(names, self.data["svgs"] + self.data["gsvgs"]):
            with self.subTest(face=name):
                path = EMOJI_DIR / f"{compare_key(name)}.svg"
                self.assertTrue(path.is_file(), f"{path} missing: run python3 render_emojis.py")
                self.assertEqual(path.read_text(encoding="utf-8"), svg + "\n",
                                 f"{path.name} is out of date: run python3 render_emojis.py")

    def test_committed_pngs(self):
        for name in self.data["lbl"] + self.data["glbl"]:
            for px in render_emojis.SIZES:
                path = EMOJI_DIR / f"{compare_key(name)}-{px}.png"
                with self.subTest(file=path.name):
                    self.assertTrue(path.is_file())
                    self.assertEqual(png_size(path), (px, px))


# Prepended to every page scenario.
HELPERS = r"""
const norm = s => { const d = document.createElement('div'); d.innerHTML = s.trim(); return d.firstElementChild.outerHTML; };
const committed = async name => norm(await (await fetch('../emojis/' + name.toLowerCase() + '.svg')).text());
const tiles = async () => {
  const out = [];
  for (const b of T.$$('#crew .mate')) {
    const name = b.querySelector('span').textContent, svg = b.querySelector('svg').outerHTML;
    out.push({name, svg, same: svg === await committed(name), on: b.classList.contains('on')});
  }
  return out;
};
const changed = async () => (await tiles()).filter(t => !t.same).map(t => t.name);
const shareCrew = async () => { __copied.length = 0; T.click('#shareCrew'); await T.wait(50); return __copied[0]; };
const editDiewHair = (hair) => {
  T.click('#crew .mate[data-i="1"]');
  T.click('#t-hair');
  T.click(`#panel button[data-k=hair][data-v=${hair}]`);
};
"""


class EmojiPageTest(BrowserTestCase):
    page = "emojis"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        data = page_data()
        cls.lbl = data["lbl"]
        cls.full_link = "~".join(enc(face, data["defKeys"]) for face in data["crew"])
        cls.zid = data["crew"][cls.lbl.index("Zid")]
        cls.keys = data["defKeys"]
        cls.diew_hair = data["crew"][cls.lbl.index("Diew")]["hair"]

    def run_js(self, js, query="", profile=None, budget=15000):
        return super().run_js(HELPERS + js, query, profile, budget)

    def test_default_crew(self):
        r = self.run_js("return {tiles: await tiles(), stop: T.$('#stop').hidden, link: await shareCrew()};")
        self.assertEqual([t["name"] for t in r["tiles"]], self.lbl)
        self.assertEqual([t["name"] for t in r["tiles"] if not t["same"]], [])
        self.assertTrue(r["stop"])
        self.assertTrue(r["link"].endswith("?c="))  # an unedited crew shares nothing but c=

    def test_edit_shares_only_the_diff(self):
        self.assertNotEqual(self.diew_hair, "afro")
        js = """
        editDiewHair('afro');
        const out = {changed: await changed(), link: await shareCrew(), stop: T.$('#stop').hidden,
                     active: T.$$('#crew .mate.on').map(b => b.dataset.i),
                     diew: (await tiles())[1].svg, big: norm(T.$('#big svg').outerHTML)};
        T.click('#undo'); out.afterUndo = await changed();
        editDiewHair('afro'); T.click('#reset'); out.afterReset = await changed();
        return out;
        """
        r = self.run_js(js)
        self.assertEqual(r["changed"], ["Diew"])
        self.assertTrue(r["link"].endswith("?c=~.afro"), r["link"])
        self.assertFalse(r["stop"])
        self.assertEqual(r["active"], ["1"])
        self.assertEqual(r["big"], r["diew"])
        self.assertEqual(r["afterUndo"], [])
        self.assertEqual(r["afterReset"], [])

        # Opening that link shows the same edited Diew and nothing else changed.
        opened = self.run_js("return {changed: await changed(), diew: (await tiles())[1].svg, link: await shareCrew()};",
                             "?c=~.afro")
        self.assertEqual(opened["changed"], ["Diew"])
        self.assertEqual(opened["diew"], r["diew"])
        self.assertTrue(opened["link"].endswith("?c=~.afro"))

    def test_old_full_length_link(self):
        r = self.run_js("return {changed: await changed(), link: await shareCrew()};", "?c=" + self.full_link)
        self.assertEqual(r["changed"], [])
        self.assertTrue(r["link"].endswith("?c="))

    def test_junk_tokens_fall_back(self):
        r = self.run_js("return {changed: await changed(), link: await shareCrew()};",
                        "?c=zzzzzz.nohair.qq~~.~a.b.c.d.e.f.g.h.i.j.k.l.m.n")
        self.assertEqual(r["changed"], [])
        self.assertTrue(r["link"].endswith("?c="))

    def test_edits_persist_and_links_override_them(self):
        profile = self.browser.profile()
        self.run_js("editDiewHair('afro'); await T.wait(50); return null;", "", profile)
        reloaded = self.run_js("return {changed: await changed(), link: await shareCrew()};", "", profile)
        self.assertEqual(reloaded["changed"], ["Diew"])
        self.assertTrue(reloaded["link"].endswith("?c=~.afro"))
        # An empty c= still means "the default crew", even with a saved edit.
        linked = self.run_js("return await changed();", "?c=", profile)
        self.assertEqual(linked, [])

    def test_single_emoji_link(self):
        code = enc(self.zid, self.keys)
        js = """
        const big = norm(T.$('#big svg').outerHTML), zid = await committed('Zid');
        T.click('#share'); await T.wait(50);
        return {same: big === zid, link: __copied[0]};
        """
        r = self.run_js(js, "?e=" + code)
        self.assertTrue(r["same"])
        self.assertTrue(r["link"].endswith("?e=" + code), r["link"])

    def test_dance(self):
        js = """
        const out = {open: !T.$('#ddlg').hidden,
                     dancers: T.$$('#floor .dancer b').map(b => b.textContent),
                     heads: T.$$('#floor .dancer svg').length};
        __copied.length = 0; T.click('#dshare'); await T.wait(50); out.link = __copied[0];
        T.click('#dmusic'); out.music = T.$('#dmusic').getAttribute('aria-label');
        out.musicStore = localStorage.getItem('emoji-maker-v1-music');
        T.click('#dclose'); out.closed = T.$('#ddlg').hidden; out.floor = T.$('#floor').innerHTML;
        T.click('#dance'); out.reopened = !T.$('#ddlg').hidden && T.$$('#floor .dancer').length;
        return out;
        """
        r = self.run_js(js, "?c=~.afro&dance=1")
        self.assertTrue(r["open"])
        self.assertEqual(r["dancers"], self.lbl)
        self.assertGreaterEqual(r["heads"], len(self.lbl))
        self.assertTrue(r["link"].endswith("?c=~.afro&dance=1"), r["link"])
        self.assertEqual(r["music"], "Music off")
        self.assertEqual(r["musicStore"], "off")
        self.assertTrue(r["closed"])
        self.assertEqual(r["floor"], "")
        self.assertEqual(r["reopened"], len(self.lbl))

    def test_no_dance_without_flag(self):
        self.assertTrue(self.run_js("return T.$('#ddlg').hidden;", "?c="))

    def test_no_script_errors(self):
        self.assertEqual(self.run_js("await T.wait(300); return window.__errors || [];"), [])


if __name__ == "__main__":
    unittest.main()
