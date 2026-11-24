"""FoundIt - configuration.

Everything a human might want to change lives here, not in code.
Desk list is data: adding a fifth desk is a row, not a release.
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# --- four staffed desks -----------------------------------------------------
# x, y are in map units (0-1000) and point at the desk tag on campus.svg.
DESKS = [
    {"id": "e13", "name": "E13 front desk", "short": "E13", "open": "08:00-22:00",
     "x": 510, "y": 172, "key": "e13-demo"},
    {"id": "h3", "name": "H3 reception", "short": "H3", "open": "07:00-23:00",
     "x": 178, "y": 716, "key": "h3-demo"},
    {"id": "h4", "name": "H4 reception", "short": "H4", "open": "07:00-23:00",
     "x": 792, "y": 680, "key": "h4-demo"},
    {"id": "phd", "name": "PhD residence desk", "short": "PhD", "open": "08:00-21:00",
     "x": 818, "y": 172, "key": "phd-demo"},
]
DESK_BY_ID = {d["id"]: d for d in DESKS}

# --- categories -------------------------------------------------------------
CATEGORIES = [
    ("card", "Cards"),
    ("phone", "Phones"),
    ("bag", "Bags"),
    ("key", "Keys"),
    ("other", "Other"),
]
CATEGORY_LABEL = dict(CATEGORIES)

# items whose photo must never be published (we show a placeholder instead)
SENSITIVE = {"card", "key"}

# --- limits -----------------------------------------------------------------
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
SIZES = (1600, 800, 300)          # longest side, in px
ARCHIVE_AFTER_DAYS = 30
EDIT_WINDOW_HOURS = 12

# --- admin ------------------------------------------------------------------
# Demo password for /admin. Not real security - real deployment sits behind SSO.
ADMIN_KEY = "admin-demo"

# Signs the admin session cookie. Change it and every logged-in admin is signed out.
# For the demo a constant is fine; in production read it from the environment.
SECRET_KEY = "foundit-demo-secret-not-for-production"

# --- storage ----------------------------------------------------------------
DB_PATH = BASE_DIR / "foundit.db"
UPLOAD_DIR = BASE_DIR / "uploads"      # public: served at /uploads/<name>
PRIVATE_DIR = BASE_DIR / "private_uploads"   # sensitive items: never served
SCHEMA_PATH = BASE_DIR / "schema.sql"
CAMPUS_SVG = BASE_DIR / "static" / "svg" / "campus.svg"
