#!/usr/bin/env python3
"""Render the tennis crew emojis from docs/emojis/index.html to PNG + SVG files.

The faces live in the emoji maker page's own JS (render(), CREW0, LBL), so this
script extracts that JS and runs it in headless Chrome, drawing each face onto
a canvas the same way the page's "Save PNG" button does.

Output (in docs/emojis/): <key>.svg and <key>-64.png / -128.png / -256.png,
where <key> is build.compare_key(name), e.g. "diew".

Usage: python3 render_emojis.py   (set CHROME=/path/to/chrome to override)
"""

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from build import compare_key

ROOT = Path(__file__).resolve().parent
EMOJI_DIR = ROOT / "docs" / "emojis"
MAKER_PAGE = EMOJI_DIR / "index.html"
SIZES = (64, 128, 256)
CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)

# The page's JS from the face helpers up to the end of CREW0/GUEST0, before any
# localStorage/DOM code (which starts at "let S=").
START_MARK = "const ink="
END_MARK = "let S="

HARNESS = """<!doctype html><meta charset="utf-8"><body><pre id="out"></pre><script>
{
%s
const SIZES=%s;
const toPng=(svg,z)=>new Promise((res,rej)=>{const img=new Image();
  img.onload=()=>{const c=document.createElement('canvas');c.width=c.height=z;
    c.getContext('2d').drawImage(img,0,0,z,z);res(c.toDataURL('image/png'))};
  img.onerror=()=>rej(new Error('image load failed'));
  img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg.replace('<svg ',`<svg width="${z}" height="${z}" `))});
(async()=>{
  try{
    const out=[];
    const faces=CREW0.map((c,i)=>[LBL[i],c]).concat(GUEST0.map((c,i)=>[GLBL[i],c]));
    for(const [name,face] of faces){
      const svg=render(face),png={};
      for(const z of SIZES)png[z]=await toPng(svg,z);
      out.push({name,svg,png});
    }
    document.getElementById('out').textContent=JSON.stringify({ok:true,out});
  }catch(e){document.getElementById('out').textContent=JSON.stringify({ok:false,error:String(e)})}
})();
}
</script>"""


def extract_js(page):
    start = page.find(START_MARK)
    end = page.find(END_MARK, start)
    if start < 0 or end < 0:
        sys.exit(f"error: could not find '{START_MARK}' … '{END_MARK}' in {MAKER_PAGE}")
    js = page[start:end]
    for name in ("function render(", "const LBL=", "const CREW0=", "const GLBL=", "const GUEST0="):
        if name not in js:
            sys.exit(f"error: '{name}' not found in the extracted JS of {MAKER_PAGE}")
    return js


def run_chrome(html):
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "render.html"
        page.write_text(html, encoding="utf-8")
        try:
            proc = subprocess.run(
                [
                    CHROME,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    f"--user-data-dir={Path(tmp) / 'profile'}",
                    "--virtual-time-budget=10000",
                    "--dump-dom",
                    page.as_uri(),
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
        except FileNotFoundError:
            sys.exit(f"error: Chrome not found at {CHROME} (set CHROME=...)")
    m = re.search(r'<pre id="out">(.*?)</pre>', proc.stdout, re.S)
    if not m or not m.group(1).strip():
        sys.exit("error: Chrome produced no output\n" + proc.stderr[-2000:])
    import html as htmlmod

    data = json.loads(htmlmod.unescape(m.group(1)))
    if not data.get("ok"):
        sys.exit(f"error: render failed in Chrome: {data.get('error')}")
    return data["out"]


def main():
    js = extract_js(MAKER_PAGE.read_text(encoding="utf-8"))
    results = run_chrome(HARNESS % (js, json.dumps(list(SIZES))))
    count = 0
    for item in results:
        key = compare_key(item["name"])
        (EMOJI_DIR / f"{key}.svg").write_text(item["svg"] + "\n", encoding="utf-8")
        count += 1
        for size in SIZES:
            url = item["png"][str(size)]
            prefix = "data:image/png;base64,"
            if not url.startswith(prefix):
                sys.exit(f"error: bad PNG data for {item['name']} at {size}px")
            (EMOJI_DIR / f"{key}-{size}.png").write_bytes(
                base64.b64decode(url[len(prefix):])
            )
            count += 1
        print(f"{item['name']:>10} → {key}.svg, " + ", ".join(f"{key}-{s}.png" for s in SIZES))
    print(f"Wrote {count} files for {len(results)} players to {EMOJI_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
