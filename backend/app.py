import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

from db import get_db_cursor
from validators import (
    ValidationError,
    validate_create_item_payload,
    validate_status_filter,
)

load_dotenv()


def format_timestamp(value: datetime | str) -> str:
    """Format a datetime or ISO string into UTC ISO-8601 with millisecond Z suffix."""
    if isinstance(value, str):
        return value
    if value.tzinfo is None:
        utc_dt = value.replace(tzinfo=timezone.utc)
    else:
        utc_dt = value.astimezone(timezone.utc)
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc_dt.microsecond // 1000:03d}Z"


def serialize_item(row: dict) -> dict:
    """Convert a database row dictionary to the API response shape."""
    return {
        "id": row["id"],
        "title": row["title"],
        "owner_name": row["owner_name"],
        "priority": row["priority"],
        "status": row["status"],
        "created_at": format_timestamp(row["created_at"]),
    }


def insert_item(title: str, owner_name: str, priority: str) -> dict:
    """Insert a new operational item into PostgreSQL and return the created record."""
    sql = """
        INSERT INTO items (title, owner_name, priority)
        VALUES (%s, %s, %s)
        RETURNING id, title, owner_name, priority, status, created_at;
    """
    with get_db_cursor(commit=True) as cur:
        cur.execute(sql, (title, owner_name, priority))
        row = cur.fetchone()
    return serialize_item(row)


def fetch_items(status_filter: str | None = None) -> list[dict]:
    """Fetch operational items ordered by created_at DESC, optionally filtered by status."""
    with get_db_cursor() as cur:
        if status_filter:
            sql = """
                SELECT id, title, owner_name, priority, status, created_at
                FROM items
                WHERE status = %s
                ORDER BY created_at DESC, id DESC;
            """
            cur.execute(sql, (status_filter,))
        else:
            sql = """
                SELECT id, title, owner_name, priority, status, created_at
                FROM items
                ORDER BY created_at DESC, id DESC;
            """
            cur.execute(sql)
        rows = cur.fetchall()
    return [serialize_item(row) for row in rows]


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok"}), 200

    @app.post("/api/items")
    def create_item():
        payload = request.get_json(silent=True)
        try:
            validated = validate_create_item_payload(payload)
        except ValidationError as exc:
            return jsonify({"status": "error", "message": str(exc)}), 400

        created = insert_item(
            title=validated["title"],
            owner_name=validated["owner_name"],
            priority=validated["priority"],
        )
        return jsonify({"status": "success", "data": created}), 201

    @app.get("/api/items")
    def list_items():
        try:
            status_filter = validate_status_filter(request.args.get("status"))
        except ValidationError as exc:
            return jsonify({"status": "error", "message": str(exc)}), 400

        items = fetch_items(status_filter=status_filter)
        return jsonify({"status": "success", "data": items}), 200

    @app.errorhandler(500)
    def handle_server_error(_err):
        return jsonify({"status": "error", "message": "伺服器內部錯誤，請稍後再試"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
