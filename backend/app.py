import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from flask_cors import CORS
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError

from auth import (
    create_access_token,
    decode_access_token,
    extract_bearer_token,
    hash_password,
    require_auth,
    serialize_user,
    verify_password,
)
from db import get_db_session
from models import AuditLog, Item, User
from validators import (
    ValidationError,
    validate_create_item_payload,
    validate_login_payload,
    validate_register_payload,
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


def serialize_item(item: Item) -> dict:
    """Convert an Item ORM instance to the API response shape."""
    return {
        "id": item.id,
        "title": item.title,
        "owner_name": item.owner_name,
        "priority": item.priority,
        "status": item.status,
        "created_at": format_timestamp(item.created_at),
    }


def _user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "password_hash": user.password_hash,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "is_deleted": user.is_deleted,
    }


def get_user_by_email(email: str) -> dict | None:
    stmt = (
        select(User)
        .where(User.email == email, User.is_deleted.is_(False))
        .limit(1)
    )
    with get_db_session() as session:
        user = session.scalar(stmt)
        return _user_to_dict(user) if user else None


def get_user_by_id(user_id: int) -> dict | None:
    stmt = select(User).where(User.id == user_id).limit(1)
    with get_db_session() as session:
        user = session.scalar(stmt)
        return _user_to_dict(user) if user else None


def create_user(email: str, password: str, full_name: str) -> dict:
    """Insert a new User via SQLAlchemy ORM and record REGISTER_USER in audit_logs."""
    password_hashed = hash_password(password)
    with get_db_session(commit=True) as session:
        user = User(
            email=email,
            password_hash=password_hashed,
            full_name=full_name,
        )
        session.add(user)
        session.flush()  # Obtain generated user.id within the same transaction

        user_data = serialize_user(_user_to_dict(user))
        audit = AuditLog(
            actor_id=user.id,
            action="REGISTER_USER",
            target_type="USER",
            target_id=user.id,
            after_data=user_data,
        )
        session.add(audit)
    return user_data


def record_audit_log(
    actor_id: int,
    action: str,
    target_type: str,
    target_id: int,
    before_data: dict | None = None,
    after_data: dict | None = None,
) -> None:
    """Persist an audit event into audit_logs using SQLAlchemy ORM."""
    with get_db_session(commit=True) as session:
        audit = AuditLog(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            before_data=before_data,
            after_data=after_data,
        )
        session.add(audit)


def get_optional_current_user() -> dict | None:
    """Return authenticated active user if a valid Bearer token is present, else None."""
    token = extract_bearer_token()
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or "uid" not in payload:
        return None
    user = get_user_by_id(payload["uid"])
    if not user or not user.get("is_active") or user.get("is_deleted"):
        return None
    return user


def insert_item(
    title: str,
    owner_name: str,
    priority: str,
    actor_id: int | None = None,
) -> dict:
    """Insert a new Item via SQLAlchemy ORM and record audit log if actor_id is set."""
    with get_db_session(commit=True) as session:
        item = Item(
            title=title,
            owner_name=owner_name,
            owner_id=actor_id,
            updated_by=actor_id,
            priority=priority,
        )
        session.add(item)
        session.flush()
        session.refresh(item)
        created = serialize_item(item)

        if actor_id is not None:
            session.add(
                AuditLog(
                    actor_id=actor_id,
                    action="CREATE_ITEM",
                    target_type="ITEM",
                    target_id=item.id,
                    after_data=created,
                )
            )
    return created


def fetch_items(status_filter: str | None = None) -> list[dict]:
    """Fetch active items ordered by created_at DESC using SQLAlchemy ORM."""
    stmt = select(Item).where(Item.is_deleted.is_(False))
    if status_filter:
        stmt = stmt.where(Item.status == status_filter)
    stmt = stmt.order_by(desc(Item.created_at), desc(Item.id))

    with get_db_session() as session:
        rows = session.scalars(stmt).all()
        return [serialize_item(item) for item in rows]


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok"}), 200

    @app.post("/api/auth/register")
    def register():
        payload = request.get_json(silent=True)
        try:
            validated = validate_register_payload(payload)
        except ValidationError as exc:
            return jsonify({"status": "error", "message": str(exc)}), 400

        if get_user_by_email(validated["email"]):
            return jsonify({"status": "error", "message": "此 Email 已被註冊"}), 409

        try:
            user = create_user(
                email=validated["email"],
                password=validated["password"],
                full_name=validated["full_name"],
            )
        except IntegrityError:
            return jsonify({"status": "error", "message": "此 Email 已被註冊"}), 409

        token = create_access_token(user)
        return (
            jsonify(
                {
                    "status": "success",
                    "data": {
                        "access_token": token,
                        "user": user,
                    },
                }
            ),
            201,
        )

    @app.post("/api/auth/login")
    def login():
        payload = request.get_json(silent=True)
        try:
            validated = validate_login_payload(payload)
        except ValidationError as exc:
            return jsonify({"status": "error", "message": str(exc)}), 400

        user_row = get_user_by_email(validated["email"])
        if not user_row or not verify_password(user_row["password_hash"], validated["password"]):
            return jsonify({"status": "error", "message": "帳號或密碼錯誤"}), 401

        if not user_row["is_active"]:
            return jsonify({"status": "error", "message": "此帳號已停用，請聯繫管理員"}), 401

        user_data = serialize_user(user_row)
        record_audit_log(
            actor_id=user_data["id"],
            action="LOGIN",
            target_type="USER",
            target_id=user_data["id"],
            after_data={"email": user_data["email"], "role": user_data["role"]},
        )
        token = create_access_token(user_data)
        return (
            jsonify(
                {
                    "status": "success",
                    "data": {
                        "access_token": token,
                        "user": user_data,
                    },
                }
            ),
            200,
        )

    @app.get("/api/auth/me")
    @require_auth(lambda uid: get_user_by_id(uid))
    def me():
        return jsonify({"status": "success", "data": serialize_user(g.current_user)}), 200

    @app.post("/api/items")
    def create_item():
        payload = request.get_json(silent=True)
        try:
            validated = validate_create_item_payload(payload)
        except ValidationError as exc:
            return jsonify({"status": "error", "message": str(exc)}), 400

        current_user = get_optional_current_user()
        actor_id = current_user["id"] if current_user else None

        created = insert_item(
            title=validated["title"],
            owner_name=validated["owner_name"],
            priority=validated["priority"],
            actor_id=actor_id,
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
