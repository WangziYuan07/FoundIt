"""Seed the demo: 60 items on a real-looking campus.

Photos are drawn here with Pillow - flat illustrations, no downloads, nothing
from the internet. Cards and keys get no public photo on purpose.
"""
import colorsys
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageDraw

import models.items as items
from config import DB_PATH, PRIVATE_DIR, SCHEMA_PATH, UPLOAD_DIR
from services.images import strip_and_resize

random.seed(7)
W = H = 1200

# ---------------------------------------------------------------- palettes
OBJECT_COLORS = {
    "Black": (42, 44, 50), "Navy": (38, 56, 90), "Grey": (118, 126, 138),
    "White": (238, 241, 245), "Red": (188, 62, 58), "Green": (62, 124, 84),
    "Blue": (54, 104, 164), "Beige": (198, 178, 148), "Silver": (168, 174, 182),
    "Pink": (198, 118, 138),
}

# ---------------------------------------------------------------- shapes
def _round(d, box, r, fill):
    d.rounded_rectangle(box, radius=r, fill=fill)


def shape_umbrella(d, c):
    d.pieslice([300, 380, 900, 800], 180, 360, fill=c)
    for x in (420, 600, 780):
        d.line([(600, 470), (x, 596)], fill=(255, 255, 255), width=6)
    d.line([(600, 560), (600, 880)], fill=c, width=18)
    d.arc([520, 820, 600, 900], 0, 180, fill=c, width=18)


def shape_bottle(d, c):
    _round(d, (470, 400, 730, 900), 60, c)
    _round(d, (540, 330, 660, 420), 16, c)
    d.rectangle([470, 620, 730, 760], fill=(255, 255, 255))
    d.rectangle([510, 650, 690, 672], fill=c)
    d.rectangle([510, 692, 640, 714], fill=c)


def shape_card(d, c):
    _round(d, (330, 430, 870, 800), 34, c)
    d.rectangle([330, 510, 870, 600], fill=(255, 255, 255))
    _round(d, (390, 660, 500, 730), 10, (235, 205, 140))
    d.rectangle([560, 680, 810, 700], fill=(255, 255, 255))
    d.rectangle([560, 716, 730, 736], fill=(255, 255, 255))


def shape_keys(d, c):
    d.ellipse([330, 380, 520, 570], outline=c, width=26)
    d.line([(470, 470), (830, 720)], fill=c, width=26)
    d.line([(760, 690), (760, 780)], fill=c, width=22)
    d.line([(820, 730), (820, 820)], fill=c, width=22)


def shape_phone(d, c):
    _round(d, (430, 260, 770, 940), 60, c)
    _round(d, (466, 320, 734, 880), 24, (246, 248, 250))
    d.rounded_rectangle((560, 288, 640, 310), radius=10, fill=(246, 248, 250))


def shape_bag(d, c):
    d.polygon([(420, 540), (780, 540), (840, 900), (360, 900)], fill=c)
    d.arc([470, 360, 730, 620], 180, 360, fill=c, width=26)
    d.rectangle([360, 640, 840, 690], fill=(255, 255, 255))


def shape_glasses(d, c):
    _round(d, (300, 520, 540, 700), 60, c)
    _round(d, (660, 520, 900, 700), 60, c)
    d.line([(540, 590), (660, 590)], fill=c, width=22)
    d.line([(300, 570), (220, 530)], fill=c, width=18)
    d.line([(900, 570), (980, 530)], fill=c, width=18)


def shape_watch(d, c):
    d.rectangle([530, 300, 670, 460], fill=c)
    d.rectangle([530, 740, 670, 900], fill=c)
    d.ellipse([450, 420, 750, 780], fill=c)
    d.ellipse([500, 470, 700, 730], fill=(246, 248, 250))
    d.line([(600, 520), (600, 620)], fill=c, width=14)
    d.line([(600, 620), (680, 660)], fill=c, width=14)


def shape_book(d, c):
    _round(d, (420, 340, 800, 860), 18, c)
    d.rectangle([420, 340, 500, 860], fill=(255, 255, 255))
    d.rectangle([540, 470, 740, 500], fill=(255, 255, 255))
    d.rectangle([540, 540, 700, 566], fill=(255, 255, 255))


SHAPES = {
    "umbrella": shape_umbrella, "bottle": shape_bottle, "card": shape_card,
    "keys": shape_keys, "phone": shape_phone, "bag": shape_bag,
    "glasses": shape_glasses, "watch": shape_watch, "book": shape_book,
}


def gradient(top, bottom):
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line(
            [(0, y), (W, y)],
            fill=(int(top[0] + (bottom[0] - top[0]) * t),
                  int(top[1] + (bottom[1] - top[1]) * t),
                  int(top[2] + (bottom[2] - top[2]) * t)),
        )
    return img


def render(shape, color):
    """A 'photo': pastel gradient, soft disc, flat object."""
    r, g, b = color
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    top = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.10, 0.985))
    bottom = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.20, 0.90))
    img = gradient(top, bottom)
    d = ImageDraw.Draw(img)
    d.ellipse([210, 210, 990, 990], fill=tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.16, 0.945)))
    SHAPES[shape](d, color)
    return img


# ---------------------------------------------------------------- content
ADJ = ["Black", "Navy", "Grey", "White", "Red", "Green", "Blue", "Beige", "Silver", "Pink"]

NOUNS = [
    ("umbrella", "bag", "umbrella"),
    ("backpack", "bag", "bag"),
    ("tote bag", "bag", "bag"),
    ("water bottle", "other", "bottle"),
    ("glasses case", "other", "glasses"),
    ("notebook", "other", "book"),
    ("mug", "other", "bottle"),
    ("watch", "other", "watch"),
    ("phone", "phone", "phone"),
    ("phone case", "phone", "phone"),
    ("power bank", "phone", "phone"),
    ("earphones", "phone", "phone"),
    ("USB drive", "phone", "phone"),
    ("student card", "card", "card"),
    ("library card", "card", "card"),
    ("canteen card", "card", "card"),
    ("bus card", "card", "card"),
    ("bunch of keys", "key", "keys"),
    ("single key", "key", "keys"),
    ("bike key", "key", "keys"),
]

# building -> (x0, x1, y0, y1, likely desk)
PLACES = [
    ("academic", 95, 295, 128, 205, "e13"),
    ("e13", 395, 630, 122, 176, "e13"),
    ("phd", 730, 915, 122, 176, "phd"),
    ("library", 95, 295, 275, 405, "e13"),
    ("lab", 400, 630, 275, 405, "e13"),
    ("cis", 735, 915, 275, 405, "e13"),
    ("canteen", 95, 275, 490, 585, "h3"),
    ("h3", 95, 275, 660, 752, "h3"),
    ("gym", 400, 630, 490, 625, "h4"),
    ("cafe", 730, 820, 485, 540, "h4"),
    ("h4", 735, 860, 620, 724, "h4"),
]

NOTES = [
    "", "", "", "", "",
    "second floor, by the reading room door",
    "first floor lobby, on the bench",
    "third floor corridor, near the printer",
    "left on a chair in the common room",
    "ground floor, by the vending machine",
    "meeting room 2, on the table",
]


# 60 items: what the map shows, and what it deliberately no longer shows
STATE_QUOTA = (["at_desk"] * 22 + ["found"] * 14 + ["collected"] * 18 + ["archived"] * 6)
random.shuffle(STATE_QUOTA)


def build_rows():
    rows = []
    used = set()
    while len(rows) < 60:
        adj = random.choice(ADJ)
        noun, cat, shape = random.choice(NOUNS)
        title = f"{adj} {noun}"
        if title in used:
            continue
        used.add(title)

        place, x0, x1, y0, y1, pref = random.choice(PLACES)
        x = random.randint(x0, x1)
        y = random.randint(y0, y1)
        desk = pref if random.random() < 0.75 else random.choice(["e13", "h3", "h4", "phd"])

        idx = len(rows)
        state = STATE_QUOTA[idx]

        minutes_ago = random.randint(20, 60 * 24 * 12)
        created = datetime.now().replace(microsecond=0) - timedelta(minutes=minutes_ago)
        rows.append({
            "title": title, "category": cat, "shape": shape, "color": OBJECT_COLORS[adj],
            "x": x, "y": y, "desk": desk, "state": state,
            "note": random.choice(NOTES), "created": created,
        })
    return rows


def main():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    for f in list(UPLOAD_DIR.glob("*.jpg")) + list(PRIVATE_DIR.glob("*.jpg")):
        f.unlink()

    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    con.executescript(Path(SCHEMA_PATH).read_text(encoding="utf-8"))
    con.close()

    rows = build_rows()
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    for i, row in enumerate(rows):
        code = items.make_code()
        salt = "seed"
        photo = None
        hidden = 0
        if row["category"] in ("card", "key"):
            hidden = 1
        else:
            img = render(row["shape"], row["color"])
            files = strip_and_resize(img, base=f"seed{i:03d}", out_dir=UPLOAD_DIR, sizes=(800, 300))
            photo = files[0].rsplit("-", 1)[0]

        created = row["created"]
        received = created + timedelta(minutes=random.randint(20, 300)) if row["state"] in ("at_desk", "collected", "archived") else None
        collected = created + timedelta(hours=random.randint(6, 60)) if row["state"] in ("collected", "archived") else None
        archived = created + timedelta(days=31) if row["state"] == "archived" else None

        cur = con.execute(
            """INSERT INTO items
               (title, category, note, x, y, desk, state, found_at, created_at,
                received_at, collected_at, archived_at, photo, photo_hidden, code_salt, code_hash)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (row["title"], row["category"], row["note"], row["x"], row["y"], row["desk"],
             row["state"], created.isoformat(sep=" "), created.isoformat(sep=" "),
             received.isoformat(sep=" ") if received else None,
             collected.isoformat(sep=" ") if collected else None,
             archived.isoformat(sep=" ") if archived else None,
             photo, hidden, salt, items.hash_code(code, salt)),
        )
        item_id = cur.lastrowid
        con.execute(
            "INSERT INTO events (item_id, kind, actor, at, detail) VALUES (?,?,?,?,?)",
            (item_id, "posted", "finder", created.isoformat(sep=" "), f"{row['category']}"),
        )
        if received:
            con.execute(
                "INSERT INTO events (item_id, kind, actor, at, detail) VALUES (?,?,?,?,?)",
                (item_id, "received", f"desk:{row['desk']}", received.isoformat(sep=" "), None),
            )
        if collected:
            con.execute(
                "INSERT INTO events (item_id, kind, actor, at, detail) VALUES (?,?,?,?,?)",
                (item_id, "collected", f"desk:{row['desk']}", collected.isoformat(sep=" "), None),
            )

    con.commit()
    live = con.execute(
        "SELECT COUNT(*) c FROM items WHERE state IN ('found','at_desk','lost')"
    ).fetchone()["c"]
    print(f"seeded {len(rows)} items, {live} live on the map")
    for state in ("found", "at_desk", "lost", "collected", "archived"):
        n = con.execute("SELECT COUNT(*) c FROM items WHERE state=?", (state,)).fetchone()["c"]
        print(f"  {state:9s} {n}")
    con.close()


if __name__ == "__main__":
    main()
