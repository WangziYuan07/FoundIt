"""Item lifecycle: create, read, receive, hand over, report, archive.

Two kinds of pin share one table:
  found -> at_desk -> collected -> archived        (a finder's report)
  lost  -> collected -> archived                   (an owner's lost-item report)
Live on the map: found, at_desk, lost
"""
import hashlib
import secrets
from datetime import datetime, timedelta

from db import get_db

CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"   # no 0/O/1/I
LIVE = ("found", "at_desk", "lost")
KINDS = ("found", "lost")
DESK_NAMES = {}          # filled by app factory; avoids importing config everywhere


def now():
    return datetime.now().replace(microsecond=0)


def iso(dt):
    return dt.isoformat(sep=" ")


def make_code():
    code = ""

    for i in range(6):
        char = secrets.choice(CODE_ALPHABET)
        code = code + char

    return code


def hash_code(code, salt):
    return hashlib.sha256(f"{salt}:{code.strip().upper()}".encode()).hexdigest()


def _log(db, item_id, kind, actor, detail=None):
    db.execute(
        "INSERT INTO events (item_id, kind, actor, at, detail) VALUES (?,?,?,?,?)",
        (item_id, kind, actor, iso(now()), detail),
    )


def create(title, category, note, x, y, desk, found_at, photo=None, photo_hidden=0,
           kind="found"):
    if kind not in KINDS:
        raise ValueError(f"unknown kind: {kind}")
    db = get_db()
    code = make_code()
    salt = secrets.token_hex(8)
    state = "lost" if kind == "lost" else "found"
    if kind == "lost":
        desk = ""                     # an owner's pin does not go to a desk
    cur = db.execute(
        """INSERT INTO items
           (title, category, note, x, y, desk, kind, state, found_at, created_at,
            photo, photo_hidden, code_salt, code_hash)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (title, category, note, x, y, desk, kind, state, iso(found_at), iso(now()),
         photo, photo_hidden, salt, hash_code(code, salt)),
    )
    item_id = cur.lastrowid
    actor = "owner" if kind == "lost" else "finder"
    detail = f"{category} at ({x},{y})" + (f" -> {desk}" if kind == "found" else "")
    _log(db, item_id, "posted", actor, detail)
    db.commit()
    return item_id, code


def get(item_id):
    return get_db().execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()


def check_code(item_id, code):
    row = get(item_id)
    if row is None or not code:
        return False
    return hash_code(code, row["code_salt"]) == row["code_hash"]


def list_live(category=None, desk=None, q=None, limit=500):
    rows = get_db().execute("SELECT * FROM items").fetchall()
    result = []

    for row in rows:

        if row["state"] not in LIVE:
            continue

        if category and category != "all" and row["category"] != category:
            continue

        if desk and desk != "all" and row["desk"] != desk:
            continue

        if q:
            title = row["title"].lower()
            note = (row["note"] or "").lower()

            if q.lower() not in title and q.lower() not in note:
                continue

        result.append(row)

    result.sort(
        key=lambda row: row["created_at"],
        reverse=True
    )

    if limit < 0:
        return result

    return result[:limit]


def count_live():
    row = get_db().execute(
        "SELECT COUNT(*) AS n FROM items WHERE state IN ('found','at_desk','lost')"
    ).fetchone()
    return row["n"]


def by_desk(desk):
    """Both buckets the desk console needs, in one query each."""
    db = get_db()
    incoming = db.execute(
        "SELECT * FROM items WHERE kind = 'found' AND desk = ? AND state = 'found'"
        " ORDER BY created_at DESC", (desk,)
    ).fetchall()
    shelf = db.execute(
        "SELECT * FROM items WHERE kind = 'found' AND desk = ? AND state = 'at_desk'"
        " ORDER BY created_at DESC", (desk,)
    ).fetchall()
    return incoming, shelf


def receive(item_id, desk_id):
    """Desk confirms the item physically arrived."""
    db = get_db()
    row = get(item_id)
    if row is None or row["desk"] != desk_id or row["state"] != "found":
        return False
    db.execute(
        "UPDATE items SET state = 'at_desk', received_at = ? WHERE id = ?", (iso(now()), item_id)
    )
    _log(db, item_id, "received", f"desk:{desk_id}")
    db.commit()
    return True


def handover(item_id, desk_id):
    """Desk confirms the owner collected it. The pin disappears; the row stays."""
    db = get_db()
    row = get(item_id)
    if row is None or row["desk"] != desk_id or row["state"] not in LIVE:
        return False
    db.execute(
        "UPDATE items SET state = 'collected', collected_at = ? WHERE id = ?", (iso(now()), item_id)
    )
    _log(db, item_id, "collected", f"desk:{desk_id}")
    db.commit()
    return True


def report(item_id, reason=None):
    db = get_db()
    if get(item_id) is None:
        return False
    db.execute("UPDATE items SET report_count = report_count + 1 WHERE id = ?", (item_id,))
    db.execute(
        "INSERT INTO reports (item_id, reason, at) VALUES (?,?,?)", (item_id, reason, iso(now()))
    )
    _log(db, item_id, "reported", "visitor", reason)
    db.commit()
    return True


# --- the admin side ---------------------------------------------------------

def reports_queue():
    rows = get_db().execute("SELECT * FROM items").fetchall()
    queue = []

    for row in rows:
        if row["report_count"] > 0 and row["state"] in LIVE:
            queue.append(row)

    queue.sort(
        key=lambda row: (row["report_count"], row["id"]),
        reverse=True
    )

    return queue


def admin_remove(item_id, actor="admin"):
    """Take a pin down from the admin page. Same soft delete as a handover."""
    db = get_db()
    row = get(item_id)
    if row is None or row["state"] not in LIVE:
        return False
    db.execute(
        "UPDATE items SET state = 'collected', collected_at = ? WHERE id = ?", (iso(now()), item_id)
    )
    _log(db, item_id, "collected", actor, "taken down by admin")
    db.commit()
    return True


def dismiss_reports(item_id, actor="admin"):
    """Nothing wrong with it: clear the flag so it leaves the queue."""
    db = get_db()
    if get(item_id) is None:
        return False
    db.execute("UPDATE items SET report_count = 0 WHERE id = ?", (item_id,))
    _log(db, item_id, "reviewed", actor, "kept")
    db.commit()
    return True


def counts():
    rows = get_db().execute(
        "SELECT state, report_count FROM items"
    ).fetchall()

    out = {
        "found": 0,
        "at_desk": 0,
        "lost": 0,
        "collected": 0,
        "archived": 0
    }

    reported = 0

    for row in rows:
        state = row["state"]
        out[state] = out.get(state, 0) + 1

        if row["report_count"] > 0 and state in LIVE:
            reported += 1

    out["live"] = out["found"] + out["at_desk"] + out["lost"]
    out["reported"] = reported

    return out


def archive_stale(days=30, dry_run=False):
    db = get_db()
    cutoff = iso(now() - timedelta(days=days))
    all_rows = db.execute("SELECT * FROM items").fetchall()
    rows = []

    for row in all_rows:
        if row["state"] in LIVE:
            if row["created_at"] < cutoff:
                rows.append(row)
        elif row["state"] == "collected":
            if row["collected_at"] is not None and row["collected_at"] < cutoff:
                rows.append(row)

    ids = []
    for row in rows:
        ids.append(row["id"])

    if dry_run:
        return ids

    for row in rows:
        db.execute(
            "UPDATE items SET state = 'archived', archived_at = ? WHERE id = ?",
            (iso(now()), row["id"])
        )
        _log(db, row["id"], "archived", "system", f"{days} days ({row['state']})")
    db.commit()
    return ids


def purge_photos(days=30, upload_dir=None, private_dir=None, dry_run=False):
    """Delete the image files of long-archived items. The row and the text stay.

    Sensitive categories live in a second folder, so both are swept.
    Returns (items_touched, files_removed, bytes_freed).
    """
    import os
    from pathlib import Path

    db = get_db()
    cutoff = iso(now() - timedelta(days=days))
    rows = db.execute(
        """SELECT id, photo, photo_hidden FROM items
           WHERE state = 'archived' AND photo IS NOT NULL AND archived_at < ?""",
        (cutoff,),
    ).fetchall()
    if not rows:
        return (0, 0, 0)
    if dry_run:
        return (len(rows), 0, 0)

    public = Path(upload_dir) if upload_dir else None
    private = Path(private_dir) if private_dir else None
    files = 0
    freed = 0
    for r in rows:
        base = private if (r["photo_hidden"] and private) else public
        if base and base.is_dir():
            for f in base.glob(f"{r['photo']}-*.jpg"):
                try:
                    size = f.stat().st_size
                    f.unlink()
                    files += 1
                    freed += size
                except OSError:
                    pass
        db.execute("UPDATE items SET photo = NULL WHERE id = ?", (r["id"],))
        _log(db, r["id"], "photo purged", "system", f"{days} days after archiving")
    db.commit()
    return (len(rows), files, freed)


def can_edit(row, hours=None):
    if hours is None:
        from flask import current_app
        hours = current_app.config.get("EDIT_WINDOW_HOURS", 12)
    created = datetime.fromisoformat(row["created_at"])
    return now() - created < timedelta(hours=hours)


def by_photo(base):
    """The row that owns a stored image, found by its file-name prefix."""
    if not base:
        return None
    return get_db().execute("SELECT * FROM items WHERE photo = ? LIMIT 1", (base,)).fetchone()


def to_dict(row, desk_names=None, allow_private=False, private_key=None):
    """One item as the templates and the JSON API want it.

    `photo`/`thumb` stay None for sensitive categories unless the caller is
    allowed to see them (the desk console and the admin queue are). Those URLs
    point at /private/... which checks the key again on every request.
    """
    names = desk_names or DESK_NAMES
    base = row["photo"]
    hidden = bool(row["photo_hidden"])
    photo = thumb = None
    if base and (not hidden or allow_private):
        if hidden:
            q = f"?key={private_key}" if private_key else ""
            photo, thumb = f"/private/{base}-800.jpg{q}", f"/private/{base}-300.jpg{q}"
        else:
            photo, thumb = f"/uploads/{base}-800.jpg", f"/uploads/{base}-300.jpg"
    return {
        "id": row["id"],
        "title": row["title"],
        "category": row["category"],
        "note": row["note"],
        "x": row["x"],
        "y": row["y"],
        "desk": row["desk"],
        "desk_name": names.get(row["desk"], row["desk"]),
        "state": row["state"],
        "kind": row["kind"],
        "found_at": row["found_at"],
        "created_at": row["created_at"],
        "photo_hidden": hidden,
        "report_count": row["report_count"],
        "photo": photo,
        "thumb": thumb,
    }
