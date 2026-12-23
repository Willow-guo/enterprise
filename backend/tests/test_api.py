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
