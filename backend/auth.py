import os
import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Annotated

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import delete, select

from .db import DB, DEMO, today
from .models import LoginSession, User
from .permissions import grants
from .permissions import identity as user_identity

router = APIRouter(prefix="/api/v1/auth", tags=["Đăng nhập"])
hasher = PasswordHasher(type=Type.ID)
COOKIE = "panel_session"
LIFETIME = 8 * 3600


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=256)


def digest(token):
    return sha256(token.encode()).hexdigest()


def session_user(request: Request, db: DB):
    key = request.cookies.get(COOKIE)
    session = db.get(LoginSession, digest(key), populate_existing=True) if key else None
    if session and session.expires_at > datetime.now(UTC):
        user = db.get(User, session.username, populate_existing=True)
        if user and user.active:
            return user
    return None


cookie_scheme = APIKeyCookie(name=COOKIE, auto_error=False)


def authenticated(
    request: Request, db: DB, _cookie: Annotated[str | None, Depends(cookie_scheme)]
):
    user = session_user(request, db)
    if user is None:
        raise HTTPException(401, "Vui lòng đăng nhập lại.")
    return user


def require(permission: str):
    def check(user: Annotated[User, Depends(authenticated)]):
        if permission not in grants(user):
            raise HTTPException(403, "Tài khoản không có quyền thực hiện.")
        return user

    return Depends(check)


Approver = Annotated[User, require("quotes.approve")]
Reconciler = Annotated[User, require("reconciliation.confirm")]
StockReader = Annotated[User, require("stock.read")]
StockReturner = Annotated[User, require("stock.return")]


def profile(user):
    return {
        "user": user_identity(user) if user else None,
        "date": today(),
        "demo": DEMO,
    }


@router.get("/session")
def identity(request: Request, db: DB):
    return profile(session_user(request, db))


@router.post("/login")
def login(data: Credentials, request: Request, response: Response, db: DB):
    user = db.scalar(
        select(User).filter_by(username=data.username).with_for_update(read=True)
    )
    try:
        if (
            not user
            or not user.active
            or not hasher.verify(user.password_hash, data.password.get_secret_value())
        ):
            raise VerificationError()
    except VerificationError as exc:
        raise HTTPException(401, "Sai tài khoản hoặc mật khẩu.") from exc
    old = request.cookies.get(COOKIE, "")
    now = datetime.now(UTC)
    db.execute(
        delete(LoginSession).where(
            (LoginSession.digest == digest(old)) | (LoginSession.expires_at <= now)
        )
    )
    token = secrets.token_urlsafe(32)
    db.add(
        LoginSession(
            digest=digest(token),
            username=user.username,
            expires_at=now + timedelta(seconds=LIFETIME),
        )
    )
    response.set_cookie(
        COOKIE,
        token,
        max_age=LIFETIME,
        httponly=True,
        secure=not DEMO,
        samesite="strict",
        path="/api",
    )
    return profile(user)


@router.post("/logout")
def logout(request: Request, response: Response, db: DB):
    db.execute(
        delete(LoginSession).filter_by(digest=digest(request.cookies.get(COOKIE, "")))
    )
    response.delete_cookie(
        COOKIE, path="/api", httponly=True, samesite="strict", secure=not DEMO
    )
    return profile(None)


def seed_passwords():
    password = os.getenv("DEMO_PASSWORD", "")
    admin_password = os.getenv("ADMIN_PASSWORD", "")
    if not DEMO:
        raise RuntimeError("Seed only in development/test")
    shared = (
        os.getenv("APP_ENV") == "development"
        and os.getenv("ALLOW_SHARED_DEMO_PASSWORD") == "1"
        and password == admin_password
        and len(password.strip()) >= 6
    )
    if not shared:
        if len(password.strip()) < 12:
            raise RuntimeError("Set DEMO_PASSWORD (12+ characters).")
        if len(admin_password.strip()) < 12 or admin_password == password:
            raise RuntimeError("Use a separate ADMIN_PASSWORD (12+ characters).")
    return password, admin_password


def seed_users(db):
    password, admin_password = seed_passwords()
    for username, role, name in [
        ("admin", "admin", "Quản trị viên"),
        ("sales", "sales", "Anh Vũ"),
        ("manager", "manager", "Anh Vũ"),
        ("manager2", "manager", "Hà Anh"),
        ("warehouse", "warehouse", "Minh Kho"),
    ]:
        if not db.get(User, username):
            db.add(
                User(
                    username=username,
                    password_hash=hasher.hash(
                        admin_password if username == "admin" else password
                    ),
                    role=role,
                    name=name,
                )
            )
    db.flush()
