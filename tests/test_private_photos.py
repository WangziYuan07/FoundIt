"""Sensitive categories (cards, keys).

Their photo is stored, the row keeps its file name, the public API never links
it, and only the desk that holds the item - or an admin - can open the file.
"""
import io
from pathlib import Path


def post_card(client, photo_bytes, desk="e13", title="Student card"):
    return client.post(
        "/api/items",
        data={
            "title": title,
            "category": "card",
            "note": "",
            "x": "420",
            "y": "310",
            "desk": desk,
            "photo": (io.BytesIO(photo_bytes), "card.jpg"),
        },
        content_type="multipart/form-data",
    ).get_json()


def _base(app, item_id):
    import models.items as items
    with app.app_context():
        return items.get(item_id)["photo"]


def test_the_file_name_is_recorded(client, app, photo_bytes):
    made = post_card(client, photo_bytes)
    import models.items as items
    with app.app_context():
        row = items.get(made["id"])
        assert row["photo"] is not None
        assert row["photo_hidden"] == 1
        assert len(list(Path(app.config["PRIVATE_DIR"]).glob(f"{row['photo']}-*.jpg"))) == 3


def test_the_public_side_never_links_it(client, photo_bytes):
    made = post_card(client, photo_bytes)
    body = client.get(f"/api/items/{made['id']}").get_json()
    assert body["item"]["photo"] is None
    assert body["item"]["thumb"] is None

    home = client.get("/").get_data(as_text=True)
    assert "/private/" not in home


def test_only_the_holding_desk_may_open_it(client, app, photo_bytes):
    made = post_card(client, photo_bytes)
    url = f"/private/{_base(app, made['id'])}-300.jpg"

    assert client.get(url).status_code == 403                    # no key at all
    assert client.get(url + "?key=h3-demo").status_code == 403    # another desk
    ok = client.get(url + "?key=e13-demo")
    assert ok.status_code == 200
    assert ok.mimetype == "image/jpeg"


def test_the_desk_page_uses_the_private_url(client, app, photo_bytes):
    made = post_card(client, photo_bytes)
    html = client.get("/desk/e13?key=e13-demo").get_data(as_text=True)
    assert f"/private/{_base(app, made['id'])}-300.jpg?key=e13-demo" in html


def test_an_admin_can_open_it_without_a_desk_key(client, app, photo_bytes):
    made = post_card(client, photo_bytes)
    url = f"/private/{_base(app, made['id'])}-800.jpg"
    client.post("/admin/login", data={"key": "admin-demo"})
    assert client.get(url).status_code == 200


def test_purging_clears_the_private_folder_too(client, app, photo_bytes):
    import models.items as items
    made = post_card(client, photo_bytes)
    base = _base(app, made["id"])
    priv = Path(app.config["PRIVATE_DIR"])

    with app.app_context():
        items.get_db().execute(
            "UPDATE items SET state='archived', archived_at='2020-01-01 00:00:00' WHERE id = ?",
            (made["id"],),
        )
        items.get_db().commit()
        touched, files, freed = items.purge_photos(
            30, app.config["UPLOAD_DIR"], app.config["PRIVATE_DIR"]
        )
        assert touched == 1 and files == 3 and freed > 0
        assert list(priv.glob(f"{base}-*.jpg")) == []
        assert items.get(made["id"])["photo"] is None
        assert items.get(made["id"])["title"] == "Student card"
