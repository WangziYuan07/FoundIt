"""Regression tests for the public list and item pages."""
from html import unescape
from urllib.parse import parse_qs, urlsplit
import re

import pytest
from routes import pages


def record(state):
    return dict(id=17, state=state, title="Blue & white", category="bag",
                kind="lost" if state == "lost" else "found", desk="e13",
                desk_name="E13 front desk", found_at="2026-12-12 10:00:00",
                note="<test>", photo=None, thumb=None, photo_hidden=True)


def test_back_to_search(client, monkeypatch):
    item = record("found")
    monkeypatch.setattr(pages.items, "list_live", lambda **kw: [item])
    monkeypatch.setattr(pages.items, "get", lambda key: item)
    monkeypatch.setattr(pages.items, "to_dict", lambda row: row)
    filters = dict(q="Blue & white", cat="bag", desk="e13")
    page = client.get("/list", query_string=filters).get_data(as_text=True)
    assert 'value="e13" selected' in page
    link = unescape(re.search(r'href="(/item/17[^"]*)"', page)[1])
    detail = client.get(link).get_data(as_text=True)
    back = urlsplit(unescape(re.search(r'href="(/list[^"]*)"', detail)[1]))
    assert back.fragment == "item-17"
    assert parse_qs(back.query) == {k: [v] for k, v in filters.items()}


@pytest.mark.parametrize("state", ["lost", "found", "at_desk", "collected", "archived"])
def test_pickup_instructions(client, monkeypatch, state):
    monkeypatch.setattr(pages.items, "get", lambda key: record(state))
    monkeypatch.setattr(pages.items, "to_dict", lambda row: row)
    page = client.get("/item/17").get_data(as_text=True)
    assert ("Bring your student card" in page) == (state == "at_desk")
    assert ("Desk hours" in page) == (state == "at_desk")
    assert "Photo kept private" in page
    assert "&lt;test&gt;" in page
    assert "Back to map" in page


def test_empty_messages(client, monkeypatch):
    monkeypatch.setattr(pages.items, "list_live", lambda **kw: [])
    assert b"No active posts yet" in client.get("/list").data
    filtered = client.get("/list?q=watch").data
    assert b"No matching items" in filtered and b"Clear all" in filtered


def test_list_filters_are_normalized(client, monkeypatch):
    seen = {}
    monkeypatch.setattr(pages.items, "list_live",
                        lambda **kw: seen.update(kw) or [])
    client.get("/list", query_string={"cat": " BAG ", "desk": " H3 "})
    assert seen == {"category": "bag", "desk": "h3", "q": None}


def test_unknown_list_filters_fall_back_to_all(client, monkeypatch):
    seen = {}
    monkeypatch.setattr(pages.items, "list_live",
                        lambda **kw: seen.update(kw) or [])
    response = client.get("/list?cat=nonsense&desk=nowhere")
    assert response.status_code == 200
    assert seen == {"category": "all", "desk": "all", "q": None}


def test_keyword_results_put_title_matches_first(client, monkeypatch):
    rows = [
        dict(record("found"), id=31, title="Blue bottle", note="holds water"),
        dict(record("found"), id=32, title="Water bottle", note=""),
        dict(record("found"), id=33, title="Water", note=""),
    ]
    monkeypatch.setattr(pages.items, "list_live", lambda **kw: rows)
    monkeypatch.setattr(pages.items, "to_dict", lambda row: row)
    page = client.get("/list?q=WATER").get_data(as_text=True)
    positions = [page.index(f'id="item-{item_id}"') for item_id in (33, 32, 31)]
    assert positions == sorted(positions)


def test_only_at_desk_items_receive_desk_details(client, monkeypatch):
    item = record("found")
    captured = {}
    monkeypatch.setattr(pages.items, "get", lambda key: item)
    monkeypatch.setattr(pages.items, "to_dict", lambda row: row)
    monkeypatch.setattr(pages, "render_template",
                        lambda template, **ctx: captured.update(ctx) or "ok")

    client.get("/item/17")
    assert captured["desk"] is None

    item["state"] = "at_desk"
    client.get("/item/17")
    assert captured["desk"] == pages.DESK_BY_ID["e13"]


def test_item_page_asks_browsers_to_revalidate(client, monkeypatch):
    item = record("found")
    monkeypatch.setattr(pages.items, "get", lambda key: item)
    monkeypatch.setattr(pages.items, "to_dict", lambda row: row)
    response = client.get("/item/17")
    assert response.status_code == 200
    assert "no-cache" in response.headers.get("Cache-Control", "").lower()
