import json
import os
from concurrent.futures import ThreadPoolExecutor
from secrets import token_urlsafe
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.main import app
from backend.models import AccountEvent, User
from backend.permissions import LABELS, PRESETS, REQUIRES

from .conftest import logged
from .test_stock import move, slip

users = "/api/v1/admin/users"
auth = "/api/v1/auth/"
quotes = "/api/v1/quotes"


@pytest.fixture
def admin(db):
    return logged("admin")


def login(name, password, expected=200):
    client = TestClient(app)
    result = client.post(auth + "login", json={"username": name, "password": password})
    assert result.status_code == expected
    return client


def create(admin, name, **extra):
    data = {
        "username": name,
        "name": "Trần  Anh",
        "role": "sales",
        "password": token_urlsafe(24),
        **extra,
    }
    result = admin.post(users, json=data)
    assert result.status_code == 201
    assert data["password"] not in result.text and "password_hash" not in result.text
    assert result.json()["revision"] == 1 and result.json()["active"]
    return data["password"]


def test_catalog():
    assert set(PRESETS["admin"]) == set(LABELS)
    for values in PRESETS.values():
        assert len(set(values)) == len(values)
        assert all(
            k in LABELS and (k not in REQUIRES or REQUIRES[k] in values) for k in values
        )


@pytest.mark.parametrize("name", ["sales", "warehouse", "manager"])
def test_admin_only(name, db):
    assert TestClient(app).get(users).status_code == 401
    client = logged(name)
    assert client.get(users).status_code == 403
    for path in ("", "/manager", "/admin/status"):
        assert client.post(users + path, json={}).status_code == 403


def test_validation_and_self_protection(admin):
    login("admin", os.environ["DEMO_PASSWORD"], 401)
    assert (
        admin.post(
            users + "/admin/status", json={"active": False, "revision": 1}
        ).status_code
        == 409
    )
    assert (
        admin.post(
            users + "/admin", json={"name": "A", "role": "sales", "revision": 1}
        ).status_code
        == 409
    )
    body = {
        "username": "test.validation",
        "password": token_urlsafe(20),
        "name": "Minh",
        "role": "sales",
    }
    for invalid in [
        {"permissions": ["users.manage"]},
        {"permissions": ["stock.issue"]},
        {"role": "root"},
        {"active": True},
        {"name": " "},
        {"username": "A/B"},
        {"password": "short"},
        {"password": os.environ["DEMO_PASSWORD"]},
        {"permissions": ["quotes.read"] * 2},
    ]:
        result = admin.post(users, json={**body, **invalid})
        assert result.status_code == 422
        assert body["password"] not in result.text
    assert admin.post(users, json={**body, "username": "manager"}).status_code == 409
    assert (
        admin.post(
            users + "/missing/status", json={"active": False, "revision": 1}
        ).status_code
        == 404
    )


def test_lock_revoke_all_unlock_and_reset(admin, db):
    name = "trang.nv"
    path = users + "/" + name
    pw = create(admin, name)
    a, b = login(name, pw), login(name, pw)
    assert (
        admin.post(path + "/status", json={"revision": 1, "active": False}).status_code
        == 200
    )
    assert a.get(auth + "session").json()["user"] is None
    login(name, pw, 401)
    assert (
        admin.post(path + "/status", json={"revision": 1, "active": True}).status_code
        == 409
    )
    assert (
        admin.post(path + "/status", json={"revision": 2, "active": True}).status_code
        == 200
    )
    assert all(c.get(quotes).status_code == 401 for c in [a, b])
    old = login(name, pw)
    new = token_urlsafe(20)
    result = admin.post(
        path, json={"name": "Lê Trang", "password": new, "revision": 3, "role": "sales"}
    )
    assert result.status_code == 200 and result.json()["name"] == "Lê Trang"
    assert old.get(quotes).status_code == 401
    login(name, pw, 401)
    assert login(name, new).get(quotes).status_code == 200
    events = db.scalars(
        select(AccountEvent).filter_by(username=name).order_by(AccountEvent.id)
    ).all()
    assert (
        len(events) == 4
        and all(e.actor == "admin" for e in events)
        and events[-1].password_reset
    )
    assert events[1].before["active"] and not events[1].after["active"]
    assert db.get(User, name).password_hash.startswith("$argon2id$")
    content = admin.get(users).text + json.dumps([(e.before, e.after) for e in events])
    assert not any(v in content for v in [pw, new, "password", "argon2id"])


def test_limited_grants_override_role_and_restore(admin):
    name = "kho-01"
    path = users + "/" + name
    pw = create(
        admin, name, role="manager", permissions=["stock.read", "stock.receipt"]
    )
    staff = login(name, pw)
    assert staff.get("/api/v1/stock").status_code == 200
    for url in [
        quotes,
        quotes + "/PC-001",
        quotes + "/PC-001/approvals",
        "/api/v1/prices",
        "/api/v1/stock/returns/PC-001?lot=T-012",
        "/api/v1/orders/PC-001/reconciliation",
    ]:
        assert staff.get(url).status_code == 403
    for url in [
        quotes,
        quotes + "/preview",
        quotes + "/PC-001/versions",
        quotes + "/PC-001/send",
        quotes + "/PC-001/approve",
        "/api/v1/prices/preview",
        "/api/v1/prices/1/confirm",
        "/api/v1/orders/PC-001/reconciliation",
    ]:
        assert staff.post(url, json={}).status_code == 403
    for kind in ("ISSUE", "RETURN"):
        assert staff.post(move, json={**slip, "kind": kind}).status_code == 403
    assert (
        staff.post(move, json={**slip, "kind": "RECEIPT", "order": None}).status_code
        == 200
    )
    change = {"name": "An", "role": "manager"}
    assert (
        admin.post(path, json={**change, "revision": 1, "permissions": []}).json()[
            "permissions"
        ]
        == []
    )
    assert staff.get("/api/v1/stock").status_code == 401
    deny = login(name, pw)
    assert deny.get("/api/v1/stock").status_code == 403
    assert (
        admin.post(path, json={**change, "revision": 2, "permissions": None}).json()[
            "permissions"
        ]
        == PRESETS["manager"]
    )
    assert login(name, pw).get(quotes).status_code == 200


def test_grant_promotion_and_demotion(admin):
    name = "assistant"
    path = users + "/" + name
    old = create(
        admin, name, role="warehouse", permissions=["quotes.read", "quotes.approve"]
    )
    staff = login(name, old)
    assert staff.get(quotes).status_code == 200
    assert staff.post(quotes + "/PC-001/send", json={"revision": 1}).status_code == 403
    assert (
        staff.post(
            quotes + "/PC-001/approve", json={"revision": 1, "price_id": -1}
        ).status_code
        == 409
    )
    change = {"name": "An", "role": "admin", "revision": 1}
    assert admin.post(path, json=change).status_code == 422
    pw = token_urlsafe(20)
    assert admin.post(path, json={**change, "password": pw}).status_code == 200
    assert staff.get(quotes).status_code == 401
    login(name, old, 401)
    promoted = login(name, pw)
    assert promoted.get(users).status_code == 200
    assert (
        admin.post(path, json={**change, "revision": 2, "role": "sales"}).status_code
        == 200
    )
    assert promoted.get(users).status_code == 401
    assert login(name, pw).get(users).status_code == 403


def test_concurrent_edit(admin):
    create(admin, "nv-concurrent")
    clients = [admin, logged("admin")]
    barrier = Barrier(2)

    def update(i):
        barrier.wait(timeout=10)
        return (
            clients[i]
            .post(
                users + "/nv-concurrent",
                json={"role": "sales", "name": f"Nguyễn {i}", "revision": 1},
            )
            .status_code
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(update, range(2))) == [200, 409]


def test_read_permissions_do_not_allow_writes(admin):
    name = "read.only"
    reads = ["quotes.read", "prices.preview", "stock.read", "reconciliation.read"]
    staff = login(name, create(admin, name, role="manager", permissions=reads))
    for url in [
        quotes,
        quotes + "/PC-001/approvals",
        "/api/v1/prices",
        "/api/v1/stock",
        "/api/v1/orders/PC-001/reconciliation",
    ]:
        assert staff.get(url).status_code == 200
    for url in [
        quotes,
        quotes + "/preview",
        quotes + "/PC-001/versions",
        quotes + "/PC-001/send",
        quotes + "/PC-001/approve",
        "/api/v1/prices/1/confirm",
        "/api/v1/orders/PC-001/reconciliation",
    ]:
        assert staff.post(url, json={}).status_code == 403
    for kind in ("ISSUE", "RECEIPT", "RETURN"):
        assert staff.post(move, json={**slip, "kind": kind}).status_code == 403


def test_two_admins_cannot_lock_each_other(admin):
    first, second = "admin.one", "admin.two"
    first_client = login(first, create(admin, first, role="admin", permissions=[]))
    second_client = login(second, create(admin, second, role="admin", permissions=[]))
    barrier = Barrier(2)

    def lock(pair):
        client, target = pair
        barrier.wait(timeout=10)
        return client.post(
            users + "/" + target + "/status", json={"active": False, "revision": 1}
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(
            pool.map(lock, [(first_client, second), (second_client, first)])
        ) == [200, 401]
    assert sorted(c.get(users).status_code for c in [first_client, second_client]) == [
        200,
        401,
    ]


def test_shared_password_requires_explicit_development_opt_in(monkeypatch):
    from backend.auth import seed_passwords

    short = token_urlsafe(6)[:6]
    monkeypatch.setenv("ADMIN_PASSWORD", short)
    monkeypatch.setenv("DEMO_PASSWORD", short)
    monkeypatch.setenv("ALLOW_SHARED_DEMO_PASSWORD", "1")
    with pytest.raises(RuntimeError):
        seed_passwords()
    monkeypatch.setenv("APP_ENV", "development")
    assert seed_passwords() == (short, short)
    monkeypatch.delenv("ALLOW_SHARED_DEMO_PASSWORD")
    with pytest.raises(RuntimeError):
        seed_passwords()
