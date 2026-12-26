from datetime import date

from sqlalchemy import func, select

from backend.models import Price, Quote, Version
from backend.seed import seed

from .test_preview import sample

url = "/api/v1/quotes"
body = {
    "code": "PC-202",
    "project": "Xưởng thử",
    "customer": "An",
    "locked_m2": "0",
    "inputs": sample,
}


def test_seed_twice(client, db):
    seed(db)
    db.commit()
    assert len(client.get(url).json()["quotes"]) == 5
    assert db.scalar(select(func.count()).select_from(Version)) == 5
    assert len(client.get(url + "/PC-001").json()["lines"]) == 4
    for i in range(2, 6):
        q = client.get(url + f"/PC-00{i}").json()
        assert q["inputs"] is None and q["lines"] == []


def test_history(client, db):
    assert client.post(url, json=body).status_code == 201
    assert client.post(url, json=body).status_code == 409
    path = url + "/PC-202"
    assert client.post(path + "/send", json={"revision": 1}).status_code == 200
    old = client.get(path).json()
    db.add(Price(sku="TON-045", price=98000, effective_date=date(2027, 1, 19)))
    db.commit()
    assert client.get(path).json() == old
    data = {"inputs": {**sample, "sale_vnd": "31000000"}, "revision": 2}
    assert client.post(path + "/versions", json=data).json()["version"] == 2
    assert client.post(path + "/versions", json=data).status_code == 409
    original = client.get(path + "?version=1").json()
    assert (
        original["inputs"] == old["inputs"]
        and original["snapshot"] == old["snapshot"]
        and original["lines"] == old["lines"]
    )
    assert original["sent_at"] == old["sent_at"]


def test_signed(client, db):
    db.get(Quote, "PC-001").status = "signed"
    db.commit()
    assert (
        client.post(
            url + "/PC-001/versions", json={"inputs": sample, "revision": 1}
        ).status_code
        == 409
    )


def test_locked_quantity_requires_evidence(client):
    for qty in (-1, 211, 100):
        result = client.post(url, json={**body, "locked_m2": qty})
        assert result.status_code == 422
    assert client.get(url + "/PC-202").status_code == 404
    assert (
        client.post(
            url, json={**body, "locked_m2": 100, "lock_ref": "CHOT-101"}
        ).status_code
        == 201
    )
    assert client.get(url + "/PC-202").json()["lock_ref"] == "CHOT-101"


def test_no_send_unverified(client):
    assert client.post(url, json={**body, "locked_m2": None}).status_code == 201
    assert client.post(url + "/PC-202/send", json={"revision": 1}).status_code == 422
    assert client.get(url + "/PC-202").json()["status"] == "draft"
