"""Desk console. One URL per desk, protected by a demo key in the query string.

This is not real authentication - it is a students' demo. In production the
desk would sit behind the university's own staff login.
"""
from flask import (
    Blueprint, abort, current_app, jsonify, render_template, request,
    send_from_directory, session,
)

import models.items as items
from config import ARCHIVE_AFTER_DAYS, CATEGORY_LABEL, DESK_BY_ID

bp = Blueprint("desk", __name__)


def _is_admin(key):
    # either the admin password was typed in (session) or it came in the URL
    return key == current_app.config.get("ADMIN_KEY") or bool(session.get("admin"))


def _desk_or_403(desk_id):
    desk = DESK_BY_ID.get(desk_id)
    if desk is None:
        abort(404)
    key = request.args.get("key")
    # the desk's own key opens one desk; the admin key opens all of them
    if not (key == desk["key"] or _is_admin(key)):
        abort(403)
    return desk


@bp.get("/desk/<desk_id>")
def console(desk_id):
    desk = _desk_or_403(desk_id)
    incoming, shelf = items.by_desk(desk_id)
    from_admin = _is_admin(request.args.get("key"))
    return render_template(
        "desk.html",
        desk=desk,
        incoming=[items.to_dict(r, allow_private=True, private_key=desk["key"]) for r in incoming],
        shelf=[items.to_dict(r, allow_private=True, private_key=desk["key"]) for r in shelf],
        category_label=CATEGORY_LABEL,
        key=desk["key"],              # the page always talks to the API with its own key
        admin_key=request.args.get("key") if from_admin else None,
        admin_view=from_admin,
    )


@bp.get("/private/<path:name>")
def private_file(name):
    """A sensitive item's photo. Only the desk holding it, or an admin, may look.

    The file name is the hash prefix, so the item is found by that prefix and
    its desk decides who is allowed.
    """
    base = name.rsplit("-", 1)[0]
    row = items.by_photo(base)
    if row is None:
        abort(404)
    desk = DESK_BY_ID.get(row["desk"])           # a lost pin has no desk
    allowed = session.get("admin") or (
        desk is not None and request.args.get("key") == desk["key"]
    )
    if not allowed:
        abort(403)
    return send_from_directory(current_app.config["PRIVATE_DIR"], name, max_age=0)


@bp.post("/api/desk/<desk_id>/receive/<int:item_id>")
def receive(desk_id, item_id):
    _desk_or_403(desk_id)
    if not items.receive(item_id, desk_id):
        return jsonify({"ok": False, "error": "Item is not waiting to be received here."}), 409
    return jsonify({"ok": True, "state": "at_desk"})


@bp.post("/api/desk/<desk_id>/handover/<int:item_id>")
def handover(desk_id, item_id):
    _desk_or_403(desk_id)
    if not items.handover(item_id, desk_id):
        return jsonify({"ok": False, "error": "Item is not on this desk's shelf."}), 409
    # the pin is gone from every map from this moment on
    return jsonify({"ok": True, "state": "collected", "pin": "removed"})


@bp.post("/api/desk/<desk_id>/archive")
def archive(desk_id):
    _desk_or_403(desk_id)
    ids = items.archive_stale(current_app.config["ARCHIVE_AFTER_DAYS"])
    return jsonify({"ok": True, "archived": ids, "count": len(ids)})
