"""Request dependencies. Server-side AuthZ enforced here. AC-3, AC-6."""
from __future__ import annotations

from collections.abc import Iterable
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.security import Role, decode_token
from app.db.session import get_db
from app.models.user import User


def get_current_user(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        claims = decode_token(token)
    except ValueError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(e)) from e
    user = db.get(User, claims["sub"])
    if user is None or not user.is_active:
        # Fail closed (non-negotiable constraint).
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "user not active")
    request.state.actor = user
    return user


def require_roles(*allowed: Role | str):
    allow_set = {a.value if isinstance(a, Role) else a for a in allowed}

    def dep(user: User = Depends(get_current_user)) -> User:
        if Role.ADMIN.value in (user.roles or []):
            return user
        if not (set(user.roles or []) & allow_set):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "insufficient role")
        return user

    return dep


def require_any_authenticated(user: User = Depends(get_current_user)) -> User:
    return user


def has_role(user: User, *roles: Role | str) -> bool:
    targets = {r.value if isinstance(r, Role) else r for r in roles}
    return bool(set(user.roles or []) & (targets | {Role.ADMIN.value}))


def actor_roles(user: User) -> Iterable[str]:
    return user.roles or []
