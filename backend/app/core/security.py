"""Authentication primitives — password hashing, JWT issue/verify, role enum.

Implements IA-2 (identification/authentication), IA-5 (authenticator management),
AC-3 (access enforcement) building blocks.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import Enum

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


class Role(str, Enum):
    REQUESTER = "requester"
    SYSTEM_OWNER = "system_owner"
    SECURITY_REVIEWER = "security_reviewer"
    NETWORK_REVIEWER = "network_reviewer"
    ISSM = "issm"
    AO = "ao"  # AO/AODR
    FIREWALL_IMPLEMENTER = "firewall_implementer"
    AUDITOR = "auditor"
    ADMIN = "admin"


def hash_password(p: str) -> str:
    return _pwd.hash(p)


def verify_password(p: str, hashed: str) -> bool:
    return _pwd.verify(p, hashed)


def create_access_token(*, subject: str, roles: list[str], extra: dict | None = None) -> str:
    s = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "roles": roles,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=s.access_token_minutes)).timestamp()),
        "iss": s.issuer,
        "aud": s.audience,
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, s.secret_key, algorithm="HS256")


def decode_token(token: str) -> dict:
    s = get_settings()
    try:
        return jwt.decode(
            token, s.secret_key, algorithms=["HS256"], audience=s.audience, issuer=s.issuer
        )
    except JWTError as e:  # pragma: no cover - defensive
        raise ValueError(f"invalid token: {e}") from e
