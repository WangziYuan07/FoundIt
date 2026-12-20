"""Offline guarantee: nothing in the app may fetch from the internet.

This is the test the teacher should see when they ask "is it really offline?".
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCANNED = {".html", ".css", ".js", ".svg"}
# an XML namespace is not a network request
ALLOWED = ("http://www.w3.org/", "https://www.w3.org/")
PATTERN = re.compile(r"https?://[^\s\"')<>]+")


def _files():
    for folder in ("templates", "static"):
        for path in (ROOT / folder).rglob("*"):
            if path.suffix.lower() in SCANNED:
                yield path


def test_no_external_urls_anywhere():
    offenders = []
    for path in _files():
        text = path.read_text(encoding="utf-8")
        for url in PATTERN.findall(text):
            if url.startswith(ALLOWED):
                continue
            if url.startswith(("http://localhost", "http://127.0.0.1")):
                continue
            offenders.append(f"{path.relative_to(ROOT)} -> {url}")
    assert not offenders, "External resources found:\n" + "\n".join(offenders)


def test_no_cdn_or_font_loading():
    banned = ("cdn.", "fonts.googleapis", "unpkg", "jsdelivr", "googleapis.com")
    for path in _files():
        text = path.read_text(encoding="utf-8").lower()
        for token in banned:
            assert token not in text, f"{path.relative_to(ROOT)} references {token}"


def test_campus_map_is_a_local_svg():
    svg = (ROOT / "static" / "svg" / "campus.svg").read_text(encoding="utf-8")
    assert svg.lstrip().startswith("<svg")
    assert 'viewBox="0 0 1000 1000"' in svg
    assert 'id="pins"' in svg          # JS injects pins here
    # 底图现在是学校（最新）云谷校区地图.pdf 转出的矢量图，建筑是画在图里的，
    # 所以 .bld 是一层透明热区，class 写成 "bld hit"，只接点击不挡画面。
    assert svg.count('class="bld') >= 10
    assert svg.count('class="desk"') == 4


def test_desk_tag_labels_sit_inside_their_pills():
    """All four desk names must be drawn in their own pill, centred on it."""
    svg = (ROOT / "static" / "svg" / "campus.svg").read_text(encoding="utf-8")
    pattern = re.compile(
        r'<g class="desk" data-desk="(?P<id>[^"]+)"[^>]*>\s*'
        r'<rect x="(?P<rx>[\d.]+)" y="(?P<ry>[\d.]+)" '
        r'width="(?P<rw>[\d.]+)" height="(?P<rh>[\d.]+)"[^>]*/>\s*'
        r'<text x="(?P<tx>[\d.]+)" y="(?P<ty>[\d.]+)">(?P<label>[^<]+)</text>',
        re.S,
    )
    tags = list(pattern.finditer(svg))
    assert len(tags) == 4
    for tag in tags:
        rx, ry = float(tag["rx"]), float(tag["ry"])
        rw, rh = float(tag["rw"]), float(tag["rh"])
        tx, ty = float(tag["tx"]), float(tag["ty"])
        assert tag["label"].strip(), f'{tag["id"]} has no label'
        assert abs(tx - (rx + rw / 2)) <= 1, (
            f'{tag["id"]} label is not horizontally centred'
        )
        assert ry + rh / 4 <= ty <= ry + rh * 3 / 4, (
            f'{tag["id"]} label is outside its pill'
        )


def test_icons_are_inline_not_a_font():
    icons = (ROOT / "templates" / "_icons.html").read_text(encoding="utf-8")
    assert "<symbol" in icons
    assert "@font-face" not in icons
