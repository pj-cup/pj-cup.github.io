#!/usr/bin/env python3
"""Generate docs/ (GitHub Pages site) from the latest dated CSV snapshot in csv/."""

import csv
import html
import json
import math
import re
import shutil
import sys
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent
CSV_DIR = ROOT / "csv"
DOCS_DIR = ROOT / "docs"
TEMPLATE_DIR = ROOT / "templates"
ASSETS_DIR = ROOT / "assets"
LOGO_SOURCE = ASSETS_DIR / "pj_stadium_logo.png"
# Court banners/logos for the hand-written session card maker (docs/book/index.html).
BOOK_IMG_DIR = DOCS_DIR / "book" / "img"
BOOK_ASSETS = [
    "pj_stadium_banner.jpg",
    "pj_stadium_logo.png",
    "serve_and_social_banner.jpg",
    "serve_and_social_logo.jpg",
    "thana_city_banner.jpg",
    "thana_city_logo.jpg",
    "dpu_banner.jpg",
]
SNAPSHOT_RE = re.compile(r"^\d{8}\.csv$")

STANDINGS_COLUMNS = [
    ("rank", False),
    ("name", False),
    ("mp", True),
    ("w", True),
    ("d", True),
    ("l", True),
    ("gf", True),
    ("ga", True),
    ("gd", True),
    ("pts", True),
    ("ppm", True),
    ("left", True),
    ("max", True),
]

# One pre-rendered page per language. English strings are the original literals;
# every key must exist in both languages. Runtime strings live in player-card.js (I18N).
LANGS = {
    "en": {"index": "index.html", "locale": "en_US", "label": "EN"},
    "th": {"index": "th.html", "locale": "th_TH", "label": "ไทย"},
}
DEFAULT_LANG = "en"  # served at the site root (index.html)
# Old URL of the English index (before English became the default): now a redirect to "./".
LEGACY_REDIRECTS = ["en.html"]
# The beta page exists in English only (no language switch).
BETA_LANG = "en"
BETA_PAGE = "beta.html"

# Plain text only (no markup or entities): escape with te() when it goes into HTML.
TEXT = {
    "en": {
        "col_rank": "#", "col_name": "Player", "col_mp": "MP", "col_w": "W", "col_d": "D",
        "col_l": "L", "col_gf": "GF", "col_ga": "GA", "col_gd": "GD", "col_pts": "Pts",
        "col_ppm": "Pts/MP", "col_left": "Left", "col_max": "Max",
        "tip_mp": "", "tip_w": "", "tip_d": "", "tip_l": "", "tip_gf": "", "tip_ga": "",
        "tip_gd": "", "tip_pts": "", "tip_ppm": "",
        "tip_left": "Opponents not yet played",
        "tip_max": "Most points still reachable if every remaining match is played",
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "year_offset": 0,
        "tba_text": "TBA",
        "tba_title": "Not played yet — planned to play",
        "ongoing_title": "Match in progress — not yet counted in standings",
        "places_1": "{n} place", "places_n": "{n} places",
        "move_up": "Up {places} since {date}",
        "move_down": "Down {places} since {date}",
        "move_same": "Same rank as {date}",
        "rules": "Rules",
        "description": "Tennis league standings and head-to-head results, updated {date}.",
        "standings": "Standings",
        "forecast": "Weather forecast",
        "forecast_note": "Hourly forecast at the court, from the Thai Meteorological Department.",
        "h2h": "Head-to-Head",
        "snapshot": "Snapshot: {date}",
        "source": "Source: {file}",
        "legend_row": "Each cell is the row player's score",
        "legend_win": "Win", "legend_draw": "Draw", "legend_loss": "Loss",
        "legend_tba": "{tba} = planned, not played yet",
        "legend_ongoing": "In progress, not counted yet",
        "legend_tap": "Tap a score to replay",
        "theme_toggle": "Toggle dark mode",
        "menu": "Menu", "menu_beta": "Beta view", "menu_book": "Session card",
        "menu_emoji": "Emoji maker", "menu_3d": "3D court", "menu_saver": "Screen saver",
        "menu_game": "Tennis game",
        "lang_toggle": "Language",
        "axis_ATTACK": "ATTACK", "axis_DOMINANCE": "DOMINANCE", "axis_FORM": "FORM",
        "axis_DEFENSE": "DEFENSE", "axis_CLUTCH": "CLUTCH", "axis_MOVEMENT": "MOVEMENT",
        "radar_label": "Player insights: {scores}",
        "compare_with": "Compare with",
        "choose_player": "Choose player…",
        "tile_mp": "MP", "tile_pts": "PTS", "tile_ppm": "PTS/MP", "tile_sets": "SETS W–L",
        "tile_close": "CLOSE", "tile_gf": "GF", "tile_ga": "GA", "tile_gd": "GD",
        "tile_rank": "RANK", "wdl": "W–D–L",
        "w": "W", "d": "D", "l": "L",
        "record": "{w}W{sep}{d}D{sep}{l}L",
        "since": "Since {date}",
        "in_progress": "in progress",
        "no_matches": "No matches played yet.",
        "close": "Close",
        "player_insights": "Player Insights",
        "insights_sub": "Season to date · scores out of 10",
        "results": "Results",
        "share_card": "Share card image",
        "compare": "Compare",
        "share_compare": "Share compare image",
        "match_replay": "Match replay",
        "tap_to_skip": "TAP TO SKIP",
        "classic_view": "Classic view",
        "mp_count": "{n} MP",
        "wins": "Wins", "draws": "Draws", "losses": "Losses",
        "games_bar": "Games for {gf}, against {ga}",
        "game_diff": "Game difference",
        "pts_small": "PTS",
        "ppm_suffix": "{ppm}/MP",
        "ppm_title": "Points per match played",
        "beta_suffix": "Beta",
        "progress": "{done} / {total} matches played ({pct}%)",
        "still_to_play": "Still to play",
        "max_possible": "Max possible: {n} pts if every remaining match is played",
        "all_played": "Every opponent played.",
        "left_max": "{left} left · max {max}",
        "latest_title": "Latest results",
        "latest_none": "No new results since {date}.",
        "latest_moves": "Rank moves",
        "rank_history": "Rank history",
        "rank_history_label": "Rank by snapshot: {points}",
        "rank_point": "{date} #{rank}",
        "rank_chart_label": "Rank history for every player. Latest: {latest}",
        "rank_chart_hint": "Hover or tap a line to highlight it. Click to open the player card.",
        "podium_perfect": "{name} has won all {n} matches",
        "podium_leads": "{name} leads the league",
        "podium_gap": "+{n} pts over {name}",
        "podium_level": "Level on points with {name}",
        "podium_games": "Games won–lost: {gf}–{ga}",
        "race": "Title race",
        "race_note_1": "1 player can still reach {name}'s current {pts} points.",
        "race_note_n": "{n} players can still reach {name}'s current {pts} points.",
        "race_now": "Points now",
        "race_max": "Max if every remaining match is played and won",
        "race_mark": "{name} now ({pts})",
    },
    "th": {
        "col_rank": "#", "col_name": "ผู้เล่น", "col_mp": "แข่ง", "col_w": "ชนะ", "col_d": "เสมอ",
        "col_l": "แพ้", "col_gf": "ได้", "col_ga": "เสีย", "col_gd": "ผลต่าง", "col_pts": "แต้ม",
        "col_ppm": "แต้ม/นัด", "col_left": "เหลือ", "col_max": "สูงสุด",
        "tip_mp": "จำนวนนัดที่แข่ง", "tip_w": "", "tip_d": "", "tip_l": "",
        "tip_gf": "เกมที่ได้", "tip_ga": "เกมที่เสีย", "tip_gd": "ผลต่างเกม",
        "tip_pts": "แต้มรวม", "tip_ppm": "แต้มเฉลี่ยต่อนัด",
        "tip_left": "คู่แข่งที่ยังไม่ได้แข่ง",
        "tip_max": "แต้มสูงสุดที่ยังทำได้ ถ้าแข่งครบทุกนัดที่เหลือ",
        "months": ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
                   "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."],
        "year_offset": 543,
        "tba_text": "รอแข่ง",
        "tba_title": "ยังไม่ได้แข่ง — มีนัดไว้แล้ว",
        "ongoing_title": "กำลังแข่ง — ยังไม่นับในตารางคะแนน",
        "places_1": "{n} อันดับ", "places_n": "{n} อันดับ",
        "move_up": "ขึ้น {places} ตั้งแต่ {date}",
        "move_down": "ลง {places} ตั้งแต่ {date}",
        "move_same": "อันดับเท่าเดิมกับ {date}",
        "rules": "กติกา",
        "description": "ตารางคะแนนและผลการพบกันของลีกเทนนิส อัปเดต {date}",
        "standings": "ตารางคะแนน",
        "forecast": "พยากรณ์อากาศ",
        "forecast_note": "พยากรณ์อากาศรายชั่วโมงบริเวณสนาม จากกรมอุตุนิยมวิทยา",
        "h2h": "ผลการพบกัน",
        "snapshot": "ข้อมูล ณ {date}",
        "source": "ที่มา: {file}",
        "legend_row": "สกอร์ในแต่ละช่องเป็นของผู้เล่นในแถว",
        "legend_win": "ชนะ", "legend_draw": "เสมอ", "legend_loss": "แพ้",
        "legend_tba": "{tba} = นัดไว้ ยังไม่ได้แข่ง",
        "legend_ongoing": "กำลังแข่ง ยังไม่นับคะแนน",
        "legend_tap": "แตะสกอร์เพื่อดูรีเพลย์",
        "theme_toggle": "สลับโหมดมืด",
        "menu": "เมนู", "menu_beta": "หน้าเบต้า", "menu_book": "การ์ดนัดเล่น",
        "menu_emoji": "สร้างอีโมจิ", "menu_3d": "คอร์ต 3 มิติ", "menu_saver": "สกรีนเซฟเวอร์",
        "menu_game": "เกมเทนนิส",
        "lang_toggle": "ภาษา",
        "axis_ATTACK": "บุก", "axis_DOMINANCE": "เหนือชั้น", "axis_FORM": "ฟอร์ม",
        "axis_DEFENSE": "รับ", "axis_CLUTCH": "ใจนิ่ง", "axis_MOVEMENT": "อันดับขยับ",
        "radar_label": "ค่าพลังผู้เล่น: {scores}",
        "compare_with": "เปรียบเทียบกับ",
        "choose_player": "เลือกผู้เล่น…",
        "tile_mp": "แข่ง", "tile_pts": "แต้ม", "tile_ppm": "แต้ม/นัด", "tile_sets": "เซต ชนะ–แพ้",
        "tile_close": "เซตสูสี", "tile_gf": "ได้", "tile_ga": "เสีย", "tile_gd": "ผลต่าง",
        "tile_rank": "อันดับ", "wdl": "ชนะ–เสมอ–แพ้",
        "w": "ช", "d": "ส", "l": "พ",
        "record": "ชนะ {w}{sep}เสมอ {d}{sep}แพ้ {l}",
        "since": "ตั้งแต่ {date}",
        "in_progress": "กำลังแข่ง",
        "no_matches": "ยังไม่มีผลการแข่งขัน",
        "close": "ปิด",
        "player_insights": "ค่าพลังผู้เล่น",
        "insights_sub": "ตลอดฤดูกาล · คะแนนเต็ม 10",
        "results": "ผลการแข่งขัน",
        "share_card": "แชร์รูปการ์ด",
        "compare": "เปรียบเทียบ",
        "share_compare": "แชร์รูปเปรียบเทียบ",
        "match_replay": "รีเพลย์การแข่งขัน",
        "tap_to_skip": "แตะเพื่อข้าม",
        "classic_view": "มุมมองคลาสสิก",
        "mp_count": "{n} นัด",
        "wins": "ชนะ", "draws": "เสมอ", "losses": "แพ้",
        "games_bar": "ได้ {gf} เกม เสีย {ga} เกม",
        "game_diff": "ผลต่างเกม",
        "pts_small": "แต้ม",
        "ppm_suffix": "{ppm}/นัด",
        "ppm_title": "แต้มเฉลี่ยต่อนัด",
        "beta_suffix": "เบต้า",
        "progress": "แข่งไปแล้ว {done} / {total} นัด ({pct}%)",
        "still_to_play": "นัดที่เหลือ",
        "max_possible": "แต้มสูงสุดที่ทำได้: {n} แต้ม ถ้าแข่งครบทุกนัดที่เหลือ",
        "all_played": "แข่งครบทุกคู่แล้ว",
        "left_max": "เหลือ {left} · สูงสุด {max}",
        "latest_title": "ผลล่าสุด",
        "latest_none": "ไม่มีผลใหม่ตั้งแต่ {date}",
        "latest_moves": "อันดับที่ขยับ",
        "rank_history": "ประวัติอันดับ",
        "rank_history_label": "อันดับในแต่ละรอบข้อมูล: {points}",
        "rank_point": "{date} อันดับ {rank}",
        "rank_chart_label": "ประวัติอันดับของผู้เล่นทุกคน ล่าสุด: {latest}",
        "rank_chart_hint": "ชี้หรือแตะเส้นเพื่อไฮไลต์ คลิกเพื่อเปิดการ์ดผู้เล่น",
        "podium_perfect": "{name} ชนะครบทั้ง {n} นัด",
        "podium_leads": "{name} นำเป็นจ่าฝูง",
        "podium_gap": "นำ {name} อยู่ {n} แต้ม",
        "podium_level": "แต้มเท่ากับ {name}",
        "podium_games": "เกมได้–เสีย: {gf}–{ga}",
        "race": "ลุ้นแชมป์",
        "race_note_1": "ยังมี 1 คนที่ทำแต้มถึง {pts} แต้มปัจจุบันของ {name} ได้",
        "race_note_n": "ยังมี {n} คนที่ทำแต้มถึง {pts} แต้มปัจจุบันของ {name} ได้",
        "race_now": "แต้มตอนนี้",
        "race_max": "สูงสุด ถ้าแข่งครบและชนะทุกนัดที่เหลือ",
        "race_mark": "{name} ตอนนี้ ({pts})",
    },
}


def t(lang, key, **kw):
    value = TEXT[lang][key]
    return value.format(**kw) if kw else value


def te(lang, key, **kw):
    """t(), HTML-escaped: use this wherever a string lands in markup or an attribute."""
    return html.escape(t(lang, key, **kw))


def record_text(row, lang, sep=" · "):
    """W/D/L line, e.g. `2W · 1D · 0L` or `ชนะ 2 · เสมอ 1 · แพ้ 0`."""
    return t(lang, "record", w=row["w"], d=row["d"], l=row["l"], sep=sep)


def outcome_letter(outcome, lang):
    """Single-letter chip for a win/draw/loss outcome, `?` when unknown."""
    return t(lang, outcome[0]) if outcome else "?"


def find_latest_snapshot(csv_dir):
    candidates = [p for p in csv_dir.glob("*.csv") if SNAPSHOT_RE.match(p.name)]
    if not candidates:
        raise SystemExit(f"No snapshot CSVs (YYYYMMDD.csv) found in {csv_dir}")
    return max(candidates, key=lambda p: p.name)


def find_previous_snapshot(csv_dir, latest):
    """The snapshot just before `latest` (same lexicographic order), or None."""
    earlier = [
        p
        for p in csv_dir.glob("*.csv")
        if SNAPSHOT_RE.match(p.name) and p.name < latest.name
    ]
    return max(earlier, key=lambda p: p.name) if earlier else None


def load_rank_history(csv_dir):
    """Short date labels for every snapshot (oldest first) and each player's rank in each.

    Display-only. A rank is None where the player is absent or the CSV rank isn't an integer.
    """
    snapshots = sorted(
        (p for p in csv_dir.glob("*.csv") if SNAPSHOT_RE.match(p.name)), key=lambda p: p.name
    )
    labels = [f"{int(p.stem[6:8])}/{int(p.stem[4:6])}" for p in snapshots]
    history = {}
    for i, path in enumerate(snapshots):
        for s in parse_snapshot(path)[0]:
            history.setdefault(s["name"], [None] * len(snapshots))[i] = to_int(s["rank"])
    return labels, history


def parse_snapshot(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    sep_idx = next(
        i for i, row in enumerate(rows) if all(cell.strip() == "" for cell in row)
    )

    standings = []
    for row in rows[1:sep_idx]:
        if all(cell.strip() == "" for cell in row):
            continue
        standings.append(
            {
                "rank": row[0].strip(),
                "name": row[1].strip(),
                "mp": row[2].strip(),
                "w": row[3].strip(),
                "d": row[4].strip(),
                "l": row[5].strip(),
                "gf": row[6].strip(),
                "ga": row[7].strip(),
                "gd": row[8].strip(),
                "pts": row[9].strip(),
                "rules": row[10].strip() if len(row) > 10 else "",
            }
        )

    h2h_header = rows[sep_idx + 1]
    players = [p.strip() for p in h2h_header[1:] if p.strip()]

    grid = {}
    for row in rows[sep_idx + 2 :]:
        if not row or all(cell.strip() == "" for cell in row):
            continue
        row_player = row[0].strip()
        grid[row_player] = {}
        for col_player, raw in zip(players, row[1:]):
            grid[row_player][col_player] = raw.strip()

    standings_names = {s["name"] for s in standings}
    if standings_names != set(players):
        print(
            "warning: standings and head-to-head player lists differ: "
            f"{standings_names.symmetric_difference(players)}",
            file=sys.stderr,
        )

    return standings, players, grid


def classify_cell(raw, row_player, col_player, lang="en"):
    if row_player == col_player:
        return "diag", "", None
    if raw == "":
        return "empty", "", None
    if raw.upper() == "TBA":
        return "tba", t(lang, "tba_text"), t(lang, "tba_title")
    set_count = raw.count(",") + 1
    if set_count < 2:
        return "ongoing", raw, t(lang, "ongoing_title")
    return "result", raw, None


def to_int(value):
    try:
        return int(value)
    except ValueError:
        return None


def compute_rank_moves(standings, prev_standings):
    """Places gained per player since the previous snapshot (positive = moved up).

    Display-only. Players absent from the previous snapshot, or with a
    non-integer rank in either one, get no entry.
    """
    prev_ranks = {s["name"]: to_int(s["rank"]) for s in prev_standings}
    moves = {}
    for s in standings:
        prev, cur = prev_ranks.get(s["name"]), to_int(s["rank"])
        if prev is not None and cur is not None:
            moves[s["name"]] = prev - cur
    return moves


PAIR_STATUS_RANK = {"result": 2, "ongoing": 1}


def pair_status(grid, a, b):
    """Best status of the two mirrored cells for a pair, and the (row, col) cell carrying it."""
    best, best_cell = 0, None
    for row, col in ((a, b), (b, a)):
        cls = classify_cell(grid.get(row, {}).get(col, ""), row, col)[0]
        if PAIR_STATUS_RANK.get(cls, 0) > best:
            best, best_cell = PAIR_STATUS_RANK[cls], (row, col)
    return best, best_cell


def compute_latest_changes(players, grid, prev_grid):
    """Pairs whose match was completed or started since the previous snapshot.

    Display-only. Each change is shown from one player's cell, as-is: a
    completed match from the winner's row when its mirror is also completed.
    """
    changes = []
    for i, a in enumerate(players):
        for b in players[i + 1:]:
            status, cell = pair_status(grid, a, b)
            if status <= pair_status(prev_grid, a, b)[0]:
                continue
            row, col = cell
            text = grid[row][col]
            outcome = cell_outcome(text) if status == PAIR_STATUS_RANK["result"] else ""
            mirror = grid.get(col, {}).get(row, "")
            if outcome == "loss" and classify_cell(mirror, col, row)[0] == "result":
                row, col, text, outcome = col, row, mirror, cell_outcome(mirror)
            kind = "result" if status == PAIR_STATUS_RANK["result"] else "ongoing"
            changes.append({"kind": kind, "a": row, "b": col, "text": text, "outcome": outcome})
    changes.sort(key=lambda c: c["kind"] != "result")
    return changes


def format_pts_per_match(row):
    """Display-only points per match played; an en dash when there is no MP yet."""
    pts, mp = to_int(row["pts"]), to_int(row["mp"])
    if pts is None or not mp:
        return "–"
    return f"{pts / mp:.2f}"


def format_max_points(row, stats):
    pts = to_int(row["pts"])
    return "–" if pts is None else str(pts + POINTS_PER_WIN * len(stats["remaining"]))


def render_league_progress(players, grid, lang):
    pairs = [(a, b) for i, a in enumerate(players) for b in players[i + 1:]]
    done = sum(
        1 for a, b in pairs
        if "result" in (
            classify_cell(grid.get(a, {}).get(b, ""), a, b)[0],
            classify_cell(grid.get(b, {}).get(a, ""), b, a)[0],
        )
    )
    total = len(pairs)
    pct = round(done / total * 100)
    return (
        f'    <div class="league-progress"><span>{te(lang, "progress", done=done, total=total, pct=pct)}</span>'
        f'<i class="lp-bar" role="presentation"><i style="width:{pct}%"></i></i></div>\n'
    )


def _court_svg():
    """Decorative tennis court in perspective, seen from behind the near baseline."""
    def pt(x, y):  # metres from the centre of the near baseline -> viewBox units
        depth = y + 12.5
        return f"{300 + 660 * x / depth:.1f} {6294 / depth - 103.5:.1f}"

    def path(*points):
        return "M" + "L".join(pt(x, y) for x, y in points)

    length, net = 23.77, 11.885
    dbl, sgl, service = 5.485, 4.115, 6.4
    lines = [
        path((-dbl, 0), (-dbl, length), (dbl, length), (dbl, 0)) + "Z",
        path((-sgl, 0), (-sgl, length)), path((sgl, 0), (sgl, length)),
        path((-sgl, net - service), (sgl, net - service)),
        path((-sgl, net + service), (sgl, net + service)),
        path((0, net - service), (0, net + service)),
    ]
    left, right = pt(-dbl - 0.9, net).split(), pt(dbl + 0.9, net).split()
    top = float(left[1]) - 28
    return (
        '<svg class="pd-court" viewBox="0 0 600 400" preserveAspectRatio="none" '
        'aria-hidden="true" focusable="false">'
        f'<path class="pd-surface" d="{lines[0]}"/>'
        f'<path class="pd-lines" d="{"".join(lines)}"/>'
        f'<path class="pd-net" d="M{left[0]} {left[1]}V{top:.1f}H{right[0]}V{right[1]}Z"/>'
        f'<path class="pd-tape" d="M{left[0]} {top:.1f}H{right[0]}"/>'
        "</svg>"
    )


def render_podium(standings, lang):
    """Hero: the first three standings rows on a podium. Display-only, CSV values verbatim."""
    top = standings[:3]
    pts = [to_int(row["pts"]) for row in top]
    if len(top) < 3 or None in pts or pts[0] == 0:
        return ""
    leader, second = top[0], top[1]
    name = leader["name"]
    if to_int(leader["mp"]) == to_int(leader["w"]) and to_int(leader["mp"]) > 1:
        headline = te(lang, "podium_perfect", name=name, n=leader["mp"])
    else:
        headline = te(lang, "podium_leads", name=name)
    gap = pts[0] - pts[1]
    gap_text = (
        te(lang, "podium_gap", n=gap, name=second["name"]) if gap > 0
        else te(lang, "podium_level", name=second["name"])
    )
    steps = "".join(
        f'<li class="pd-{place}"><a class="player-link" href="#{player_slug(row["name"])}">'
        f'{render_player_emoji(row["name"], 96, 128)}'
        f'<span class="pd-name">{html.escape(row["name"])}</span>'
        f'<span class="pd-step"><b class="pd-rank">{html.escape(row["rank"])}</b>'
        f'<span class="pd-pts">{html.escape(row["pts"])} <small>{te(lang, "col_pts")}</small></span>'
        f'<span class="pd-wdl">{html.escape("–".join((row["w"], row["d"], row["l"])))}'
        f'<small>{te(lang, "wdl")}</small></span></span></a></li>'
        for place, row in enumerate(top, 1)
    )
    return (
        '  <section class="podium">\n'
        f'    <div class="pd-text"><h2>{headline}</h2>'
        f'<p>{gap_text}</p>'
        f'<p>{te(lang, "podium_games", gf=leader["gf"], ga=leader["ga"])}</p></div>\n'
        f'    <div class="pd-stage">{_court_svg()}<ol>{steps}</ol></div>\n'
        "  </section>\n"
    )


def render_title_race(standings, player_data, lang):
    """One bar per player: CSV points (solid) up to format_max_points() (faded).

    The marker is the leader's current points; a player whose max is below it is
    dimmed. Display-only, never feeds standings.
    """
    rows = []
    for row in standings:
        pts, most = to_int(row["pts"]), to_int(format_max_points(row, player_data[row["name"]][0]))
        if pts is not None and most is not None:
            rows.append((row["name"], pts, most))
    if len(rows) < 2:
        return ""
    leader, lead, _ = max(rows, key=lambda r: r[1])
    scale = max(most for _, _, most in rows)
    if lead <= 0 or scale <= 0:
        return ""

    def pct(n):
        return f"{max(n, 0) / scale * 100:.2f}%"

    items = []
    chasers = 0
    for name, pts, most in rows:
        out = most < lead
        chasers += name != leader and not out
        items.append(
            ('<li class="out">' if out else "<li>") +
            f'{render_player_link(name, emoji=True)}'
            f'<span class="tr-track" aria-hidden="true"><i class="tr-max" style="width:{pct(most)}"></i>'
            f'<i class="tr-now" style="width:{pct(pts)}"></i></span>'
            f'<span class="tr-val" title="{te(lang, "max_possible", n=most)}"><b>{pts}</b> → {most}</span></li>'
        )
    key = "race_note_1" if chasers == 1 else "race_note_n"
    return (
        '  <section class="title-race">\n'
        f'    <h2>{te(lang, "race")}</h2>\n'
        f'    <p class="standings-note">{te(lang, key, n=chasers, name=leader, pts=lead)}</p>\n'
        f'    <ol style="--lead:{pct(lead)}">{"".join(items)}</ol>\n'
        '    <p class="h2h-legend">'
        f'<span class="lg-item"><i class="lg-sw tr-now"></i>{te(lang, "race_now")}</span>'
        f'<span class="lg-item"><i class="lg-sw tr-max"></i>{te(lang, "race_max")}</span>'
        f'<span class="lg-item"><i class="tr-mark"></i>{te(lang, "race_mark", name=leader, pts=lead)}</span></p>\n'
        "  </section>\n"
    )


def render_rank_move(delta, prev_label, lang):
    places = t(lang, "places_1" if abs(delta) == 1 else "places_n", n=abs(delta))
    if delta > 0:
        cls, text, title = "up", f"▲{delta}", t(lang, "move_up", places=places, date=prev_label)
    elif delta < 0:
        cls, text, title = "down", f"▼{-delta}", t(lang, "move_down", places=places, date=prev_label)
    else:
        cls, text, title = "same", "–", t(lang, "move_same", date=prev_label)
    return (
        f'<span class="rank-move {cls}" title="{html.escape(title)}" '
        f'aria-label="{html.escape(title)}">{text}</span>'
    )


def col_class(key, numeric):
    """Per-column class (`col-pts`, ...) for sticky/hidden/emphasised standings columns."""
    return f"col-{key} num" if numeric else f"col-{key}"


def render_standings_table(standings, player_data, lang, moves=None, prev_label=None):
    def th(key, numeric):
        tip = TEXT[lang].get(f"tip_{key}")
        attrs = f' class="{col_class(key, numeric)}"' + (f' title="{html.escape(tip)}"' if tip else "")
        return f"<th{attrs}>{te(lang, 'col_' + key)}</th>"

    thead_cells = "".join(th(key, numeric) for key, numeric in STANDINGS_COLUMNS)

    body_rows = []
    for row_data in standings:
        stats = player_data[row_data["name"]][0]
        values = {
            **row_data,
            "ppm": format_pts_per_match(row_data),
            "left": str(len(stats["remaining"])),
            "max": format_max_points(row_data, stats),
        }
        cells = []
        for key, numeric in STANDINGS_COLUMNS:
            value = html.escape(values[key])
            if key == "name":
                value = render_player_link(row_data["name"], emoji=True, size=36)
            if key == "rank" and moves and row_data["name"] in moves:
                value += " " + render_rank_move(moves[row_data["name"]], prev_label, lang)
            cells.append(f'<td class="{col_class(key, numeric)}">{value}</td>')
        body_rows.append(f"<tr>{''.join(cells)}</tr>")

    return (
        '<table class="standings">\n'
        f"<thead><tr>{thead_cells}</tr></thead>\n"
        f"<tbody>{''.join(body_rows)}</tbody>\n"
        "</table>"
    )


def render_rules_section(standings, lang, section_class=None):
    items = [s for s in standings if s["rules"]]
    if not items:
        return ""

    list_items = "".join(
        f'<li><span class="badge">{html.escape(s["rules"].replace("📌", "").strip())}</span></li>'
        for s in items
    )

    section_attr = f' class="{section_class}"' if section_class else ""
    return (
        f"  <section{section_attr}>\n"
        f"    <h2>{te(lang, 'rules')}</h2>\n"
        f'    <ul class="rules-list">{list_items}</ul>\n'
        "  </section>\n"
    )


def render_latest_results(changes, moves, prev_label, lang, linked=frozenset(), section_class=None):
    if prev_label is None:
        return ""

    def name(n):
        return render_player_link(n) if n in linked else html.escape(n)

    items = []
    for c in changes:
        if c["kind"] == "result":
            chip = f'<span class="chip {c["outcome"]}">{html.escape(outcome_letter(c["outcome"], lang))}</span>'
            score = html.escape(c["text"])
        else:
            chip = '<span class="chip live">•</span>'
            score = f'{html.escape(c["text"])} <em>{te(lang, "in_progress")}</em>'
        items.append(
            f'<li class="{c["kind"]}">{chip}<span class="who">{name(c["a"])}</span>'
            f'<span class="score">{score}</span><span class="who">{name(c["b"])}</span></li>'
        )
    body = (
        f'    <ul class="latest-list">{"".join(items)}</ul>\n' if items
        else f'    <p class="latest-none">{te(lang, "latest_none", date=prev_label)}</p>\n'
    )

    moved = [(n, d) for n, d in (moves or {}).items() if d]
    if moved:
        moved.sort(key=lambda m: -m[1])
        body += (
            f'    <p class="latest-moves">{te(lang, "latest_moves")}: '
            + " · ".join(f"{name(n)} {render_rank_move(d, prev_label, lang)}" for n, d in moved)
            + "</p>\n"
        )

    section_cls = " ".join(filter(None, ["latest", section_class]))
    return (
        f'  <section class="{section_cls}">\n'
        f"    <h2>{te(lang, 'latest_title')}</h2>\n"
        f'    <p class="standings-note">{te(lang, "since", date=prev_label)}</p>\n'
        f"{body}"
        "  </section>\n"
    )


def render_h2h_table(players, grid, lang, linked=frozenset()):
    def name_cell(p):
        return render_player_link(p, emoji=True) if p in linked else html.escape(p)

    header_cells = "".join(f"<th>{name_cell(p)}</th>" for p in players)

    body_rows = []
    for row_player in players:
        row_cells = [f"<th>{name_cell(row_player)}</th>"]
        for col_player in players:
            raw = grid.get(row_player, {}).get(col_player, "")
            cls, text, title = classify_cell(raw, row_player, col_player, lang)
            title_attr = f' title="{html.escape(title)}"' if title else ""
            inner = html.escape(text)
            if cls in ("result", "ongoing"):
                # Opens the match replay (player-card.js); the cell text stays verbatim.
                inner = (
                    f'<a class="match-link" href="#match-{compare_key(row_player)}'
                    f'-vs-{compare_key(col_player)}">{inner}</a>'
                )
            # Display-only win/draw/loss tint; the text and the standings are untouched.
            outcome = f" {cell_outcome(raw)}" if cls == "result" else ""
            row_cells.append(f'<td class="cell-{cls}{outcome.rstrip()}"{title_attr}>{inner}</td>')
        body_rows.append(f"<tr>{''.join(row_cells)}</tr>")

    return (
        '<table class="h2h">\n'
        f'<thead><tr><th>vs</th>{header_cells}</tr></thead>\n'
        f"<tbody>{''.join(body_rows)}</tbody>\n"
        "</table>"
    )


def render_h2h_legend(lang):
    sw = lambda kind: f'<span class="lg-item"><i class="lg-sw {kind}"></i>{te(lang, "legend_" + kind)}</span>'
    parts = [
        f'<span class="lg-item">{te(lang, "legend_row")}</span>',
        sw("win"), sw("draw"), sw("loss"),
        f'<span class="lg-item"><i class="lg-tba">{te(lang, "tba_text")}</i> '
        f'{html.escape(t(lang, "legend_tba", tba="").strip())}</span>',
        f'<span class="lg-item"><i class="lg-ongoing">\u25CF</i> {te(lang, "legend_ongoing")}</span>',
        f'<span class="lg-item">{te(lang, "legend_tap")}</span>',
    ]
    return f'    <p class="h2h-legend">{"".join(parts)}</p>\n'


def format_snapshot_date(path, lang="en"):
    """`19 Sep 2026` in English; Thai month and Buddhist Era year, `19 ก.ย. 2569`."""
    stem = path.stem  # YYYYMMDD
    year, month, day = int(stem[0:4]), int(stem[4:6]), int(stem[6:8])
    month_name = TEXT[lang]["months"][month - 1]
    return f"{day} {month_name} {year + TEXT[lang]['year_offset']}"


SITE_URL = "https://pj-cup.github.io/"
SITE_TITLE = "PJ Cup Season1"

# Hidden for now; flip to True to render the section again (the code is kept).
SHOW_LATEST_RESULTS = False  # "Latest results" on every page
SHOW_RANK_CHART = False  # all-player "Rank history" section on the index pages


def page_url(lang, page):
    """Public URL of a page; the default-language index is the site root."""
    name = LANGS[lang][page]
    return SITE_URL if name == "index.html" else f"{SITE_URL}{name}"


def lang_head(lang, page):
    """`lang`, og:locale, hreflang alternates and the TH/EN switch for one page."""
    alt_links = "".join(
        f'<link rel="alternate" hreflang="{code}" href="{page_url(code, page)}">\n'
        for code in LANGS
    ) + f'<link rel="alternate" hreflang="x-default" href="{page_url(DEFAULT_LANG, page)}">'
    # "./" rather than "index.html", so the default index keeps the site-root URL used everywhere else.
    links = "".join(
        f'<span aria-current="true">{info["label"]}</span>' if code == lang
        else f'<a href="{"./" if info[page] == "index.html" else info[page]}" hreflang="{code}" '
        f'lang="{code}">{info["label"]}</a>'
        for code, info in LANGS.items()
    )
    return {
        "lang": lang,
        "og_locale": LANGS[lang]["locale"],
        "alt_links": alt_links,
        "lang_toggle": (
            f'<nav class="lang-toggle" aria-label="{te(lang, "lang_toggle")}">'
            f"{links}</nav>"
        ),
    }


def render_page(
    lang, standings_html, rules_html, h2h_html, source_path, snapshot_date,
    player_cards="", compare="", league_progress_html="", latest_results="", rank_chart="",
    match_dialog="", podium="", title_race="",
):
    template = Template((TEMPLATE_DIR / "index.html.tmpl").read_text(encoding="utf-8"))
    title = SITE_TITLE
    description = t(lang, "description", date=snapshot_date)
    return template.substitute(
        **lang_head(lang, "index"),
        title=title,
        description=html.escape(description),
        page_url=page_url(lang, "index"),
        image_url=f"{SITE_URL}logo.png",
        l_snapshot=te(lang, "snapshot", date=snapshot_date),
        l_theme_toggle=te(lang, "theme_toggle"),
        l_menu=te(lang, "menu"),
        l_menu_beta=te(lang, "menu_beta"),
        l_menu_book=te(lang, "menu_book"),
        l_menu_emoji=te(lang, "menu_emoji"),
        l_menu_3d=te(lang, "menu_3d"),
        l_menu_saver=te(lang, "menu_saver"),
        l_menu_game=te(lang, "menu_game"),
        l_standings=te(lang, "standings"),
        l_forecast=te(lang, "forecast"),
        l_forecast_note=te(lang, "forecast_note"),
        l_h2h=te(lang, "h2h"),
        l_source=te(lang, "source", file=f"csv/{source_path.name}"),
        h2h_legend=render_h2h_legend(lang),
        league_progress=league_progress_html,
        latest_results=latest_results,
        rank_chart=rank_chart,
        podium=podium,
        title_race=title_race,
        standings_table=standings_html,
        rules_section=rules_html,
        h2h_table=h2h_html,
        player_cards=player_cards,
        compare=compare,
        match_dialog=match_dialog,
    )


SET_SCORE_RE = re.compile(r"(\d+)\s*-\s*(\d+)")


def cell_outcome(raw):
    """Display-only win/draw/loss for a completed cell; never feeds the standings."""
    scores = [(int(a), int(b)) for a, b in SET_SCORE_RE.findall(raw)]
    if not scores:
        return ""
    won = sum(a > b for a, b in scores)
    lost = sum(a < b for a, b in scores)
    return "win" if won > lost else "loss" if lost > won else "draw"


# ---------- player cards (index.html only; all display-only) ----------

# Clockwise from the top of the hexagon.
INSIGHT_AXES = ("ATTACK", "DOMINANCE", "FORM", "DEFENSE", "CLUTCH", "MOVEMENT")
GAMES_PER_SET = 4
POINTS_PER_WIN = 3


def axis_label(axis, lang):
    """Display label for an INSIGHT_AXES key (the keys themselves never change)."""
    return t(lang, f"axis_{axis}")


def player_slug(name):
    return "player-" + (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "x")


def compare_key(name):
    """Player slug without the prefix; compare deep links are #compare-<a>-vs-<b>."""
    return player_slug(name).removeprefix("player-")


EMOJI_DIR = DOCS_DIR / "emojis"  # written by render_emojis.py, not by this build


def render_player_emoji(name, size, src_px):
    """<img> of the player's crew emoji (docs/emojis/<key>-<px>.png), or "" if none.

    `size` is the CSS display size; `src_px` the 1x PNG, with the next size up as 2x.
    alt is empty because the name is always shown next to it.
    """
    key = compare_key(name)
    if not (EMOJI_DIR / f"{key}-{src_px}.png").is_file():
        return ""
    srcset = ""
    if (EMOJI_DIR / f"{key}-{src_px * 2}.png").is_file():
        srcset = f' srcset="emojis/{key}-{src_px * 2}.png 2x"'
    return (
        f'<img class="pe" src="emojis/{key}-{src_px}.png"{srcset} '
        f'width="{size}" height="{size}" alt="" decoding="async">'
    )


def render_player_link(name, emoji=False, size=28):
    img = render_player_emoji(name, size, 64) if emoji else ""
    if img:
        return (
            f'<a class="player-link with-emoji" href="#{player_slug(name)}">'
            f'{img}<span>{html.escape(name)}</span></a>'
        )
    return (
        f'<a class="player-link" href="#{player_slug(name)}">{html.escape(name)}</a>'
    )


def player_match_stats(name, players, grid):
    """Set/game tallies from the player's own head-to-head row (their perspective).

    Only completed cells count; single-set cells are listed as in progress and
    empty/TBA cells are skipped, exactly as classify_cell() decides.
    """
    stats = {
        "sets_w": 0, "sets_l": 0, "games_w": 0, "games_l": 0,
        "close_w": 0, "close_l": 0, "dominant_w": 0,
        "results": [], "ongoing": [], "remaining": [],
    }
    for opp in players:
        cls, text, _ = classify_cell(grid.get(name, {}).get(opp, ""), name, opp)
        if cls not in ("result", "diag"):
            stats["remaining"].append((opp, cls))
        if cls == "ongoing":
            stats["ongoing"].append((opp, text))
        if cls != "result":
            continue
        for a, b in ((int(a), int(b)) for a, b in SET_SCORE_RE.findall(text)):
            stats["games_w"] += a
            stats["games_l"] += b
            if a > b:
                stats["sets_w"] += 1
            elif b > a:
                stats["sets_l"] += 1
            if abs(a - b) == 1:
                stats["close_w" if a > b else "close_l"] += 1
            if a - b >= 3:
                stats["dominant_w"] += 1
        stats["results"].append((opp, text, cell_outcome(text)))
    return stats


def clamp10(value):
    return max(0.0, min(10.0, value))


def compute_player_data(standings, players, grid, moves):
    """{name: (match stats, insight axes)} per standings row; language-independent, so built once."""
    data = {}
    for row in standings:
        stats = player_match_stats(row["name"], players, grid)
        data[row["name"]] = (stats, player_insights(row, stats, (moves or {}).get(row["name"])))
    return data


def player_insights(row, stats, move):
    """Six 0–10 scores in INSIGHT_AXES order; None where there is no data yet."""
    sets = stats["sets_w"] + stats["sets_l"]
    close = stats["close_w"] + stats["close_l"]
    pts, mp = to_int(row["pts"]), to_int(row["mp"])
    scores = {
        "ATTACK": clamp10(stats["games_w"] / sets / GAMES_PER_SET * 10) if sets else None,
        "DEFENSE": clamp10((1 - stats["games_l"] / sets / GAMES_PER_SET) * 10) if sets else None,
        "DOMINANCE": stats["dominant_w"] / sets * 10 if sets else None,
        "CLUTCH": stats["close_w"] / close * 10 if close else None,
        "FORM": clamp10(pts / mp / POINTS_PER_WIN * 10) if pts is not None and mp else None,
        "MOVEMENT": clamp10(5 + move) if move is not None else None,
    }
    return [(axis, scores[axis]) for axis in INSIGHT_AXES]


def format_score(value):
    return "–" if value is None else f"{value:.1f}"


def top_axis(insights):
    """Index of the highest score (first on ties), or None when nothing is scored."""
    scored = [(v, -i) for i, (_, v) in enumerate(insights) if v is not None]
    return -max(scored)[1] if scored else None


def radar_point(cx, cy, radius, i):
    angle = math.radians(-90 + 60 * i)
    return cx + radius * math.cos(angle), cy + radius * math.sin(angle)


def render_radar_svg(insights, lang):
    cx, cy, r, label_r = 190, 180, 95, 114
    top = top_axis(insights)

    def ring(frac):
        return " ".join(
            "{:.1f},{:.1f}".format(*radar_point(cx, cy, r * frac, i)) for i in range(6)
        )

    parts = [
        '<svg class="radar" viewBox="0 0 380 360" role="img" aria-label="'
        + te(lang, "radar_label", scores=", ".join(
            f"{axis_label(a, lang).title()} {format_score(v)}" for a, v in insights
        ))
        + '">',
        f'<polygon class="rg-area" points="{ring(1)}"/>',
    ]
    parts += [f'<polygon class="rg-ring" points="{ring(f)}"/>' for f in (0.25, 0.5, 0.75)]
    for i in range(6):
        x, y = radar_point(cx, cy, r, i)
        parts.append(f'<line class="rg-spoke" x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}"/>')
    parts.append(f'<polygon class="rg-outer" points="{ring(1)}"/>')
    for i in range(6):
        x, y = radar_point(cx, cy, r, i)
        parts.append(f'<circle class="rg-dot" cx="{x:.1f}" cy="{y:.1f}" r="3"/>')
    shape = " ".join(
        "{:.1f},{:.1f}".format(*radar_point(cx, cy, r * (v or 0) / 10, i))
        for i, (_, v) in enumerate(insights)
    )
    parts.append(f'<polygon class="rg-shape" points="{shape}"/>')
    parts.append(f'<circle class="rg-dot" cx="{cx}" cy="{cy}" r="2.5"/>')

    for i, (axis, value) in enumerate(insights):
        x, y = radar_point(cx, cy, label_r, i)
        if i == 0:
            anchor, ly, vy = "middle", y - 30, y - 2
        elif i == 3:
            anchor, ly, vy = "middle", y + 10, y + 38
        else:
            anchor, ly, vy = ("start" if i < 3 else "end"), y - 6, y + 22
        cls = " top" if i == top else ""
        parts.append(
            f'<text class="rg-label{cls}" x="{x:.1f}" y="{ly:.1f}" text-anchor="{anchor}">{axis_label(axis, lang)}</text>'
            f'<text class="rg-value{cls}" x="{x:.1f}" y="{vy:.1f}" text-anchor="{anchor}">{format_score(value)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def rank_scale(n_snapshots, bottom_rank, box):
    """x by snapshot index and y by rank (1 at the top) inside a (w, h, left, right, top, bottom) box."""
    w, h, left, right, top, bottom = box

    def x(i):
        return left + i * (w - left - right) / (n_snapshots - 1)

    def y(rank):
        return top + (rank - 1) * (h - top - bottom) / (bottom_rank - 1)

    return x, y


def rank_segments(ranks, x, y):
    """Polyline point strings for each run of known ranks; a None rank breaks the line."""
    segments, segment = [], []
    for i, r in enumerate(ranks + [None]):
        if r is None:
            if len(segment) > 1:
                segments.append(" ".join(segment))
            segment = []
        else:
            segment.append(f"{x(i):.1f},{y(r):.1f}")
    return segments


def render_rank_history_svg(ranks, labels, n_players, lang):
    known = [(i, r) for i, r in enumerate(ranks) if r is not None]
    if len(known) < 2:
        return ""
    w, h, left, right, top, bottom = box = 320, 130, 30, 30, 14, 26
    bottom_rank = max(n_players, max(r for _, r in known), 2)
    x, y = rank_scale(len(ranks), bottom_rank, box)

    points = ", ".join(t(lang, "rank_point", date=labels[i], rank=r) for i, r in known)
    parts = [
        f'<svg class="rank-history" viewBox="0 0 {w} {h}" role="img" aria-label="'
        + te(lang, "rank_history_label", points=points) + '">'
    ]
    for rank in (1, bottom_rank):
        parts.append(
            f'<line class="rh-grid" x1="{left}" y1="{y(rank):.1f}" x2="{w - right}" y2="{y(rank):.1f}"/>'
            f'<text class="rh-label" x="{left - 6}" y="{y(rank) + 4:.1f}" text-anchor="end">#{rank}</text>'
        )
    parts += [f'<polyline class="rh-line" points="{seg}"/>' for seg in rank_segments(ranks, x, y)]
    last_i, last_r = known[-1]
    for i, r in known:
        cls = " now" if i == last_i else ""
        parts.append(
            f'<circle class="rh-dot{cls}" cx="{x(i):.1f}" cy="{y(r):.1f}" r="{4.5 if cls else 3}">'
            f"<title>{te(lang, 'rank_point', date=labels[i], rank=r)}</title></circle>"
        )
    parts.append(
        f'<text class="rh-now" x="{x(last_i) + 8:.1f}" y="{y(last_r) + 4:.1f}">#{last_r}</text>'
    )
    for i, anchor in ((0, "start"), (len(ranks) - 1, "end")):
        parts.append(
            f'<text class="rh-label" x="{x(i):.1f}" y="{h - 6}" text-anchor="{anchor}">{html.escape(labels[i])}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def render_rank_history_section(history, labels, standings, lang):
    """All players' ranks over every snapshot in one bump chart (index pages only)."""
    if len(labels) < 2:
        return ""
    rows = [(s["name"], history.get(s["name"], [])) for s in standings]
    rows = [(n, ranks) for n, ranks in rows if any(r is not None for r in ranks)]
    if not rows:
        return ""
    bottom_rank = max(max(len(standings), 2), *(r for _, ranks in rows for r in ranks if r is not None))
    w, left, right, top, bottom, row_h = 480, 78, 78, 14, 28, 22
    h = top + bottom + (bottom_rank - 1) * row_h
    box = (w, h, left, right, top, bottom)
    x, y = rank_scale(len(labels), bottom_rank, box)

    latest = ", ".join(f"{s['rank']} {s['name']}" for s in standings)
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="'
        + te(lang, "rank_chart_label", latest=latest) + '">'
    ]
    parts += [
        f'<line class="rc-grid" x1="{left}" y1="{y(r):.1f}" x2="{w - right}" y2="{y(r):.1f}"/>'
        for r in range(1, bottom_rank + 1)
    ]
    for i, anchor in ((0, "start"), (len(labels) - 1, "end")):
        parts.append(
            f'<text class="rc-date" x="{x(i):.1f}" y="{h - 8}" text-anchor="{anchor}">{html.escape(labels[i])}</text>'
        )
    for name, ranks in reversed(rows):
        known = [(i, r) for i, r in enumerate(ranks) if r is not None]
        segments = rank_segments(ranks, x, y)
        (first_i, first_r), (last_i, last_r) = known[0], known[-1]
        group = [f'<a class="player-link rc-player" href="#{player_slug(name)}">']
        group += [f'<polyline class="rc-hit" points="{seg}"/>' for seg in segments]
        group += [f'<polyline class="rc-line" points="{seg}"/>' for seg in segments]
        group += [
            f'<circle class="rc-dot" cx="{x(i):.1f}" cy="{y(r):.1f}" r="4">'
            f"<title>{html.escape(name)} · {te(lang, 'rank_point', date=labels[i], rank=r)}</title></circle>"
            for i, r in known
        ]
        group.append(
            f'<text class="rc-name" x="{x(first_i) - 10:.1f}" y="{y(first_r) + 4:.1f}" text-anchor="end">'
            f"{html.escape(name)} {first_r}</text>"
            f'<text class="rc-name" x="{x(last_i) + 10:.1f}" y="{y(last_r) + 4:.1f}">'
            f"{last_r} {html.escape(name)}</text></a>"
        )
        parts.append("".join(group))
    parts.append("</svg>")
    return (
        '  <section class="rank-chart">\n'
        f"    <h2>{te(lang, 'rank_history')}</h2>\n"
        f'    <p class="standings-note">{te(lang, "rank_chart_hint")}</p>\n'
        f'    {"".join(parts)}\n'
        "  </section>\n"
    )


def format_delta(value):
    return f"+{value}" if value > 0 else ("0" if value == 0 else f"−{-value}")


def render_tiles(tiles, extra_cls=""):
    return f'<div class="pc-tiles{extra_cls}">' + "".join(
        f'<div class="pc-tile"><span>{html.escape(label)}</span><b>{value}</b></div>'
        for label, value in tiles
    ) + "</div>"


def render_compare_picker(name, standings, lang):
    options = "".join(
        f'<option value="{compare_key(s["name"])}">{html.escape(s["name"])}</option>'
        for s in standings if s["name"] != name
    )
    return (
        f'<label class="pc-compare" hidden><span>{te(lang, "compare_with")}</span>'
        f'<select><option value="">{te(lang, "choose_player")}</option>{options}</select></label>'
    )


def render_remaining_block(row, stats, lang):
    if not stats["remaining"]:
        return f'<div class="pc-block"><h4>{te(lang, "still_to_play")}</h4><p class="pc-empty">{te(lang, "all_played")}</p></div>'
    chips = "".join(
        f'<li class="{cls}">{render_player_link(opp)}</li>' for opp, cls in stats["remaining"]
    )
    return (
        f'<div class="pc-block"><h4>{te(lang, "still_to_play")} · {len(stats["remaining"])}</h4>'
        f'<p class="pc-sub">{te(lang, "max_possible", n=format_max_points(row, stats))}</p>'
        f'<ul class="pc-remaining">{chips}</ul></div>'
    )


def render_player_card(
    row, stats, insights, move, prev_row, prev_label, snapshot_date, standings, lang,
    ranks=None, labels=(),
):
    name = row["name"]
    slug = player_slug(name)
    close = stats["close_w"] + stats["close_l"]

    gd = to_int(row["gd"])
    gd_text = format_delta(gd) if gd is not None else row["gd"]
    tiles = [
        (t(lang, "tile_mp"), row["mp"]),
        (t(lang, "tile_pts"), row["pts"]),
        (t(lang, "tile_ppm"), format_pts_per_match(row)),
        (t(lang, "tile_sets"), f'{stats["sets_w"]}–{stats["sets_l"]}'),
        (t(lang, "tile_close"), f'{stats["close_w"]}–{stats["close_l"]}' if close else "–"),
        (t(lang, "tile_gf"), row["gf"]),
        (t(lang, "tile_ga"), row["ga"]),
        (t(lang, "tile_gd"), gd_text),
    ]
    record = record_text(row, lang)
    move_html = render_rank_move(move, prev_label, lang) if move is not None else ""

    since_html = ""
    if prev_row:
        since = []
        prev_rank, cur_rank = to_int(prev_row["rank"]), to_int(row["rank"])
        if prev_rank is not None and cur_rank is not None:
            since.append((t(lang, "tile_rank"), f"{prev_rank}→{cur_rank}"))
        for key, label in (("pts", t(lang, "tile_pts")), ("mp", t(lang, "tile_mp")), ("gd", t(lang, "tile_gd"))):
            cur, prev = to_int(row[key]), to_int(prev_row[key])
            if cur is not None and prev is not None:
                since.append((label, format_delta(cur - prev)))
        if since:
            since_html = (
                f'<div class="pc-block"><h4>{te(lang, "since", date=prev_label)}</h4>'
                + render_tiles([(l, html.escape(v)) for l, v in since], " small")
                + "</div>"
            )

    history_svg = render_rank_history_svg(ranks, labels, len(standings), lang) if ranks else ""
    history_html = (
        f'<div class="pc-block"><h4>{te(lang, "rank_history")}</h4>{history_svg}</div>'
        if history_svg else ""
    )

    items = [
        f'<li><span class="chip {outcome}">{html.escape(outcome_letter(outcome, lang))}</span>'
        f'<span class="opp">{html.escape(opp)}</span><span class="score">{html.escape(text)}</span></li>'
        for opp, text, outcome in stats["results"]
    ] + [
        f'<li class="live"><span class="chip live">•</span><span class="opp">{html.escape(opp)}</span>'
        f'<span class="score">{html.escape(text)} <em>{te(lang, "in_progress")}</em></span></li>'
        for opp, text in stats["ongoing"]
    ]
    results_html = (
        f'<ul class="pc-results">{"".join(items)}</ul>'
        if items else f'<p class="pc-empty">{te(lang, "no_matches")}</p>'
    )

    share = {
        "slug": slug,
        "name": name,
        "rank": row["rank"],
        "move": move,
        "record": record_text(row, lang, "  "),
        "tiles": tiles,
        "axes": [[axis_label(axis, lang), None if v is None else round(v, 1)] for axis, v in insights],
        "top": top_axis(insights),
        "sub": t(lang, "insights_sub"),
        "date": snapshot_date,
        "site": SITE_TITLE,
        "url": SITE_URL.removeprefix("https://").rstrip("/"),
        "page": page_url(lang, "index"),
    }
    share_attr = html.escape(json.dumps(share, ensure_ascii=False, separators=(",", ":")))

    return (
        f'<dialog class="player-card" id="{slug}" aria-labelledby="{slug}-name" data-share="{share_attr}">'
        f'<div class="pc-inner">'
        f'<div class="pc-head"><span class="pc-rank">{html.escape(row["rank"])}</span>'
        f'{render_player_emoji(name, 56, 64)}'
        f'<div class="pc-id"><h3 id="{slug}-name">{html.escape(name)}</h3>'
        f'<p class="pc-record">{html.escape(record)}{move_html}</p></div>'
        f'<a class="pc-close" href="#" aria-label="{te(lang, "close")}">&times;</a></div>'
        + render_tiles([(l, html.escape(v)) for l, v in tiles])
        + f'<div class="pc-block pc-insights"><h4>{te(lang, "player_insights")}</h4>'
        f'<p class="pc-sub">{te(lang, "insights_sub")}</p>{render_radar_svg(insights, lang)}</div>'
        + since_html
        + history_html
        + f'<div class="pc-block"><h4>{te(lang, "results")}</h4>{results_html}</div>'
        + render_remaining_block(row, stats, lang)
        + f'<div class="pc-actions">{render_compare_picker(name, standings, lang)}'
        f'<button class="pc-share" type="button" hidden>{te(lang, "share_card")}</button></div>'
        f"</div></dialog>"
    )


def render_player_cards(
    standings, player_data, moves, prev_standings, prev_label, snapshot_date, lang,
    history=None, labels=(),
):
    prev_rows = {s["name"]: s for s in prev_standings or []}
    cards = [
        render_player_card(
            row, *player_data[row["name"]], (moves or {}).get(row["name"]),
            prev_rows.get(row["name"]), prev_label, snapshot_date, standings, lang,
            (history or {}).get(row["name"]), labels,
        )
        for row in standings
    ]
    return "\n".join(cards)


# ---------- player compare (index.html only; filled in by player-card.js) ----------


def build_compare_data(standings, players, grid, player_data, moves, snapshot_date, lang):
    """Per-player stats + head-to-head cells for any pair, as JSON for the compare dialog."""
    data = {}
    for row in standings:
        name = row["name"]
        move = (moves or {}).get(name)
        stats, insights = player_data[name]
        data[compare_key(name)] = {
            "name": name,
            "rank": row["rank"],
            "move": move,
            "record": record_text(row, lang),
            **{key: to_int(row[key]) for key in ("mp", "w", "d", "l", "pts", "gf", "ga", "gd")},
            "ppm": format_pts_per_match(row),
            **{key: stats[key] for key in ("sets_w", "sets_l", "close_w", "close_l")},
            "axes": [[axis_label(axis, lang), None if v is None else round(v, 1)] for axis, v in insights],
            "top": top_axis(insights),
        }
    h2h = {}
    for a in players:
        for b in players:
            cls, text, _ = classify_cell(grid.get(a, {}).get(b, ""), a, b)
            if cls in ("result", "ongoing"):
                h2h.setdefault(compare_key(a), {})[compare_key(b)] = [cls, text, cell_outcome(text) if cls == "result" else ""]
    return {
        "players": data,
        "h2h": h2h,
        "axes": [axis_label(axis, lang) for axis in INSIGHT_AXES],
        "letters": {o: outcome_letter(o, lang) for o in ("win", "draw", "loss")},
        # Same labels as the card tiles, so the compare rows can't drift from them.
        "labels": {
            **{key: t(lang, "tile_" + key) for key in ("rank", "mp", "pts", "ppm", "sets", "close", "gf", "ga", "gd")},
            "wdl": t(lang, "wdl"),
            "h2h": t(lang, "h2h"),
            "insights": t(lang, "player_insights"),
            "sub": t(lang, "insights_sub"),
        },
        "date": snapshot_date,
        "site": SITE_TITLE,
        "url": SITE_URL.removeprefix("https://").rstrip("/"),
        "page": page_url(lang, "index"),
    }


def render_compare(compare_data, lang):
    payload = json.dumps(compare_data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (
        '<dialog class="player-card compare-card" id="compare" aria-labelledby="compare-title">'
        '<div class="pc-inner">'
        f'<div class="pc-head"><h3 class="cmp-title" id="compare-title">{te(lang, "compare")}</h3>'
        f'<a class="pc-close" href="#" aria-label="{te(lang, "close")}">&times;</a></div>'
        '<div class="cmp-body"></div>'
        f'<div class="pc-actions"><button class="pc-share" type="button" hidden>{te(lang, "share_compare")}</button></div>'
        "</div></dialog>\n"
        f'<script type="application/json" id="compare-data">{payload}</script>'
    )


def render_match_dialog(lang):
    """Empty match-replay dialog; player-card.js fills it from compare-data on demand."""
    return (
        '<dialog class="player-card match-card" id="match" aria-labelledby="match-title">'
        '<div class="pc-inner">'
        f'<div class="pc-head"><h3 class="cmp-title" id="match-title">{te(lang, "match_replay")}</h3>'
        f'<a class="pc-close" href="#" aria-label="{te(lang, "close")}">&times;</a></div>'
        '<div class="mt-body"></div>'
        "</div></dialog>"
    )


def render_title_letters(title):
    return "".join(
        f'<span class="ltr" style="--i:{i}">{"&nbsp;" if ch == " " else html.escape(ch)}</span>'
        for i, ch in enumerate(title)
    )


def render_beta_standings(standings, player_data, lang, moves=None, prev_label=None):
    cards = []
    for i, s in enumerate(standings):
        name = html.escape(s["name"])
        rank = html.escape(s["rank"])
        medal = f" medal-{s['rank']}" if s["rank"] in ("1", "2", "3") else ""
        leader = " leader" if s["rank"] == "1" else ""

        gf, ga = to_int(s["gf"]) or 0, to_int(s["ga"]) or 0
        share = f"{gf / (gf + ga) * 100:.1f}" if gf + ga else "0"
        bar_cls = "bar" if gf + ga else "bar empty"

        gd_text, gd_cls = html.escape(s["gd"]), "zero"
        gd = to_int(s["gd"])
        if gd is not None and gd > 0:
            gd_text, gd_cls = f"+{gd}", "pos"
        elif gd is not None and gd < 0:
            gd_cls = "neg"

        pts = html.escape(s["pts"])
        ppm = format_pts_per_match(s)
        ppm_text = ppm if ppm == "–" else te(lang, "ppm_suffix", ppm=ppm)
        move = render_rank_move(moves[s["name"]], prev_label, lang) if moves and s["name"] in moves else ""
        stats = player_data[s["name"]][0]
        left_text = te(lang, "left_max", left=len(stats["remaining"]), max=format_max_points(s, stats))
        cards.append(
            f'<li class="card{leader}" style="--i:{i}"><div class="inner">'
            f'<span class="rankcol"><span class="rank{medal}">{rank}</span>{move}</span>'
            f'<div class="who"><span class="name">{name}</span>'
            f'<span class="mp">{te(lang, "mp_count", n=s["mp"])}</span></div>'
            f'<div class="pills">'
            f'<span class="pill w" title="{te(lang, "wins")}"><b>{html.escape(s["w"])}</b>{te(lang, "w")}</span>'
            f'<span class="pill d" title="{te(lang, "draws")}"><b>{html.escape(s["d"])}</b>{te(lang, "d")}</span>'
            f'<span class="pill l" title="{te(lang, "losses")}"><b>{html.escape(s["l"])}</b>{te(lang, "l")}</span>'
            f"</div>"
            f'<div class="gfga">'
            f'<div class="{bar_cls}" role="img" aria-label="{te(lang, "games_bar", gf=gf, ga=ga)}">'
            f'<i class="fill" style="--share:{share}"></i></div>'
            f'<span class="nums">{te(lang, "tile_gf")} <b>{html.escape(s["gf"])}</b> · '
            f'{te(lang, "tile_ga")} <b>{html.escape(s["ga"])}</b></span>'
            f"</div>"
            f'<span class="gd {gd_cls}" title="{te(lang, "game_diff")}">{gd_text}</span>'
            f'<span class="pts"><b class="count" data-to="{pts}">{pts}</b><small>{te(lang, "pts_small")}</small>'
            f'<small class="ppm" title="{te(lang, "ppm_title")}">{ppm_text}</small>'
            f'<small class="left" title="{te(lang, "tip_max")}">{left_text}</small></span>'
            f"</div></li>"
        )
    return f'    <ol class="board">{"".join(cards)}</ol>'


def render_beta_h2h(players, grid, lang):
    header_cells = "".join(f"<th>{html.escape(p)}</th>" for p in players)

    body_rows = []
    for r, row_player in enumerate(players):
        row_cells = [f"<th>{html.escape(row_player)}</th>"]
        for c, col_player in enumerate(players):
            raw = grid.get(row_player, {}).get(col_player, "")
            cls, text, title = classify_cell(raw, row_player, col_player, lang)
            title_attr = f' title="{html.escape(title)}"' if title else ""
            inner = html.escape(text)
            if cls == "result":
                outcome = cell_outcome(text)
                if outcome:
                    cls += f" out-{outcome}"
                    inner = (
                        f'<b class="wdl">{html.escape(outcome_letter(outcome, lang))}</b>'
                        f'<span class="sc">{inner}</span>'
                    )
            row_cells.append(
                f'<td class="cell-{cls}" style="--d:{(r + c) * 30}ms"{title_attr}>{inner}</td>'
            )
        body_rows.append(f"<tr>{''.join(row_cells)}</tr>")

    return (
        '<table class="h2h">\n'
        f"<thead><tr><th>vs</th>{header_cells}</tr></thead>\n"
        f"<tbody>{''.join(body_rows)}</tbody>\n"
        "</table>"
    )


def render_beta_page(
    lang, standings, players, grid, player_data, source_path, snapshot_date,
    moves=None, prev_label=None, league_progress_html="", latest_results="",
):
    template = Template((TEMPLATE_DIR / "beta.html.tmpl").read_text(encoding="utf-8"))
    description = t(lang, "description", date=snapshot_date)
    return template.substitute(
        lang=lang,
        og_locale=LANGS[lang]["locale"],
        alt_links="",  # noindex and single-language, so no hreflang alternates
        lang_toggle="",
        title=SITE_TITLE,
        description=html.escape(description),
        page_url=f"{SITE_URL}{BETA_PAGE}",
        image_url=f"{SITE_URL}logo.png",
        l_beta=te(lang, "beta_suffix"),
        l_snapshot=te(lang, "snapshot", date=snapshot_date),
        l_tap_to_skip=te(lang, "tap_to_skip"),
        l_classic_view=te(lang, "classic_view"),
        classic_href="./" if LANGS[lang]["index"] == "index.html" else LANGS[lang]["index"],
        l_standings=te(lang, "standings"),
        l_h2h=te(lang, "h2h"),
        l_source=te(lang, "source", file=f"csv/{source_path.name}"),
        title_letters=render_title_letters(SITE_TITLE),
        league_progress=league_progress_html,
        latest_results=latest_results,
        standings_board=render_beta_standings(standings, player_data, lang, moves, prev_label),
        rules_section=render_rules_section(standings, lang, section_class="reveal"),
        h2h_table=render_beta_h2h(players, grid, lang),
    )


def render_redirect(target):
    """Tiny page that forwards an old URL to `target`, keeping the #hash (player cards, compare)."""
    t_ = html.escape(target)
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{html.escape(SITE_TITLE)}</title>\n<meta name=\"robots\" content=\"noindex\">\n"
        f"<link rel=\"canonical\" href=\"{SITE_URL}\">\n"
        f"<script>location.replace({json.dumps(target)} + location.hash);</script>\n"
        f"<meta http-equiv=\"refresh\" content=\"0; url={t_}\">\n</head>\n"
        f"<body><p><a href=\"{t_}\">{html.escape(SITE_TITLE)}</a></p></body>\n</html>\n"
    )


def main():
    latest = find_latest_snapshot(CSV_DIR)
    print(f"Using latest snapshot: {latest.relative_to(ROOT)}")

    standings, players, grid = parse_snapshot(latest)

    moves, prev_standings, changes = None, None, []
    previous = find_previous_snapshot(CSV_DIR, latest)
    if previous:
        print(f"Comparing ranks with: {previous.relative_to(ROOT)}")
        prev_standings, _, prev_grid = parse_snapshot(previous)
        moves = compute_rank_moves(standings, prev_standings)
        changes = compute_latest_changes(players, grid, prev_grid)

    player_data = compute_player_data(standings, players, grid, moves)
    history_labels, history = load_rank_history(CSV_DIR)

    DOCS_DIR.mkdir(exist_ok=True)
    written = []
    for lang, pages in LANGS.items():
        snapshot_date = format_snapshot_date(latest, lang)
        prev_label = format_snapshot_date(previous, lang) if previous else None

        standings_html = render_standings_table(standings, player_data, lang, moves, prev_label)
        progress_html = render_league_progress(players, grid, lang)
        rules_html = render_rules_section(standings, lang)
        h2h_html = render_h2h_table(players, grid, lang, linked={s["name"] for s in standings})
        player_cards = render_player_cards(
            standings, player_data, moves, prev_standings, prev_label, snapshot_date, lang,
            history, history_labels,
        )
        compare_html = render_compare(
            build_compare_data(standings, players, grid, player_data, moves, snapshot_date, lang), lang
        )
        page_html = render_page(
            lang, standings_html, rules_html, h2h_html, latest, snapshot_date,
            player_cards, compare_html, progress_html,
            render_latest_results(
                changes, moves, prev_label, lang, linked={s["name"] for s in standings}
            ) if SHOW_LATEST_RESULTS else "",
            render_rank_history_section(history, history_labels, standings, lang) if SHOW_RANK_CHART else "",
            render_match_dialog(lang),
            render_podium(standings, lang),
            render_title_race(standings, player_data, lang),
        )

        (DOCS_DIR / pages["index"]).write_text(page_html, encoding="utf-8")
        written.append(pages["index"])
        if lang == BETA_LANG:
            (DOCS_DIR / BETA_PAGE).write_text(
                render_beta_page(
                    lang, standings, players, grid, player_data, latest, snapshot_date, moves,
                    prev_label, progress_html,
                    render_latest_results(changes, moves, prev_label, lang, section_class="reveal")
                    if SHOW_LATEST_RESULTS else "",
                ),
                encoding="utf-8",
            )
            written.append(BETA_PAGE)
    for name in LEGACY_REDIRECTS:
        (DOCS_DIR / name).write_text(render_redirect("./"), encoding="utf-8")
        written.append(name)
    (DOCS_DIR / "beta.css").write_text(
        (TEMPLATE_DIR / "beta.css.tmpl").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (DOCS_DIR / "beta.js").write_text(
        (TEMPLATE_DIR / "beta.js").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (DOCS_DIR / "style.css").write_text(
        (TEMPLATE_DIR / "style.css.tmpl").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (DOCS_DIR / "theme.js").write_text(
        (TEMPLATE_DIR / "theme.js").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (DOCS_DIR / "player-card.js").write_text(
        (TEMPLATE_DIR / "player-card.js").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (DOCS_DIR / "forecast.js").write_text(
        (TEMPLATE_DIR / "forecast.js").read_text(encoding="utf-8"), encoding="utf-8"
    )
    shutil.copyfile(LOGO_SOURCE, DOCS_DIR / "logo.png")
    BOOK_IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name in BOOK_ASSETS:
        shutil.copyfile(ASSETS_DIR / name, BOOK_IMG_DIR / name)

    print(
        f"Wrote {', '.join(str(DOCS_DIR / n) for n in written)}, {DOCS_DIR / 'style.css'}, "
        f"{DOCS_DIR / 'theme.js'}, {DOCS_DIR / 'player-card.js'}, {DOCS_DIR / 'forecast.js'}, {DOCS_DIR / 'logo.png'} (from {LOGO_SOURCE.relative_to(ROOT)})"
    )
    print(f"Copied {len(BOOK_ASSETS)} court images to {BOOK_IMG_DIR}")
    print(f"Players: {len(players)}, standings rows: {len(standings)}")


if __name__ == "__main__":
    main()
