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
    from flask import make_response

    row = items.get(item_id)
    if row is None:
        abort(404)

    # A planned drop-off desk does not mean the item is ready for pickup.
    state = row["state"]
    desk = None
    if row["kind"] == "found" and state == "at_desk":
        desk = DESK_BY_ID.get(row["desk"])

    page = render_template(
        "item.html",
        it=items.to_dict(row),
        desk=desk,
        category_label=CATEGORY_LABEL,
        live=state in items.LIVE,
        state=state,
    )
    # Recheck the status on subsequent requests, even for a previously seen item.
    response = make_response(page)
    response.cache_control.no_cache = True
    return response


@bp.get("/list")
def list_page():
    category = request.args.get("cat", "all").strip().lower()
    desk = request.args.get("desk", "all").strip().lower()
    q = request.args.get("q", "").strip()

    # Old links can refer to categories or desks that no longer exist.
    if category not in CATEGORY_LABEL:
        category = "all"
    if desk not in DESK_BY_ID:
        desk = "all"

    rows = items.list_live(category=category, desk=desk, q=q or None)
    pins = [items.to_dict(row) for row in rows]

    if q:
        keyword = q.casefold()

        def match_rank(pin):
            title = pin["title"].strip().casefold()
            if title == keyword:
                return 0
            if keyword in title:
                return 1
            return 2  # The keyword matched the note only.

        # Stable sort keeps the original newest-first order within each group.
        pins.sort(key=match_rank)

    return render_template(
        "list.html",
        pins=pins,
        category=category,
        desk=desk,
        q=q,
        category_label=CATEGORY_LABEL,
        count=len(pins),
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
