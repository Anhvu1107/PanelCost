"""Administration is reserved for active admins, never a grant on a staff profile."""

import os
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator
from sqlalchemy import delete, select, text

from .auth import authenticated, hasher, session_user
from .db import DB
from .models import AccountEvent, LoginSession, User
from .permissions import LABELS, PRESETS, REQUIRES, Role, identity

router = APIRouter(prefix="/api/v1/admin/users", tags=["Quản trị nhân viên"])
Password = Annotated[SecretStr, Field(min_length=12, max_length=256)]


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    role: Role
    permissions: list[str] | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        name = " ".join(value.split())
        if not name:
            raise ValueError("Thiếu họ tên")
        return name

    @field_validator("permissions")
    @classmethod
    def validate_grants(cls, values):
        if values is None:
            return None
        if len(set(values)) != len(values) or set(values) - LABELS.keys():
            raise ValueError("Quyền trùng hoặc không tồn tại")
        if any(REQUIRES[p] not in values for p in values if p in REQUIRES):
            raise ValueError("Thiếu quyền xem tương ứng")
        return [k for k in LABELS if k in values]


class CreateAccount(Profile):
    username: str = Field(pattern=r"^[a-z0-9][a-z0-9_.-]{2,63}$")
    password: Password


class EditAccount(Profile):
    revision: int = Field(ge=1, strict=True)
    password: Password | None = None


class SetStatus(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int = Field(ge=1)
    active: bool


def administrator(
    request: Request, db: DB, actor: Annotated[User, Depends(authenticated)]
):
    if actor.role != "admin":
        raise HTTPException(403, "Chỉ quản trị viên được quản lý tài khoản.")
    if request.method == "POST":
        # Serialize cross-admin edits, then recheck the caller after any wait.
        db.execute(text("SELECT pg_advisory_xact_lock(73162891)"))
        actor = session_user(request, db)
        if not actor or actor.role != "admin":
            raise HTTPException(401, "Vui lòng đăng nhập lại.")
    return actor


Admin = Annotated[User, Depends(administrator)]


def view(user):
    return {
        **identity(user),
        "custom": user.permissions is not None,
        "active": user.active,
        "revision": user.revision,
    }


def hash_password(value):
    password = value.get_secret_value()
    if len(password.strip()) < 12 or password == os.getenv("DEMO_PASSWORD"):
        raise HTTPException(422, "Dùng mật khẩu riêng từ 12 ký tự, khác mật khẩu demo.")
    return hasher.hash(password)


def target(db, username, revision):
    user = db.get(User, username, with_for_update=True, populate_existing=True)
    if not user:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if revision != user.revision:
        raise HTTPException(
            409, "Tài khoản vừa thay đổi. Tải lại danh sách trước khi sửa."
        )
    return user


def record(db, actor, user, before=None, reset=False):
    if before is not None:
        user.revision += 1
    db.flush()
    after = view(user)
    if before and (
        reset or any(before[k] != after[k] for k in ("role", "permissions", "active"))
    ):
        db.execute(delete(LoginSession).filter_by(username=user.username))
    db.add(
        AccountEvent(
            actor=actor.username,
            username=user.username,
            before=before,
            after=after,
            password_reset=reset,
        )
    )
    return after


@router.get("")
def listing(db: DB, actor: Admin):
    return {
        "users": [view(u) for u in db.scalars(select(User).order_by(User.username))],
        "presets": PRESETS,
        "labels": LABELS,
        "requires": REQUIRES,
    }


@router.post("", status_code=201)
def create(data: CreateAccount, db: DB, actor: Admin):
    if db.get(User, data.username):
        raise HTTPException(409, "Tên đăng nhập đã tồn tại.")
    user = User(
        username=data.username,
        name=data.name,
        role=data.role,
        permissions=data.permissions,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    return record(db, actor, user)


@router.post("/{username}")
def edit(username: str, data: EditAccount, db: DB, actor: Admin):
    user = target(db, username, data.revision)
    before = view(user)
    if username == actor.username and data.role != "admin":
        raise HTTPException(409, "Không thể tự bỏ vai trò quản trị viên.")
    if user.role != "admin" and data.role == "admin" and not data.password:
        raise HTTPException(422, "Cần đặt mật khẩu mới khi cấp vai trò quản trị viên.")
    if data.password:
        user.password_hash = hash_password(data.password)
    if data.role != user.role or "permissions" in data.model_fields_set:
        user.permissions = data.permissions
    user.name = data.name
    user.role = data.role
    return record(db, actor, user, before, data.password is not None)


@router.post("/{username}/status")
def status(username: str, data: SetStatus, db: DB, actor: Admin):
    if username == actor.username:
        raise HTTPException(409, "Không thể tự khóa tài khoản đang đăng nhập.")
    user = target(db, username, data.revision)
    before = view(user)
    if data.active == user.active:
        return before
    user.active = data.active
    return record(db, actor, user, before)
