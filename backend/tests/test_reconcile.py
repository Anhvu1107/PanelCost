from decimal import Decimal as D

from sqlalchemy import select

from backend.models import Version
from backend.reconcile import breakdown
from backend.seed import seed

from .conftest import logged
from .test_stock import move, slip

url = "/api/v1/orders/PC-001/reconciliation"


def test_breakdown(db):
    v = db.scalar(select(Version).filter_by(code="PC-001"))
    for quantity in (D("205.00001"), D(210), D("220.08")):
        parts = breakdown(v, quantity, D("88123.245"))
        assert (
            D(parts["price_part"]) + D(parts["usage_part"])
            == D(parts["actual"]) - v.cost
        )


def test_fixture_after(db, client):
    seed(db, "after")
    db.commit()
    data = client.get(url).json()
    assert data["status"] == "ready"
    assert [
        data[key]
        for key in [
            "price_part",
            "usage_part",
            "delta",
            "actual",
            "contribution_vnd",
            "margin_pct",
        ]
    ] == ["1680000", "880000", "2560000", "28060000", "1940000", "6.47"]
    assert data["used"] == "220"
    assert D(data["price_part"]) + D(data["usage_part"]) == D(data["actual"]) - D(
        data["initial"]
    )
    assert logged("warehouse").get(url).status_code == 403


def test_missing_or_stale(db, client):
    seed(db, "before")
    db.commit()
    pending = client.get(url).json()
    assert pending["status"] == "pending" and "actual" not in pending
    wh = logged("warehouse")
    assert wh.post(move, json=slip).status_code == 200
    fresh = client.get(url).json()
    assert fresh["can_confirm"] and "actual" not in fresh
    body = {
        "revision": fresh["revision"],
        "movement_ids": pending["movement_ids"],
        "reference": "HD-01",
        "actual_price": 90000,
        "confirmed": True,
    }
    assert client.post(url, json=body).status_code == 409
    body["movement_ids"] = fresh["movement_ids"]
    assert logged("sales").post(url, json=body).status_code == 403
    assert client.post(url, json={**body, "confirmed": False}).status_code == 422
    assert client.post(url, json=body).json()["actual"] == "28500000"
    assert (
        wh.post(move, json={**slip, "reference": "PT-005", "key": "PT-005"}).status_code
        == 200
    )
    assert client.get(url).json()["status"] == "pending"


def test_separate_scenario(db, client):
    seed(db, "after")
    v = db.scalar(select(Version).filter_by(code="PC-001"))
    v.locked = 100
    db.commit()
    assert client.get(url).json()["status"] == "pending"
    assert not client.get(url.replace("PC-001", "PC-002")).json()["can_confirm"]
