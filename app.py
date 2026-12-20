"""FoundIt - a campus lost and found that ends at a front desk.

Run locally:      python app.py
Run for the LAN:  python app.py --lan
"""
import argparse
import json
import socket

from flask import Flask

import db
import models.items as items
from config import (
    ADMIN_KEY, ARCHIVE_AFTER_DAYS, CATEGORIES, DB_PATH, DESKS, EDIT_WINDOW_HOURS,
    MAX_UPLOAD_BYTES, PRIVATE_DIR, SCHEMA_PATH, SECRET_KEY, SIZES, UPLOAD_DIR,
)


def create_app():
    app = Flask(__name__)
    app.secret_key = SECRET_KEY          # signs the admin session cookie
    app.config.update(
        DB_PATH=DB_PATH,
        SCHEMA_PATH=SCHEMA_PATH,
        UPLOAD_DIR=UPLOAD_DIR,
        PRIVATE_DIR=PRIVATE_DIR,
        MAX_UPLOAD_BYTES=MAX_UPLOAD_BYTES,
        SIZES=SIZES,
        ARCHIVE_AFTER_DAYS=ARCHIVE_AFTER_DAYS,
        EDIT_WINDOW_HOURS=EDIT_WINDOW_HOURS,
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES + 1024 * 1024,
        JSON_SORT_KEYS=False,
        ADMIN_KEY=ADMIN_KEY,
    )

    items.DESK_NAMES.update({d["id"]: d["name"] for d in DESKS})

    db.init_app(app)
    db.init_db(app)          # creates tables, and adds new columns to an old database

    from routes.admin import bp as admin_bp
    from routes.api import bp as api_bp
    from routes.desk import bp as desk_bp
    from routes.pages import bp as pages_bp

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(desk_bp)
    app.register_blueprint(admin_bp)

    @app.template_filter("when")
    def _when(value):
        """'2026-11-05 18:50:24' -> '5 Nov, 18:50'"""
        from datetime import datetime
        if not value:
            return ""
        try:
            dt = datetime.fromisoformat(str(value))
        except ValueError:
            return str(value)
        return f"{dt.day} {dt:%b}, {dt:%H:%M}"

    @app.context_processor
    def inject_globals():
        return {
            "DESKS": DESKS,
            "CATEGORIES": CATEGORIES,
            "desks_json": json.dumps(DESKS, ensure_ascii=False),
            "categories_json": json.dumps(CATEGORIES, ensure_ascii=False),
        }

    return app


app = create_app()


def lan_ip():
    """Best-effort local IPv4. Uses a UDP connect, which sends no packets."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="FoundIt dev server")
    ap.add_argument("--lan", action="store_true", help="listen on 0.0.0.0 so phones can join")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()

    host = "0.0.0.0" if args.lan else "127.0.0.1"
    print("  FoundIt")
    if args.lan:
        # one address that works on the phone AND on this computer
        print(f"  open this on every device : http://{lan_ip()}:{args.port}")
        print(f"  (this computer only)      : http://127.0.0.1:{args.port}")
    else:
        print(f"  this computer only : http://127.0.0.1:{args.port}")
        print("  add --lan to let phones on the same wifi in")
    app.run(host=host, port=args.port, debug=False, threaded=True)
