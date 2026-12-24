import re

ALLOWED_PRIORITIES = ("HIGH", "MEDIUM", "LOW")
ALLOWED_STATUSES = ("PENDING", "IN_PROGRESS", "COMPLETED")
MAX_TITLE_LENGTH = 100
MAX_OWNER_NAME_LENGTH = 50
MAX_EMAIL_LENGTH = 120
MAX_FULL_NAME_LENGTH = 50
MIN_PASSWORD_LENGTH = 6
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ValidationError(ValueError):
    """Raised when request payload or query parameters fail spec validation."""


def validate_create_item_payload(payload: object) -> dict:
    """Validate and normalize POST /api/items JSON payload."""
    if not isinstance(payload, dict):
        raise ValidationError("項目標題與負責人姓名為必填欄位，且不可為空白")

    raw_title = payload.get("title")
    raw_owner = payload.get("owner_name")

    if not isinstance(raw_title, str) or not isinstance(raw_owner, str):
        raise ValidationError("項目標題與負責人姓名為必填欄位，且不可為空白")

    title = raw_title.strip()
    owner_name = raw_owner.strip()

    if not title or not owner_name:
        raise ValidationError("項目標題與負責人姓名為必填欄位，且不可為空白")

    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError(f"項目標題長度不可超過 {MAX_TITLE_LENGTH} 字元")

    if len(owner_name) > MAX_OWNER_NAME_LENGTH:
        raise ValidationError(f"負責人姓名長度不可超過 {MAX_OWNER_NAME_LENGTH} 字元")

    priority = payload.get("priority")
    if priority is None:
        priority = "MEDIUM"
    elif not isinstance(priority, str) or priority not in ALLOWED_PRIORITIES:
        raise ValidationError("優先級（priority）僅允許 'HIGH'、'MEDIUM' 或 'LOW'")

    return {
        "title": title,
        "owner_name": owner_name,
        "priority": priority,
    }


def validate_status_filter(status_param: str | None) -> str | None:
    """Validate optional GET /api/items ?status= query parameter."""
    if status_param is None:
        return None

    trimmed = status_param.strip()
    if not trimmed:
        return None

    if trimmed not in ALLOWED_STATUSES:
        raise ValidationError("執行狀態（status）僅允許 'PENDING'、'IN_PROGRESS' 或 'COMPLETED'")

    return trimmed


def validate_register_payload(payload: object) -> dict:
    """Validate and normalize POST /api/auth/register JSON payload."""
    if not isinstance(payload, dict):
        raise ValidationError("請提供有效的註冊資料")

    raw_email = payload.get("email")
    raw_password = payload.get("password")
    raw_full_name = payload.get("full_name")

    if (
        not isinstance(raw_email, str)
        or not isinstance(raw_password, str)
        or not isinstance(raw_full_name, str)
    ):
        raise ValidationError("Email、密碼與姓名皆為必填欄位")

    email = raw_email.strip().lower()
    full_name = raw_full_name.strip()

    if not email or not full_name:
        raise ValidationError("Email 與姓名不可為空白")

    if len(email) > MAX_EMAIL_LENGTH or not EMAIL_PATTERN.match(email):
        raise ValidationError("Email 格式不正確或超過長度限制")

    if len(full_name) > MAX_FULL_NAME_LENGTH:
        raise ValidationError(f"姓名長度不可超過 {MAX_FULL_NAME_LENGTH} 字元")

    if len(raw_password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f"密碼長度至少須為 {MIN_PASSWORD_LENGTH} 個字元")

    return {
        "email": email,
        "password": raw_password,
        "full_name": full_name,
    }


def validate_login_payload(payload: object) -> dict:
    """Validate and normalize POST /api/auth/login JSON payload."""
    if not isinstance(payload, dict):
        raise ValidationError("請提供帳號與密碼")

    raw_email = payload.get("email")
    raw_password = payload.get("password")

    if not isinstance(raw_email, str) or not isinstance(raw_password, str):
        raise ValidationError("Email 與密碼皆為必填欄位")

    email = raw_email.strip().lower()
    if not email or not raw_password:
        raise ValidationError("Email 與密碼不可為空白")

    return {
        "email": email,
        "password": raw_password,
    }
