"""SQLite plumbing: one connection per request, schema on first run."""
import sqlite3
from pathlib import Path

from flask import current_app, g


def connect(path):
    con = sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    return con


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DB_PATH"])
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    path = Path(app.config["DB_PATH"])
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(Path(app.config["SCHEMA_PATH"]).read_text(encoding="utf-8"))
    con.commit()
    con.close()


def init_app(app):
    app.teardown_appcontext(close_db)
