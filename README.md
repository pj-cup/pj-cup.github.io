# pj-cup.github.io

Tennis league standings and head-to-head results, published via GitHub Pages from `docs/`. Green tennis-court theme with light/dark mode support.

## Build

Add a new snapshot as `csv/YYYYMMDD.csv`, then regenerate the site:

```
python3 build.py
```

This reads the latest dated CSV in `csv/` and writes `docs/index.html` (English) and `docs/th.html` (Thai), `docs/style.css`, `docs/theme.js`, and `docs/logo.png`, plus the animated dark-mode preview `docs/beta.html` (with `docs/beta.css` and `docs/beta.js`).

To change the logo, replace `assets/pj_stadium_logo.png` and rerun the build.

## Crew emojis

Render each crew member's emoji from the emoji maker page (`docs/emojis/index.html`) to files the site can use:

```
python3 render_emojis.py
```

This writes `docs/emojis/<name>.svg` plus `<name>-64.png`, `<name>-128.png` and `<name>-256.png` (e.g. `diew-128.png`). It needs Google Chrome (set `CHROME=/path/to/chrome` if it isn't in `/Applications`). Rerun after changing a face in `CREW0`.

## Verify

Check that a snapshot's match results and standings are consistent with each other before publishing:

```
python3 verify.py csv/YYYYMMDD.csv
```
