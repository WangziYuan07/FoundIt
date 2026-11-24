"""Pages render, filters work, and the desk console shows the right buckets."""
import io


def test_map_page_renders_with_pins(client):
    res = client.get("/")
    assert res.status_code == 200
    html = res.get_data(as_text=True)
    assert 'id="campus"' in html          # inline SVG, not an <img>
    assert 'id="pins"' in html
    assert 'id="pins-data"' in html


def test_every_page_answers(client):
    for url in ("/", "/post", "/list", "/tools/trace", "/health"):
        assert client.get(url).status_code == 200, url


def test_desk_console_needs_the_key(client):
    assert client.get("/desk/e13").status_code == 403
    assert client.get("/desk/e13?key=e13-demo").status_code == 200
    assert client.get("/desk/nope?key=e13-demo").status_code == 404


def test_filter_by_category(client, photo_bytes):
    def post(title, category):
        data = {"title": title, "category": category, "x": "300", "y": "300", "desk": "e13",
                "photo": (io.BytesIO(photo_bytes), "a.jpg")}
        assert client.post("/api/items", data=data, content_type="multipart/form-data").status_code == 200

    post("A bag", "bag")
    post("A phone", "phone")

    assert client.get("/api/items?cat=bag").get_json()["count"] == 1
    assert client.get("/api/items?cat=all").get_json()["count"] == 2
    assert client.get("/api/items?desk=h3").get_json()["count"] == 0


def test_search_matches_title(client, photo_bytes):
    data = {"title": "Blue scarf", "category": "bag", "x": "300", "y": "300", "desk": "h3",
            "photo": (io.BytesIO(photo_bytes), "a.jpg")}
    client.post("/api/items", data=data, content_type="multipart/form-data")
    assert client.get("/api/items?q=scarf").get_json()["count"] == 1
    assert client.get("/api/items?q=nothing").get_json()["count"] == 0


def test_report_increments(client, photo_bytes):
    data = {"title": "Grey mug", "category": "other", "x": "300", "y": "300", "desk": "h4",
            "photo": (io.BytesIO(photo_bytes), "a.jpg")}
    item_id = client.post("/api/items", data=data, content_type="multipart/form-data").get_json()["id"]
    assert client.post(f"/api/items/{item_id}/report", json={"reason": "spam"}).get_json()["ok"]


def test_the_edit_window_is_read_from_config(client, app, photo_bytes):
    data = {"title": "Blue scarf", "category": "bag", "x": "300", "y": "300", "desk": "h3",
            "photo": (io.BytesIO(photo_bytes), "a.jpg")}
    made = client.post("/api/items", data=data, content_type="multipart/form-data").get_json()

    ok = client.patch(f"/api/items/{made['id']}", json={"code": made["code"], "title": "Navy scarf"})
    assert ok.status_code == 200, "a fresh pin is inside the default window"

    app.config["EDIT_WINDOW_HOURS"] = 0        # config, not a hard-coded 12
    late = client.patch(f"/api/items/{made['id']}", json={"code": made["code"], "title": "No"})
    assert late.status_code == 403
    assert client.get(f"/api/items/{made['id']}").get_json()["item"]["title"] == "Navy scarf"
