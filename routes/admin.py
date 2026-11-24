"""The admin side.

`/admin` is the same campus map a visitor sees, plus a toolbar: the four desk
consoles, the report queue, and a take-down button on every pin.

Access is a demo password. Open `/admin` and you land on a small login form;
`?key=admin-demo` still works for old links and logs you in at the same time.
There is exactly one place to change that later - `is_admin()` - so swapping in
the university SSO touches this file and nothing else.
"""
from flask import (
    Blueprint, current_app, jsonify, redirect, render_template, request,
    session, url_for,
)

import models.items as items
from config import ARCHIVE_AFTER_DAYS, CATEGORY_LABEL, DESK_BY_ID
from routes.pages import map_context

bp = Blueprint("admin", __name__)


def _key_ok(key):
    return key is not None and key == current_app.config.get("ADMIN_KEY")


def is_admin():
    """Signed in already, or presenting the demo key on this request.

    A good `?key=` is remembered in the session, so the links inside the admin
    pages do not have to carry it around.
    """
    if session.get("admin"):
        return True
    if _key_ok(request.args.get("key")):
        session["admin"] = True
        return True
    return False


def _check():
    """Send a browser to the login form. Returns a response, or None when OK."""
    if is_admin():
        return None
    return redirect(url_for("admin.login", next=request.path))


def _check_api():
    if is_admin():
        return None
    return jsonify({"ok": False, "error": "Admin login required."}), 403


# --- login -----------------------------------------------------------------

@bp.get("/admin/login")
def login():
    if session.get("admin"):
        return redirect(url_for("admin.console"))
    return render_template("admin_login.html", error=None)


@bp.post("/admin/login")
def login_submit():
    if not _key_ok(request.form.get("key")):
        return render_template(
            "admin_login.html", error="That password is not it."
        ), 401
    session["admin"] = True
    target = request.form.get("next") or ""
    if not target.startswith("/"):
        target = url_for("admin.console")
    return redirect(target)


@bp.get("/admin/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("pages.map_page"))


# --- pages -----------------------------------------------------------------

@bp.get("/admin")
def console():
    guard = _check()
    if guard:
        return guard
    key = request.args.get("key")
    return render_template(
        "map.html",
        counts=items.counts(),
        archive_days=ARCHIVE_AFTER_DAYS,
        **map_context(admin=True, key=key),
    )


@bp.get("/admin/queue")
def queue():
    guard = _check()
    if guard:
        return guard
    key = request.args.get("key")
    return render_template(
        "admin_queue.html",
        queue=[items.to_dict(r, allow_private=True) for r in items.reports_queue()],
        counts=items.counts(),
        category_label=CATEGORY_LABEL,
        desks=DESK_BY_ID,
        key=key,
        archive_days=ARCHIVE_AFTER_DAYS,
    )


@bp.post("/admin/act")
def act():
    guard = _check()
    if guard:
        return guard
    action = request.form.get("action", "")
    item_id = request.form.get("id", type=int)
    key = request.args.get("key")

    if action == "remove" and item_id:
        items.admin_remove(item_id)
    elif action == "dismiss" and item_id:
        items.dismiss_reports(item_id)
    elif action == "archive":
        items.archive_stale(ARCHIVE_AFTER_DAYS)
    elif action == "purge":
        items.purge_photos(
            ARCHIVE_AFTER_DAYS,
            current_app.config["UPLOAD_DIR"],
            current_app.config["PRIVATE_DIR"],
        )

    return redirect(request.referrer or url_for("admin.queue", key=key))


@bp.post("/api/admin/remove/<int:item_id>")
def api_remove(item_id):
    """Used by the take-down button inside the pin card."""
    bad = _check_api()
    if bad:
        return bad
    if not items.admin_remove(item_id):
        return jsonify({"ok": False, "error": "That pin is already gone."}), 409
    return jsonify({"ok": True, "state": "collected"})
