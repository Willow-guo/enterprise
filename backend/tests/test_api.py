from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from app import create_app, format_timestamp
from validators import ValidationError, validate_create_item_payload, validate_status_filter


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_format_timestamp_utc():
    dt = datetime(2026, 12, 7, 15, 30, 0, 0, tzinfo=timezone.utc)
    assert format_timestamp(dt) == "2026-12-07T15:30:00.000Z"


def test_validate_create_item_trims_whitespace():
    result = validate_create_item_payload(
        {"title": "  Q4 供應商合約審核  ", "owner_name": "  林雅婷 ", "priority": "HIGH"}
    )
    assert result == {
        "title": "Q4 供應商合約審核",
        "owner_name": "林雅婷",
        "priority": "HIGH",
    }


def test_validate_create_item_defaults_priority_to_medium():
    result = validate_create_item_payload({"title": "盤點倉儲設備", "owner_name": "陳志明"})
    assert result["priority"] == "MEDIUM"


@pytest.mark.parametrize(
    "payload",
    [
        None,
        {},
        {"title": "   ", "owner_name": "林雅婷", "priority": "HIGH"},
        {"title": "合約審核", "owner_name": "   ", "priority": "LOW"},
        {"title": "", "owner_name": ""},
        {"title": 123, "owner_name": "林雅婷"},
    ],
)
def test_validate_create_item_rejects_blank_or_missing_fields(payload):
    with pytest.raises(ValidationError) as exc_info:
        validate_create_item_payload(payload)
    assert "項目標題與負責人姓名為必填欄位，且不可為空白" in str(exc_info.value)


@pytest.mark.parametrize("bad_priority", ["URGENT", "high", "", 123])
def test_validate_create_item_rejects_invalid_priority(bad_priority):
    with pytest.raises(ValidationError):
        validate_create_item_payload(
            {"title": "合約審核", "owner_name": "林雅婷", "priority": bad_priority}
        )


def test_validate_status_filter():
    assert validate_status_filter(None) is None
    assert validate_status_filter("   ") is None
    assert validate_status_filter("PENDING") == "PENDING"
    with pytest.raises(ValidationError):
        validate_status_filter("UNKNOWN")


def test_post_items_success(client):
    mock_created = {
        "id": 1,
        "title": "Q4 供應商合約審核",
        "owner_name": "林雅婷",
        "priority": "HIGH",
        "status": "PENDING",
        "created_at": "2026-12-07T15:30:00.000Z",
    }
    with patch("app.insert_item", return_value=mock_created) as mock_insert:
        res = client.post(
            "/api/items",
            json={"title": "  Q4 供應商合約審核 ", "owner_name": "林雅婷 ", "priority": "HIGH"},
        )

    assert res.status_code == 201
    assert res.get_json() == {"status": "success", "data": mock_created}
    mock_insert.assert_called_once_with(
        title="Q4 供應商合約審核",
        owner_name="林雅婷",
        priority="HIGH",
        actor_id=None,
    )


def test_post_items_validation_error_returns_400(client):
    res = client.post("/api/items", json={"title": "   ", "owner_name": "林雅婷"})
    assert res.status_code == 400
    assert res.get_json() == {
        "status": "error",
        "message": "項目標題與負責人姓名為必填欄位，且不可為空白",
    }


def test_get_items_all_and_filtered(client):
    sample_items = [
        {
            "id": 2,
            "title": "每月對帳",
            "owner_name": "王小明",
            "priority": "MEDIUM",
            "status": "PENDING",
            "created_at": "2026-12-08T09:00:00.000Z",
        },
        {
            "id": 1,
            "title": "Q4 供應商合約審核",
            "owner_name": "林雅婷",
            "priority": "HIGH",
            "status": "PENDING",
            "created_at": "2026-12-07T15:30:00.000Z",
        },
    ]

    with patch("app.fetch_items", return_value=sample_items) as mock_fetch:
        res = client.get("/api/items?status=PENDING")

    assert res.status_code == 200
    assert res.get_json() == {"status": "success", "data": sample_items}
    mock_fetch.assert_called_once_with(status_filter="PENDING")


def test_get_items_invalid_status_returns_400(client):
    res = client.get("/api/items?status=INVALID")
    assert res.status_code == 400
    assert res.get_json()["status"] == "error"


def test_build_engine_config_applies_ssl_for_supabase(monkeypatch):
    from db import build_engine_config, get_database_url

    monkeypatch.setenv(
        "DATABASE_URL",
        "postgres://postgres.proj:secret@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres",
    )
    monkeypatch.delenv("DB_SSLMODE", raising=False)

    url = get_database_url()
    assert url.startswith("postgresql+psycopg2://")

    dsn, connect_args = build_engine_config()
    assert dsn.startswith("postgresql+psycopg2://")
    assert connect_args["sslmode"] == "require"
    assert connect_args["connect_timeout"] == 10


def test_build_engine_config_skips_forced_ssl_for_localhost(monkeypatch):
    from db import build_engine_config

    monkeypatch.setenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/enterprise_ops")
    monkeypatch.delenv("DB_SSLMODE", raising=False)

    _dsn, connect_args = build_engine_config()
    assert "sslmode" not in connect_args


def test_register_and_login_flow(client):
    from auth import hash_password

    created_user = {
        "id": 7,
        "email": "operator@company.com",
        "full_name": "林雅婷",
        "role": "OPERATOR",
        "is_active": True,
    }
    with (
        patch("app.get_user_by_email", return_value=None),
        patch("app.create_user", return_value=created_user) as mock_create,
    ):
        reg_res = client.post(
            "/api/auth/register",
            json={
                "email": " Operator@Company.com ",
                "password": "secret123",
                "full_name": " 林雅婷 ",
            },
        )

    assert reg_res.status_code == 201
    reg_body = reg_res.get_json()
    assert reg_body["status"] == "success"
    assert reg_body["data"]["user"] == created_user
    assert reg_body["data"]["access_token"]
    mock_create.assert_called_once_with(
        email="operator@company.com",
        password="secret123",
        full_name="林雅婷",
    )

    stored_user = {
        **created_user,
        "password_hash": hash_password("secret123"),
        "is_deleted": False,
    }
    with (
        patch("app.get_user_by_email", return_value=stored_user),
        patch("app.record_audit_log") as mock_audit,
    ):
        login_res = client.post(
            "/api/auth/login",
            json={"email": "operator@company.com", "password": "secret123"},
        )

    assert login_res.status_code == 200
    login_body = login_res.get_json()
    assert login_body["data"]["user"] == created_user
    token = login_body["data"]["access_token"]
    mock_audit.assert_called_once()

    with patch("app.get_user_by_id", return_value=stored_user):
        me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert me_res.status_code == 200
    assert me_res.get_json()["data"] == created_user


def test_login_invalid_credentials_returns_401(client):
    with patch("app.get_user_by_email", return_value=None):
        res = client.post(
            "/api/auth/login",
            json={"email": "nobody@company.com", "password": "wrong"},
        )
    assert res.status_code == 401
    assert res.get_json()["status"] == "error"


def test_register_concurrent_unique_violation_returns_409(client):
    from sqlalchemy.exc import IntegrityError

    with (
        patch("app.get_user_by_email", return_value=None),
        patch(
            "app.create_user",
            side_effect=IntegrityError("INSERT", {}, Exception("duplicate key")),
        ),
    ):
        res = client.post(
            "/api/auth/register",
            json={
                "email": "race@company.com",
                "password": "secret123",
                "full_name": "測試人員",
            },
        )
    assert res.status_code == 409
    assert res.get_json()["message"] == "此 Email 已被註冊"
