"""Image pipeline: validate -> read EXIF time -> 3 sizes -> strip everything else.

Nothing here touches the network. Pillow only.
Sensitive categories (cards, keys) are stored OUTSIDE the public folder and
their rows get photo_hidden = 1, so the map shows a placeholder instead.
"""
import hashlib
import io
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageOps

from config import MAX_UPLOAD_BYTES, SENSITIVE, SIZES

Image.MAX_IMAGE_PIXELS = 40_000_000          # decompression-bomb guard
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
EXIF_DATETIME_ORIGINAL = 36867
EXIF_DATETIME = 306


class ImageError(ValueError):
    pass


def _parse_exif_time(value):
    if not value:
        return None
    if isinstance(value, bytes):
        value = value.decode("ascii", "ignore")
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(str(value).strip(), fmt)
        except ValueError:
            continue
    return None


def read_taken_at(img):
    """When was this photo taken? Camera says so; memory does not."""
    try:
        exif = img.getexif()
    except Exception:
        return None
    if not exif:
        return None
    return _parse_exif_time(exif.get(EXIF_DATETIME_ORIGINAL)) or _parse_exif_time(
        exif.get(EXIF_DATETIME)
    )


def strip_and_resize(img, base, out_dir, sizes=SIZES):
    """Write N fresh JPEGs with no EXIF, no ICC, no comments."""
    written = []
    rgb = img.convert("RGB")
    for longest in sizes:
        copy = rgb.copy()
        copy.thumbnail((longest, longest), Image.LANCZOS)
        path = Path(out_dir) / f"{base}-{longest}.jpg"
        copy.save(path, "JPEG", quality=86, optimize=True, progressive=True)
        written.append(path.name)
    return written


def store(raw_bytes, category, public_dir, private_dir):
    """Validate an upload and write the derivatives.

    Returns dict(base, taken_at, hidden, public).
    Raises ImageError with a human-readable reason.
    """
    if not raw_bytes:
        raise ImageError("No photo was sent.")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ImageError("That photo is over 8 MB. Try again, or pick a smaller one.")

    try:
        probe = Image.open(io.BytesIO(raw_bytes))
        probe.verify()
    except Exception:
        raise ImageError("That file is not an image we can read (jpeg, png or webp).")

    img = Image.open(io.BytesIO(raw_bytes))
    if img.format not in ALLOWED_FORMATS:
        raise ImageError(f"{img.format} is not supported. Use jpeg, png or webp.")

    taken_at = read_taken_at(img)
    img = ImageOps.exif_transpose(img)          # respect phone orientation
    base = hashlib.sha256(raw_bytes).hexdigest()[:16]

    hidden = category in SENSITIVE
    out_dir = Path(private_dir) if hidden else Path(public_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = strip_and_resize(img, base, out_dir)

    return {
        "base": base,
        "taken_at": taken_at,
        "hidden": hidden,
        "files": files,
        "dir": str(out_dir),
    }


def has_metadata(path):
    """Used by the tests: does this stored file still carry EXIF?"""
    with Image.open(path) as img:
        exif = img.getexif()
        return bool(len(exif))
