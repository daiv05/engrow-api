from datetime import datetime, timedelta, timezone

import jwt
from jwt import PyJWTError as JWTError
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _create_token(data: dict, expire_delta: timedelta) -> str:
    payload = data.copy()
    now = datetime.now(timezone.utc)
    payload["iat"] = now
    payload["exp"] = now + expire_delta
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_access_token(user_id: int) -> str:
    return _create_token(
        {"sub": str(user_id), "type": "access"},
        timedelta(minutes=settings.access_token_expire_minutes),
    )


def create_refresh_token(user_id: int) -> str:
    return _create_token(
        {"sub": str(user_id), "type": "refresh"},
        timedelta(days=settings.refresh_token_expire_days),
    )


def create_reset_token(user_id: int) -> str:
    return _create_token(
        {"sub": str(user_id), "type": "password_reset"},
        timedelta(minutes=settings.reset_token_expire_minutes),
    )


def decode_token_claims(token: str, expected_type: str) -> tuple[int, datetime]:
    """Decode a JWT and return the user_id and issue time. Raises JWTError on any failure."""
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
        options={"require": ["exp", "iat", "sub"]},
    )
    if payload.get("type") != expected_type:
        raise JWTError("Invalid token type")
    try:
        user_id = int(payload["sub"])
        issued_at = datetime.fromtimestamp(payload["iat"], tz=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        raise JWTError("Invalid claims")
    return user_id, issued_at


def decode_token(token: str, expected_type: str) -> int:
    """Decode a JWT and return the user_id. Raises JWTError on any failure."""
    return decode_token_claims(token, expected_type)[0]


def issued_before_password_change(issued_at: datetime, password_changed_at: datetime | None) -> bool:
    """Return True when a token was issued before the user's last password change."""
    if password_changed_at is None:
        return False
    return issued_at <= password_changed_at.replace(microsecond=0, tzinfo=timezone.utc)
