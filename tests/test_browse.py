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
