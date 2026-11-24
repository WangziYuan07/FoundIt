"""Pytest fixtures: a throwaway database and upload folders per test session."""
import io
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def app(tmp_path):
    import app as app_module
    import db

    application = app_module.create_app()
    application.config.update(
        TESTING=True,
        DB_PATH=tmp_path / "test.db",
        UPLOAD_DIR=tmp_path / "uploads",
        PRIVATE_DIR=tmp_path / "private",
    )
    Path(application.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(application.config["PRIVATE_DIR"]).mkdir(parents=True, exist_ok=True)
    with application.app_context():
        db.init_db(application)
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


def jpeg_with_exif():
    """A JPEG carrying a DateTimeOriginal, like a phone camera writes."""
    img = Image.new("RGB", (640, 480), (120, 140, 170))
    exif = img.getexif()
    exif[36867] = "2026:10:22 14:20:11"          # DateTimeOriginal
    exif[306] = "2026:10:22 14:20:11"
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    return buf.getvalue()


@pytest.fixture()
def photo_bytes():
    return jpeg_with_exif()
