from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginIn, TokenOut, UserOut
from app.services.audit import record

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    ip = request.client.host if request.client else None
    if not user or not user.hashed_password or not verify_password(payload.password, user.hashed_password):
        record(
            db, actor=None, action="auth.login", object_type="user",
            object_id=user.id if user else None, source_ip=ip, result="failure",
            error="invalid credentials",
            after={"email": payload.email},
        )
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid credentials")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "account disabled")
    token = create_access_token(subject=user.id, roles=user.roles or [])
    record(db, actor=user, action="auth.login", object_type="user", object_id=user.id, source_ip=ip)
    db.commit()
    return TokenOut(access_token=token, roles=user.roles or [], user_id=user.id)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)
