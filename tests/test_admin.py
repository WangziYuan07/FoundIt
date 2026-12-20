"""Two audiences, two surfaces.

A visitor may add pins and report them. Only the admin may take a pin down.
The admin map is the same map with a toolbar on top.
"""
import io

ADMIN_MAP = "/admin?key=admin-demo"
ADMIN_QUEUE = "/admin/queue?key=admin-demo"


def _post(client, photo_bytes, title="Black umbrella", category="bag", desk="e13"):
    data = {"title": title, "category": category, "x": "300", "y": "300", "desk": desk,
            "photo": (io.BytesIO(photo_bytes), "a.jpg")}
    return client.post("/api/items", data=data, content_type="multipart/form-data").get_json()


# --- who can see what -------------------------------------------------------

def test_visitor_map_has_no_admin_tools(client, photo_bytes):
    _post(client, photo_bytes)
    html = client.get("/").get_data(as_text=True)
    assert "admintoolbar" not in html
    assert "Take down" not in html
    assert "/admin?" not in html
    assert "window.ADMIN = false" in html


def test_admin_map_is_the_same_map_plus_a_toolbar(client):
    html = client.get(ADMIN_MAP).get_data(as_text=True)
    assert "admintoolbar" in html
    assert "window.ADMIN = true" in html
    assert 'id="campus"' in html          # still the map
    assert 'id="pins-data"' in html       # still every pin


def test_admin_toolbar_links_to_all_four_desks(client):
    html = client.get(ADMIN_MAP).get_data(as_text=True)
    for desk_id in ("e13", "h3", "h4", "phd"):
        assert f"/desk/{desk_id}?key=" in html, desk_id
    assert "Report queue" in html


def test_admin_needs_the_password(client):
    # a browser that is not signed in is sent to the sign-in page, not stonewalled
    for url in ("/admin", "/admin/queue", "/admin?key=wrong"):
        res = client.get(url)
        assert res.status_code == 302, url
        assert "/admin/login" in res.headers["Location"], url
    assert client.get("/admin/login").status_code == 200
    assert client.get(ADMIN_MAP).status_code == 200


def test_signing_in_opens_the_whole_admin_once(client):
    res = client.post("/admin/login", data={"key": "admin-demo"})
    assert res.status_code == 302
    # no key in the URL from here on
    assert client.get("/admin").status_code == 200
    assert client.get("/admin/queue").status_code == 200
    assert client.get("/desk/h3").status_code == 200


def test_wrong_password_keeps_the_door_shut(client):
    res = client.post("/admin/login", data={"key": "nope"})
    assert res.status_code == 401
    assert client.get("/admin").status_code == 302


def test_signing_out_closes_it_again(client):
    client.post("/admin/login", data={"key": "admin-demo"})
    assert client.get("/admin").status_code == 200
    client.get("/admin/logout")
    assert client.get("/admin").status_code == 302


# --- the four desks ---------------------------------------------------------

def test_admin_key_opens_every_desk(client):
    for desk_id in ("e13", "h3", "h4", "phd"):
        res = client.get(f"/desk/{desk_id}?key=admin-demo")
        assert res.status_code == 200, desk_id


def test_each_desk_still_has_its_own_key(client):
    for desk_id in ("e13", "h3", "h4", "phd"):
        assert client.get(f"/desk/{desk_id}?key={desk_id}-demo").status_code == 200


def test_a_wrong_key_is_still_refused(client):
    assert client.get("/desk/e13?key=wrong").status_code == 403
    assert client.get("/desk/e13").status_code == 403


def test_desk_page_remembers_it_was_reached_from_admin(client):
    html = client.get("/desk/e13?key=admin-demo").get_data(as_text=True)
    assert "back to the admin map" in html

    html = client.get("/desk/e13?key=e13-demo").get_data(as_text=True)
    assert "back to the admin map" not in html


def test_admin_can_hand_over_from_any_desk(client, photo_bytes):
    item = _post(client, photo_bytes, desk="h4")
    assert client.post(f"/api/desk/h4/receive/{item['id']}?key=admin-demo").status_code == 200
    assert client.post(f"/api/desk/h4/handover/{item['id']}?key=admin-demo").status_code == 200
    assert client.get("/api/items").get_json()["count"] == 0


# --- taking a pin down ------------------------------------------------------

def test_visitor_cannot_remove_a_pin(client, photo_bytes):
    item = _post(client, photo_bytes)
    assert client.post(f"/api/admin/remove/{item['id']}").status_code == 403
    assert client.get("/api/items").get_json()["count"] == 1


def test_admin_can_remove_a_pin(client, photo_bytes):
    item = _post(client, photo_bytes)
    res = client.post(f"/api/admin/remove/{item['id']}?key=admin-demo")
    assert res.status_code == 200
    assert res.get_json()["ok"] is True
    assert client.get("/api/items").get_json()["count"] == 0      # gone from the map


def test_removing_twice_is_refused(client, photo_bytes):
    item = _post(client, photo_bytes)
    client.post(f"/api/admin/remove/{item['id']}?key=admin-demo")
    again = client.post(f"/api/admin/remove/{item['id']}?key=admin-demo")
    assert again.status_code == 409


# --- the queue --------------------------------------------------------------

def test_reported_pin_shows_up_in_the_queue(client, photo_bytes):
    item = _post(client, photo_bytes)
    client.post(f"/api/items/{item['id']}/report", json={"reason": "spam"})

    html = client.get(ADMIN_QUEUE).get_data(as_text=True)
    assert "Black umbrella" in html
    assert "1 report" in html


def test_take_down_clears_it_from_the_queue(client, photo_bytes):
    item = _post(client, photo_bytes)
    client.post(f"/api/items/{item['id']}/report", json={"reason": "spam"})

    client.post("/admin/act?key=admin-demo", data={"action": "remove", "id": item["id"]})

    assert client.get("/api/items").get_json()["count"] == 0
    assert "Black umbrella" not in client.get(ADMIN_QUEUE).get_data(as_text=True)


def test_keep_clears_the_flag_but_keeps_the_pin(client, photo_bytes):
    item = _post(client, photo_bytes)
    client.post(f"/api/items/{item['id']}/report", json={"reason": "not sure"})

    client.post("/admin/act?key=admin-demo", data={"action": "dismiss", "id": item["id"]})

    assert client.get("/api/items").get_json()["count"] == 1
    assert "Black umbrella" not in client.get(ADMIN_QUEUE).get_data(as_text=True)


def test_action_requires_signing_in(client, photo_bytes):
    item = _post(client, photo_bytes)
    client.post(f"/api/items/{item['id']}/report", json={})
    res = client.post("/admin/act", data={"action": "remove", "id": item["id"]})
    assert res.status_code == 302
    assert "/admin/login" in res.headers["Location"]
    assert client.get("/api/items").get_json()["count"] == 1


# --- archiving --------------------------------------------------------------

def test_archive_button_clears_old_pins(client, app, photo_bytes):
    import models.items as items
    item = _post(client, photo_bytes)
    with app.app_context():
        items.get_db().execute(
            "UPDATE items SET created_at = '2020-01-01 00:00:00' WHERE id = ?", (item["id"],))
        items.get_db().commit()

    client.post("/admin/act?key=admin-demo", data={"action": "archive"})
    assert client.get("/api/items").get_json()["count"] == 0


# --- the numbers ------------------------------------------------------------

def test_counts_are_internally_consistent(client, app, photo_bytes):
    a = _post(client, photo_bytes, "One")
    _post(client, photo_bytes, "Two")
    client.post(f"/api/desk/e13/receive/{a['id']}?key=e13-demo")
    client.post(f"/api/desk/e13/handover/{a['id']}?key=e13-demo")

    with app.app_context():
        import models.items as items
        c = items.counts()
    assert c["live"] == 1
    assert c["collected"] == 1
    assert c["live"] == c["found"] + c["at_desk"] + c["lost"]
