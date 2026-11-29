"""Small Flask API used as the target of the DevSecOps pipeline.

The app is intentionally simple: the interesting part of this repository is
the pipeline around it (see .github/workflows/devsecops.yml).
"""
import sqlite3

from flask import Flask, abort, jsonify, request

SEED_ITEMS = [
    (1, "laptop", "Developer laptop"),
    (2, "badge", "Office access badge"),
    (3, "token", "Hardware security token"),
]


def _build_db() -> sqlite3.Connection:
    # Read-only demo data in an in-memory DB: no files, works with a read-only container filesystem.
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, description TEXT)")
    conn.executemany("INSERT INTO items VALUES (?, ?, ?)", SEED_ITEMS)
    conn.commit()
    return conn


def create_app() -> Flask:
    app = Flask(__name__)
    db = _build_db()

    @app.after_request
    def add_security_headers(response):
        # Security headers - checked by the DAST stage (OWASP ZAP).
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        return response

    @app.get("/")
    def index():
        # Plain HTML with links so the ZAP spider has something to crawl.
        return (
            "<!doctype html><html><head><title>DevSecOps demo API</title></head><body>"
            "<h1>DevSecOps demo API</h1><ul>"
            '<li><a href="/health">/health</a></li>'
            '<li><a href="/api/items/1">/api/items/1</a></li>'
            '<li><a href="/api/search?q=lap">/api/search?q=lap</a></li>'
            "</ul></body></html>"
        )

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/api/items/<int:item_id>")
    def get_item(item_id: int):
        row = db.execute(
            "SELECT id, name, description FROM items WHERE id = ?", (item_id,)
        ).fetchone()
        if row is None:
            abort(404)
        return jsonify(id=row[0], name=row[1], description=row[2])

    @app.get("/api/search")
    def search():
        q = request.args.get("q", "")[:50]
        # Parameterised query: user input is never concatenated into SQL (prevents SQL injection).
        rows = db.execute(
            "SELECT id, name, description FROM items WHERE name LIKE ?", (f"%{q}%",)
        ).fetchall()
        return jsonify([{"id": r[0], "name": r[1], "description": r[2]} for r in rows])

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="not found"), 404

    return app


app = create_app()
