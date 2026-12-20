"""An owner's lost-item pin (kind=lost): no desk, optional photo, still on the map."""
import io
from pathlib import Path

import sqlite3

import models.items as items


def _post_lost(client, **over):
    data = {
        "kind": "lost",
        "title": "Blue scarf",
        "category": "bag",
        "note": "Left it in the library",
        "x": "420",
        "y": "510",
    }
    data.update(over)
    return client.post("/api/items", data=data, content_type="multipart/form-data")


def test_lost_pin_can_be_posted_without_photo_or_desk(client):
    res = _post_lost(client)
    assert res.status_code == 200, res.get_json()
    made = res.get_json()
    assert made["ok"] is True and made["kind"] == "lost"
    assert len(made["code"]) == 6

    pin = client.get(f"/api/items/{made['id']}").get_json()["item"]
    assert pin["kind"] == "lost"
    assert pin["state"] == "lost"
    assert pin["photo"] is None and pin["thumb"] is None
    assert pin["desk"] == ""
    assert pin["desk_name"] == ""


def test_lost_pin_is_on_the_map_and_not_in_a_desk_console(client):
    _post_lost(client, title="Lost library book")
    assert client.get("/api/items").get_json()["count"] == 1
    assert "Lost library book" in client.get("/").get_data(as_text=True)
    assert "Lost library book" not in client.get("/desk/e13?key=e13-demo").get_data(as_text=True)


def test_lost_pin_accepts_an_optional_photo(client, photo_bytes):
    made = _post_lost(client, photo=(io.BytesIO(photo_bytes), "scarf.jpg")).get_json()
    pin = client.get(f"/api/items/{made['id']}").get_json()["item"]
    assert pin["photo"] and pin["thumb"]


def test_found_report_still_needs_a_desk(client, photo_bytes):
    res = client.post("/api/items", data={
        "title": "Found thing", "category": "bag", "x": "1", "y": "2",
        "photo": (io.BytesIO(photo_bytes), "a.jpg"),
    }, content_type="multipart/form-data")
    assert res.status_code == 400
    # a lost pin ignores any desk the client happens to send
    assert _post_lost(client, desk="narnia").status_code == 200


def test_admin_can_take_down_a_lost_pin(client, app):
    made = _post_lost(client).get_json()
    assert client.post(f"/api/admin/remove/{made['id']}?key=admin-demo").status_code == 200
    assert client.get("/api/items").get_json()["count"] == 0
    with app.app_context():
        assert items.get(made["id"])["state"] == "collected"


def test_old_lost_pin_is_archived(client, app):
    made = _post_lost(client).get_json()
    with app.app_context():
        items.get_db().execute(
            "UPDATE items SET created_at = '2020-01-01 00:00:00' WHERE id = ?", (made["id"],))
        items.get_db().commit()
        assert made["id"] in items.archive_stale(30)
    assert client.get("/api/items").get_json()["count"] == 0


def test_counts_include_lost_pins(client, app):
    _post_lost(client)
    with app.app_context():
        c = items.counts()
    assert c["lost"] == 1
    assert c["live"] == 1


def test_lost_card_photo_is_private_and_the_routes_do_not_crash(client, app, photo_bytes):
    made = _post_lost(
        client, category="card", title="Student card",
        photo=(io.BytesIO(photo_bytes), "card.jpg"),
    ).get_json()
    assert made["ok"] is True
    pin = client.get(f"/api/items/{made['id']}").get_json()["item"]
    assert pin["photo"] is None and pin["photo_hidden"] is True

    with app.app_context():
        base = items.get(made["id"])["photo"]
    # There is no desk to ask, so an anonymous visitor is simply refused.
    assert client.get(f"/private/{base}-800.jpg").status_code == 403


def test_post_page_has_the_found_lost_switch(client):
    html = client.get("/post").get_data(as_text=True)
    assert 'id="kindSwitch"' in html
    assert 'data-kind="found"' in html
    assert "I lost an item" in html

    html = client.get("/post?kind=lost").get_data(as_text=True)
    assert 'data-kind="lost"' in html


def test_an_old_database_gains_the_kind_column(tmp_path):
    """CREATE TABLE IF NOT EXISTS does not add columns, so init_db has to migrate."""
    import db
    from flask import Flask

    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            title        TEXT    NOT NULL,
            category     TEXT    NOT NULL,
            note         TEXT,
            x            INTEGER NOT NULL,
            y            INTEGER NOT NULL,
            desk         TEXT    NOT NULL,
            state        TEXT    NOT NULL DEFAULT 'found',
            found_at     TEXT    NOT NULL,
            created_at   TEXT    NOT NULL,
            received_at  TEXT,
            collected_at TEXT,
            archived_at  TEXT,
            photo        TEXT,
            photo_hidden INTEGER NOT NULL DEFAULT 0,
            code_salt    TEXT    NOT NULL,
            code_hash    TEXT    NOT NULL,
            report_count INTEGER NOT NULL DEFAULT 0
        );
        INSERT INTO items
            (title, category, x, y, desk, found_at, created_at, code_salt, code_hash)
        VALUES
            ('Old item', 'bag', 10, 20, 'e13',
             '2026-01-01 00:00:00', '2026-01-01 00:00:00', 'salt', 'hash');
    """)
    con.commit()
    con.close()

    app = Flask(__name__)
    app.config["DB_PATH"] = path
    app.config["SCHEMA_PATH"] = Path(__file__).resolve().parents[1] / "schema.sql"
    db.init_db(app)

    con = sqlite3.connect(path)
    columns = [r[1] for r in con.execute("PRAGMA table_info(items)")]
    assert "kind" in columns
    assert con.execute("SELECT kind FROM items").fetchone()[0] == "found"
    con.close()
