"""The photo pipeline: real image check, EXIF time, three sizes, no metadata."""
import io
from pathlib import Path

import pytest
from PIL import Image

from services.images import ImageError, has_metadata, read_taken_at, store


def test_time_is_read_from_the_photo(photo_bytes, tmp_path):
    result = store(photo_bytes, "bag", tmp_path / "pub", tmp_path / "priv")
    assert result["taken_at"] is not None
    assert result["taken_at"].strftime("%Y:%m:%d %H:%M:%S") == "2026:10:22 14:20:11"


def test_three_sizes_are_written(photo_bytes, tmp_path):
    result = store(photo_bytes, "bag", tmp_path / "pub", tmp_path / "priv")
    names = sorted(p.name for p in (tmp_path / "pub").iterdir())
    assert len(names) == 3
    for name in names:
        with Image.open(tmp_path / "pub" / name) as img:
            assert max(img.size) <= int(name.rsplit("-", 1)[1].split(".")[0])


def test_every_stored_file_has_no_metadata(photo_bytes, tmp_path):
    store(photo_bytes, "bag", tmp_path / "pub", tmp_path / "priv")
    for f in (tmp_path / "pub").iterdir():
        assert not has_metadata(f), f"{f.name} still carries EXIF"


def test_uploaded_photo_really_had_exif(photo_bytes):
    with Image.open(io.BytesIO(photo_bytes)) as img:
        assert 36867 in img.getexif()          # the fixture does carry a date
        assert read_taken_at(img) is not None


def test_sensitive_categories_never_go_public(photo_bytes, tmp_path):
    result = store(photo_bytes, "card", tmp_path / "pub", tmp_path / "priv")
    assert result["hidden"] is True
    pub = tmp_path / "pub"
    assert not pub.exists() or list(pub.iterdir()) == []
    assert len(list((tmp_path / "priv").iterdir())) == 3


def test_non_image_is_rejected(tmp_path):
    with pytest.raises(ImageError):
        store(b"this is not a jpeg", "bag", tmp_path / "pub", tmp_path / "priv")


def test_oversize_is_rejected(tmp_path, monkeypatch):
    import services.images as mod
    monkeypatch.setattr(mod, "MAX_UPLOAD_BYTES", 10)
    with pytest.raises(ImageError):
        store(b"\xff\xd8" + b"0" * 40, "bag", tmp_path / "pub", tmp_path / "priv")


def test_decompression_bomb_is_guarded():
    assert Image.MAX_IMAGE_PIXELS is not None
    assert Image.MAX_IMAGE_PIXELS <= 40_000_000
