"""Server-rendered pages. The map page inlines campus.svg so JS can hit-test it."""
from pathlib import Path

from flask import Blueprint, abort, current_app, render_template, request, send_from_directory

import models.items as items
from config import CATEGORY_LABEL, DESK_BY_ID

bp = Blueprint("pages", __name__)


def svg_text():
    """Inline SVG, not <img>: the page needs to hit-test the paths."""
    path = Path(current_app.root_path) / "static" / "svg" / "campus.svg"
    return path.read_text(encoding="utf-8")


def map_context(admin=False, key=None):
    """Everything both the public map and the admin map need.

    The public map and the admin map are the same page. `admin=True` only adds
    the toolbar and the take-down button; it never removes anything a visitor
    can see.
    """
    rows = items.list_live()
    pins = [items.to_dict(r) for r in rows]
    return {
        "svg": svg_text(),
        "pins": pins,
        "count": len(pins),
        "category_label": CATEGORY_LABEL,
        "admin": admin,
        "key": key,
    }


@bp.get("/")
def map_page():
    return render_template("map.html", **map_context(admin=False))


@bp.get("/post")
def post_page():
    kind = request.args.get("kind", "found")
    if kind not in ("found", "lost"):
        kind = "found"
    return render_template("post.html", svg=svg_text(),
                           category_label=CATEGORY_LABEL, kind=kind)


@bp.get("/item/<int:item_id>")
def item_page(item_id):
    row = items.get(item_id)
    if row is None:
        abort(404)
    return render_template(
        "item.html",
        it=items.to_dict(row),
        desk=DESK_BY_ID.get(row["desk"]),
        category_label=CATEGORY_LABEL,
        live=row["state"] in items.LIVE,
        state=row["state"],
    )


@bp.get("/list")
def list_page():
    category = request.args.get("cat", "all")
    desk = request.args.get("desk", "all")
    q = request.args.get("q", "").strip() or None
    rows = items.list_live(category=category, desk=desk, q=q)
    return render_template(
        "list.html",
        pins=[items.to_dict(r) for r in rows],
        category=category,
        desk=desk,
        q=q or "",
        category_label=CATEGORY_LABEL,
        count=len(rows),
    )


@bp.get("/uploads/<path:name>")
def uploads(name):
    return send_from_directory(current_app.config["UPLOAD_DIR"], name, max_age=86400)


@bp.get("/tools/trace")
def trace_page():
    """Tracing helper: click the base map, copy the coordinates out."""
    return render_template("trace.html", svg=svg_text())


@bp.get("/health")
def health():
    return {"ok": True, "items_live": items.count_live()}
