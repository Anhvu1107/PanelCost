from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.main import app
from backend.models import LoginSession, Quote, User

from .conftest import logged
from .test_prices import confirm, path, quotes, upload

url = quotes + "/PC-001"


def test_permissions(db, client):
    anon = TestClient(app)
    assert anon.get(quotes).status_code == 401
    assert anon.post(quotes + "/preview", json={}).status_code == 401
    assert (
        anon.post(
            "/api/v1/auth/login", json={"username": "manager", "password": "wrong"}
        ).status_code
        == 401
    )
    assert db.get(User, "sales").password_hash.startswith("$argon2id$")
    warehouse = logged("warehouse")
    assert (
        warehouse.post(
            url + "/approve", json={"revision": 1, "price_id": 1}
        ).status_code
        == 403
    )
    assert warehouse.get(quotes).status_code == 403
    assert db.get(Quote, "PC-001").status == "sent"
    sales = logged("sales")
    assert sales.post(path + "/1/confirm").status_code == 403
    assert (
        sales.post(url + "/approve", json={"revision": 1, "price_id": 1}).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/auth/logout", headers={"Origin": "https://example.invalid"}
        ).status_code
        == 403
    )


def test_logout_expiry(client, db):
    old = client.cookies.get("panel_session")
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get(quotes).status_code == 401
    client.cookies.set("panel_session", old)
    assert client.get(quotes).status_code == 401
    sales = logged("sales")
    db.scalar(select(LoginSession)).expires_at = datetime.now(UTC) - timedelta(
        minutes=1
    )
    db.commit()
    assert sales.get(quotes).status_code == 401


def test_two_managers(client, db):
    other = logged("manager2")
    initial = client.get(url).json()
    confirm(client, upload(client).json())
    body = {"revision": 1, "price_id": initial["impact"]["price_id"], "reason": "Lý do"}
    assert client.post(url + "/approve", json=body).status_code == 409
    body["price_id"] = client.get(url).json()["impact"]["price_id"]
    assert (
        client.post(url + "/approve", json={**body, "reason": "   "}).status_code == 422
    )
    barrier = Barrier(2)

    def act(user):
        barrier.wait(timeout=10)
        return user.post(url + "/approve", json=body).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(act, [client, other])) == [200, 409]
    records = client.get(url + "/approvals").json()
    assert len(records) == 1
    log = records[0]
    assert log["user"] in ["manager", "manager2"] and log["at"] and log["version"] == 1
    assert (log["before"], log["after"], log["reason"]) == ("sent", "approved", "Lý do")
    assert client.get(url).json()["snapshot"] == initial["snapshot"]
