from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from backend.db import engine
from backend.models import Lot, Movement, Quote, User
from backend.seed import seed
from backend.stock import Slip, transact

from .conftest import logged

path = "/api/v1/stock"
move = path + "/movements"
slip = {
    "key": "PT-004",
    "reference": "PT-004",
    "kind": "RETURN",
    "lot": "T-012",
    "unit": "m2",
    "quantity": "5",
    "order": "PC-001",
    "note": "Tôn dư còn sử dụng được",
}


def test_replay_and_units(db, client):
    assert client.post(move, json=slip).status_code == 403
    seed(db, "before")
    db.commit()
    warehouse = logged("warehouse")
    status = client.get(path).json()
    assert status["lots"][0]["on_hand"] == "175" and len(status["movements"]) == 4
    assert warehouse.post(move, json={**slip, "unit": "kg"}).status_code == 422
    assert warehouse.post(move, json={**slip, "lot": "T-015"}).status_code == 409
    assert warehouse.post(move, json={**slip, "quantity": 226}).status_code == 409
    first = warehouse.post(move, json=slip)
    assert first.status_code == 200
    assert first.json() == warehouse.post(move, json=slip).json()
    assert warehouse.post(move, json={**slip, "quantity": 8}).status_code == 409
    assert warehouse.post(move, json={**slip, "key": "other"}).status_code == 409
    data = client.get(path).json()
    assert len(data["movements"]) == 5
    assert data["selected"]["used"] == "220"
    assert (data["lots"][0]["on_hand"], data["lots"][0]["available"]) == ("180", "80")
    assert [lot["sku"] for lot in data["lots"] if lot["low"]] == ["PU-100"]


def test_after_and_retry(db, client):
    seed(db, "after")
    seed(db, "after")
    db.commit()
    assert logged("warehouse").post(move, json=slip).json()["used"] == "220"
    assert client.get(path).json()["lots"][0]["on_hand"] == "180"


def test_approval_no_movement(client, db):
    order = "/api/v1/quotes/PC-001"
    info = client.get(order).json()
    before = client.get(path).json()
    assert (
        client.post(
            order + "/approve",
            json={"price_id": info["impact"]["price_id"], "revision": 1},
        ).status_code
        == 200
    )
    after = client.get(path).json()
    assert before["lots"] == after["lots"]
    assert before["movements"] == after["movements"] == []


def test_oversell_two_connections(db):
    db.get(Quote, "PC-001").status = "approved"
    db.add(
        Lot(sku="TON-045", code="TEN", opening=10, on_hand=10, reserved=0, minimum=2)
    )
    db.commit()
    barrier = Barrier(2)

    def issue(ref):
        with Session(engine) as connection:
            pid = connection.scalar(text("select pg_backend_pid()"))
            user = connection.get(User, "warehouse")
            data = Slip(
                **{
                    **slip,
                    "key": ref,
                    "reference": ref,
                    "kind": "ISSUE",
                    "lot": "TEN",
                    "quantity": 8,
                }
            )
            barrier.wait(timeout=10)
            try:
                transact(connection, data, user)
                connection.commit()
                return pid, 200
            except HTTPException as exc:
                connection.rollback()
                return pid, exc.status_code

    with ThreadPoolExecutor(2) as pool:
        outcomes = list(pool.map(issue, ["A1", "A2"]))
    assert len({pid for pid, _ in outcomes}) == 2
    assert sorted(code for _, code in outcomes) == [200, 409]
    assert db.get(Lot, "TEN").on_hand == 2
    assert db.scalar(select(func.count()).select_from(Movement)) == 1


def test_return_over_net_wrong_order_and_reserved(db):
    seed(db, "before")
    db.get(Quote, "PC-002").status = "approved"
    db.commit()
    wh = logged("warehouse")
    assert wh.post(move, json={**slip, "order": "PC-002"}).status_code == 409
    assert (
        wh.post(move, json={**slip, "quantity": 76, "kind": "ISSUE"}).status_code == 409
    )
    assert wh.post(move, json={**slip, "quantity": 220}).status_code == 200
    assert (
        wh.post(
            move, json={**slip, "key": "pt-other", "reference": "PT-005", "quantity": 6}
        ).status_code
        == 409
    )
    assert db.get(Lot, "T-012").on_hand == 395
