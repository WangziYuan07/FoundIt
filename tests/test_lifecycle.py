"""The pin lifecycle: post -> receive -> hand over -> gone from the map."""
import io

import pytest

import models.items as items


def _post(client, photo_bytes, **over):
    data = {
        "title": "Black umbrella",
        "category": "bag",
        "note": "second floor",
        "x": "284",
        "y": "612",
        "desk": "e13",
        "photo": (io.BytesIO(photo_bytes), "umbrella.jpg"),
    }
    data.update(over)
    return client.post("/api/items", data=data, content_type="multipart/form-data")


@pytest.fixture()
def posted(client, photo_bytes):
    res = _post(client, photo_bytes)
    assert res.status_code == 200, res.get_json()
    return res.get_json()


def test_post_returns_a_manage_code(posted):
    assert posted["ok"] is True
    assert len(posted["code"]) == 6
    assert posted["url"].startswith("/item/")


def test_new_pin_shows_on_the_map(client, posted):
    payload = client.get("/api/items").get_json()
    assert payload["count"] == 1
    pin = payload["items"][0]
    assert pin["x"] == 284 and pin["y"] == 612
    assert pin["desk_name"] == "E13 front desk"
    assert pin["state"] == "found"


def test_handover_removes_the_pin_but_keeps_the_row(client, app, posted):
    item_id = posted["id"]

    assert client.post(f"/api/desk/e13/receive/{item_id}?key=e13-demo").get_json()["ok"]
    assert client.get("/api/items").get_json()["count"] == 1      # still waiting

    assert client.post(f"/api/desk/e13/handover/{item_id}?key=e13-demo").get_json()["ok"]
    assert client.get("/api/items").get_json()["count"] == 0      # pin gone

    with app.app_context():
        row = items.get(item_id)
        assert row["state"] == "collected"
        assert row["collected_at"]


def test_wrong_desk_cannot_hand_over(client, posted):
    item_id = posted["id"]
    res = client.post(f"/api/desk/h3/handover/{item_id}?key=h3-demo")
    assert res.status_code == 409
    assert client.get("/api/items").get_json()["count"] == 1


def test_desk_key_is_required(client, posted):
    res = client.post(f"/api/desk/e13/handover/{posted['id']}?key=wrong")
    assert res.status_code == 403


def test_missing_title_is_rejected(client, photo_bytes):
    res = _post(client, photo_bytes, title="")
    assert res.status_code == 400


def test_offmap_coordinates_are_rejected(client, photo_bytes):
    res = _post(client, photo_bytes, x="-5")
    assert res.status_code == 400


def test_unknown_desk_is_rejected(client, photo_bytes):
    res = _post(client, photo_bytes, desk="narnia")
    assert res.status_code == 400


def test_hidden_item_keeps_its_photo_private(client, photo_bytes):
    _post(client, photo_bytes, category="card", title="Student card")
    pin = client.get("/api/items").get_json()["items"][0]
    assert pin["photo"] is None and pin["thumb"] is None


def test_archive_moves_old_pins_off_the_map(client, app, posted):
    with app.app_context():
        items.get_db().execute(
            "UPDATE items SET created_at = '2020-01-01 00:00:00' WHERE id = ?", (posted["id"],)
        )
        items.get_db().commit()
        archived = items.archive_stale(30)
        assert posted["id"] in archived
    assert client.get("/api/items").get_json()["count"] == 0


def test_collected_items_are_archived_too(client, app, posted):
    """An item that was picked up must not sit in 'collected' forever."""
    item_id = posted["id"]
    client.post(f"/api/desk/e13/receive/{item_id}?key=e13-demo")
    client.post(f"/api/desk/e13/handover/{item_id}?key=e13-demo")

    with app.app_context():
        items.get_db().execute(
            "UPDATE items SET collected_at = '2020-01-01 00:00:00' WHERE id = ?", (item_id,)
        )
        items.get_db().commit()
        archived = items.archive_stale(30)
        assert item_id in archived
        assert items.get(item_id)["state"] == "archived"


def test_recently_collected_is_left_alone(client, app, posted):
    item_id = posted["id"]
    client.post(f"/api/desk/e13/receive/{item_id}?key=e13-demo")
    client.post(f"/api/desk/e13/handover/{item_id}?key=e13-demo")

    with app.app_context():
        items.archive_stale(30)
        assert items.get(item_id)["state"] == "collected"       # not old enough yet


def test_purge_deletes_photos_of_old_archived(client, app, posted):
    from pathlib import Path
    import io as _io

    item_id = posted["id"]
    with app.app_context():
        row = items.get(item_id)
        base = row["photo"]
        up = Path(app.config["UPLOAD_DIR"])
        for f in up.glob(f"{base}-*.jpg"):
            assert f.exists()

        items.get_db().execute(
            "UPDATE items SET state='archived', archived_at='2020-01-01 00:00:00' WHERE id = ?",
            (item_id,),
        )
        items.get_db().commit()

        touched, files, freed = items.purge_photos(30, up)
        assert touched == 1 and files == 3 and freed > 0
        assert list(up.glob(f"{base}-*.jpg")) == []
        assert items.get(item_id)["photo"] is None
        assert items.get(item_id)["title"] == "Black umbrella"   # the text survives


def test_purge_skips_recent_archived(client, app, posted):
    from pathlib import Path

    item_id = posted["id"]
    with app.app_context():
        items.get_db().execute(
            "UPDATE items SET state='archived', archived_at=? WHERE id = ?",
            (items.iso(items.now()), item_id),
        )
        items.get_db().commit()
        up = Path(app.config["UPLOAD_DIR"])
        touched, files, _ = items.purge_photos(30, up)
        assert touched == 0 and files == 0
        assert items.get(item_id)["photo"] is not None
