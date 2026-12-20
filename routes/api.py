"""JSON API: post an item, read the live pins, report a pin, edit within 12h."""
from datetime import datetime

from flask import Blueprint, current_app, jsonify, request

import models.items as items
from config import CATEGORY_LABEL, DESK_BY_ID
from services.images import ImageError, store

bp = Blueprint("api", __name__, url_prefix="/api")


def _fail(message, code=400):
    return jsonify({"ok": False, "error": message}), code


def _int_in(value, lo, hi):
    try:
        n = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    return n if lo <= n <= hi else None


@bp.get("/items")
def list_items():
    rows = items.list_live(
        category=request.args.get("cat"),
        desk=request.args.get("desk"),
        q=(request.args.get("q") or "").strip() or None,
    )
    return jsonify({"ok": True, "count": len(rows), "items": [items.to_dict(r) for r in rows]})


@bp.get("/items/<int:item_id>")
def get_item(item_id):
    row = items.get(item_id)
    if row is None:
        return _fail("No such item.", 404)
    return jsonify({"ok": True, "item": items.to_dict(row), "state": row["state"]})


@bp.post("/items")
def create_item():
    form = request.form
    title = (form.get("title") or "").strip()
    category = (form.get("category") or "other").strip()
    note = (form.get("note") or "").strip()[:140]
    desk = (form.get("desk") or "").strip()
    kind = (form.get("kind") or "found").strip()
    x = _int_in(form.get("x"), 0, 1000)
    y = _int_in(form.get("y"), 0, 1000)

    if not 2 <= len(title) <= 60:
        return _fail("Give the item a short name (2-60 characters).")
    if category not in CATEGORY_LABEL:
        return _fail("Pick a category.")
    if kind not in ("found", "lost"):
        return _fail("Pick found or lost.")
    if kind == "found" and desk not in DESK_BY_ID:
        return _fail("Pick the desk you are handing it to.")
    if kind == "lost":
        desk = ""
    if x is None or y is None:
        return _fail("Tap the map to mark where you lost it." if kind == "lost"
                     else "Tap the map to mark where you found it.")

    found_at = None
    photo_name = None
    hidden = 0
    exif_time = False

    upload = request.files.get("photo")
    if upload and upload.filename:
        raw = upload.read()
        try:
            result = store(
                raw, category,
                current_app.config["UPLOAD_DIR"],
                current_app.config["PRIVATE_DIR"],
            )
        except ImageError as exc:
            return _fail(str(exc))
        found_at = result["taken_at"]
        exif_time = found_at is not None
        photo_name = result["base"]          # always recorded; photo_hidden says who may see it
        hidden = 1 if result["hidden"] else 0

    if kind == "lost":
        # An owner's photo is usually older than the report; only the report
        # time is definite. Do not pretend its EXIF time is when it was lost.
        found_at = datetime.now().replace(microsecond=0)
    elif found_at is None:
        stamp = (form.get("found_at") or "").strip()
        try:
            found_at = datetime.fromisoformat(stamp) if stamp else datetime.now().replace(microsecond=0)
        except ValueError:
            found_at = datetime.now().replace(microsecond=0)

    item_id, code = items.create(
        title=title, category=category, note=note, x=x, y=y, desk=desk,
        found_at=found_at, photo=photo_name, photo_hidden=hidden, kind=kind,
    )
    return jsonify({
        "ok": True,
        "id": item_id,
        "kind": kind,
        "code": code,
        "url": f"/item/{item_id}",
        "photo_from_exif": exif_time,
    })


@bp.patch("/items/<int:item_id>")
def edit_item(item_id):
    row = items.get(item_id)
    if row is None:
        return _fail("No such item.", 404)
    payload = request.get_json(silent=True) or {}
    if not items.check_code(item_id, payload.get("code", "")):
        return _fail("That manage code does not match.", 403)
    if not items.can_edit(row):
        return _fail("The 12-hour edit window has closed. Ask the desk.", 403)

    title = (payload.get("title") or row["title"]).strip()[:60]
    note = (payload.get("note") or "").strip()[:140]
    items.get_db().execute("UPDATE items SET title = ?, note = ? WHERE id = ?", (title, note, item_id))
    items._log(items.get_db(), item_id, "edited", "finder")
    items.get_db().commit()
    return jsonify({"ok": True})


@bp.post("/items/<int:item_id>/report")
def report_item(item_id):
    reason = (request.get_json(silent=True) or {}).get("reason", "")
    if not items.report(item_id, reason[:200]):
        return _fail("No such item.", 404)
    return jsonify({"ok": True})


@bp.get("/stats")
def stats():
    return jsonify({"ok": True, "live": items.count_live(), "desks": len(DESK_BY_ID)})
