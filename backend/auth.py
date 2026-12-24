import os
from functools import wraps

from flask import g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

TOKEN_SALT = "enterprise-ops-auth"
DEFAULT_TOKEN_MAX_AGE = 60 * 60 * 24  # 24 hours


def _get_serializer() -> URLSafeTimedSerializer:
    secret = os.getenv("SECRET_KEY", "dev-enterprise-secret-change-in-prod")
    return URLSafeTimedSerializer(secret_key=secret, salt=TOKEN_SALT)


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)


def create_access_token(user: dict) -> str:
    serializer = _get_serializer()
    return serializer.dumps({"uid": user["id"], "role": user["role"]})


def decode_access_token(token: str) -> dict | None:
    max_age = int(os.getenv("TOKEN_MAX_AGE_SECONDS", str(DEFAULT_TOKEN_MAX_AGE)))
    serializer = _get_serializer()
    try:
        return serializer.loads(token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None


def extract_bearer_token() -> str | None:
    auth_header = request.headers.get("Authorization", "").strip()
    if not auth_header.lower().startswith("bearer "):
        return None
    token = auth_header[7:].strip()
    return token or None


def serialize_user(row: dict) -> dict:
    return {
        "id": row["id"],
        "email": row["email"],
        "full_name": row["full_name"],
        "role": row["role"],
        "is_active": row["is_active"],
    }


def require_auth(fetch_user_fn):
    """Decorator factory to require a valid Bearer token and active user."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            token = extract_bearer_token()
            if not token:
                return jsonify({"status": "error", "message": "請先登入系統"}), 401

            payload = decode_access_token(token)
            if not payload or "uid" not in payload:
                return jsonify({"status": "error", "message": "登入憑證無效或已過期，請重新登入"}), 401

            user = fetch_user_fn(payload["uid"])
            if not user or not user.get("is_active") or user.get("is_deleted"):
                return jsonify({"status": "error", "message": "帳號不存在或已停用"}), 401

            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator
