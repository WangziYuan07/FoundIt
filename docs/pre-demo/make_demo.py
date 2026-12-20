"""Build the single-file offline FoundIt demo.

The output is one HTML file with the map SVG, styles, photos and the demo
items inside it. It needs no Python, no server and no network: open it in a
browser. The demo database is read from the ``--db`` argument; the lost-item
pins (blue) are added by this script.

For the pre presentation the live map is deliberately curated to ten pins
inside campus buildings: eight finder items and two owner reports. Collected
and archived records are kept so the desk and admin views still show history.

Usage:
    python docs/pre-demo/make_demo.py --db path\\to\\foundit.db ^
        --uploads path\\to\\uploads --out path\\to\\foundit-demo.html
"""
import argparse
import base64
import json
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT))

from config import CATEGORIES, DESKS  # noqa: E402

ITEM_KEYS = [
    "id", "title", "category", "note", "x", "y", "desk", "kind", "state",
    "found_at", "created_at", "received_at", "collected_at", "archived_at",
    "photo_hidden", "report_count",
]

# Owner pins: no desk, photo optional. They live on the map next to the
# finder pins so the demo can show both colours.
LOST_PINS = [
    ("Lost blue scarf", "bag",
     "Blue plaid scarf, left on a bench outside the library.",
     722, 244, "2026-12-15 14:20:00"),
    ("Lost silver earphones", "other",
     "White charging case with a small sticker on the back.",
     632, 162, "2026-12-16 08:05:00"),
]

# The pre demo shows a small, legible set of live pins. Non-live records stay
# in the snapshot because they back the admin counts and the queue history.
KEEP_LIVE = {1, 8, 11, 12, 14, 19, 29, 44, 61, 62}

# x,y values are inside the campus.svg building hit areas. The locations are
# where an item was found or reported, not the desk that is storing it.
PIN_SPOTS = {
    1: (460, 460),    # Auditorium
    8: (190, 650),    # PhD residence
    11: (600, 545),   # Engineering Building
    12: (482, 288),   # E13 Lecture Center
    14: (347, 357),   # Library
    19: (520, 580),   # Science Building
    29: (270, 490),   # Life Sciences Building
    44: (613, 438),   # Research Center
    61: (722, 244),   # Student Center
    62: (632, 162),   # Laboratory Training
}


def image_data_url(path):
    if not path.is_file():
        return None
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def find_photo(base, size, folders):
    for folder in folders:
        if folder is None:
            continue
        path = folder / f"{base}-{size}.jpg"
        if path.is_file():
            return path
    return None


def load_items(db_path, uploads, private):
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    columns = {row[1] for row in con.execute("PRAGMA table_info(items)")}
    rows = con.execute("SELECT * FROM items ORDER BY id").fetchall()
    con.close()

    items = []
    for row in rows:
        item = {key: row[key] for key in ITEM_KEYS if key in columns}
        item["kind"] = item.get("kind") or "found"
        item["desk"] = item.get("desk") or ""            # lost pins have no desk
        item["photo_hidden"] = bool(item.get("photo_hidden", 0))
        item["report_count"] = int(item.get("report_count") or 0)

        base = row["photo"] if "photo" in columns else None
        photo = thumb = None
        if base:
            p800 = find_photo(base, 800, (uploads, private))
            p300 = find_photo(base, 300, (uploads, private))
            photo = image_data_url(p800 or p300)
            thumb = image_data_url(p300 or p800)
        item["photo"] = photo
        item["thumb"] = thumb
        items.append(item)

    next_id = max([it["id"] for it in items] or [0]) + 1
    for title, category, note, x, y, stamp in LOST_PINS:
        items.append({
            "id": next_id, "title": title, "category": category, "note": note,
            "x": x, "y": y, "desk": "", "kind": "lost", "state": "lost",
            "found_at": stamp, "created_at": stamp,
            "received_at": None, "collected_at": None, "archived_at": None,
            "photo_hidden": False, "report_count": 0,
            "photo": None, "thumb": None,
        })
        next_id += 1

    live_states = ("found", "at_desk", "lost")
    items = [it for it in items if it["state"] not in live_states or it["id"] in KEEP_LIVE]
    for item in items:
        if item["id"] in PIN_SPOTS:
            item["x"], item["y"] = PIN_SPOTS[item["id"]]

    items.sort(key=lambda it: it["id"])
    return items


def read_text(path):
    return path.read_text(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Build the single-file offline FoundIt demo")
    ap.add_argument("--db", required=True, help="SQLite database with the demo items")
    ap.add_argument("--uploads", required=True, help="folder with the public seed photos")
    ap.add_argument("--private", default=None, help="folder with private photos (optional)")
    ap.add_argument("--out", required=True, help="output HTML file")
    args = ap.parse_args()

    db_path = Path(args.db).resolve()
    uploads = Path(args.uploads).resolve()
    private = Path(args.private).resolve() if args.private else uploads.parent / "private_uploads"
    out_path = Path(args.out).resolve()

    items = load_items(db_path, uploads, private)

    css = (
        read_text(PROJECT / "static" / "css" / "app.css") + "\n" +
        read_text(PROJECT / "static" / "css" / "admin.css") + "\n" +
        read_text(HERE / "demo-style.css")
    )
    js = read_text(HERE / "demo-app.js")
    svg = read_text(PROJECT / "static" / "svg" / "campus.svg")
    icons = read_text(PROJECT / "templates" / "_icons.html")
    icons = re.sub(r"\{#.*?#\}", "", icons, flags=re.S)

    assert "</style" not in css.lower(), "CSS would close the style tag"
    assert "</script" not in js.lower(), "JS would close the script tag"

    payload = {
        "desks": [
            {key: desk[key] for key in ("id", "name", "short", "open")}
            for desk in DESKS
        ],
        "categories": [list(item) for item in CATEGORIES],
        "items": items,
    }
    data_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    data_json = data_json.replace("<", "\\u003c")       # safe inside <script>

    html = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#014A8F">
<title>FoundIt · offline demo</title>
<style>
__CSS__
</style>
</head>
<body>
<noscript>This demo needs JavaScript. Please open it in a browser with JavaScript enabled.</noscript>
__ICONS__
<div id="app"></div>
<div class="toast" id="toast"></div>
<template id="campusTemplate">__SVG__</template>
<script type="application/json" id="demo-data">__DATA__</script>
<script>
__JS__
</script>
</body>
</html>
"""
    html = (html.replace("__CSS__", css)
                .replace("__ICONS__", icons)
                .replace("__SVG__", svg)
                .replace("__DATA__", data_json)
                .replace("__JS__", js))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8", newline="\n")

    live = sum(1 for it in items if it["state"] in ("found", "at_desk", "lost"))
    print(f"items: {len(items)} ({live} live on the map, "
          f"{sum(1 for it in items if it['kind'] == 'lost')} lost pins)")
    print(f"wrote: {out_path}  ({out_path.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
