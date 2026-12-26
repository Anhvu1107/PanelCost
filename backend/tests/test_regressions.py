"""Regression tests from the handover review. All use a dedicated PostgreSQL schema."""

from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from backend.main import app
from backend.models import Lot, Movement, Price, Proof, User
from backend.seed import seed

from .conftest import logged
from .test_prices import confirm, raw, upload
from .test_reconcile import url
from .test_stock import move, slip


def test_blank_order_returns_validation_error(db):
    account = logged("warehouse")
    client = TestClient(app, raise_server_exceptions=False)
    client.cookies.update(account.cookies)
    initial = db.get(Lot, slip["lot"]).on_hand
    for kind in ("ISSUE", "RETURN"):
        response = client.post(move, json={**slip, "kind": kind, "order": "   "})
        assert response.status_code == 422
    db.expire_all()
    assert db.get(Lot, slip["lot"]).on_hand == initial
    assert not db.scalar(select(Movement))


def test_numeric_confirmation_does_not_replace_consent(client, db):
    seed(db, "before")
    db.commit()
    assert logged("warehouse").post(move, json=slip).status_code == 200
    report = client.get(url).json()
    body = {
        "revision": report["revision"],
        "reference": "HD-2",
        "actual_price": 88000,
        "movement_ids": report["movement_ids"],
        "confirmed": 1,
    }
    assert client.post(url, json=body).status_code == 422
    assert db.scalar(select(Proof)) is None


def test_price_preview_loses_validity_if_prior_price_changes(client, db):
    next_day = raw.replace(b"2027-01-18", b"2027-01-19")
    batch = upload(client, next_day).json()
    assert batch["rows"][0]["old"] == "80000"
    db.add(Price(sku="TON-045", price=Decimal(83000), effective_date=date(2027, 1, 18)))
    db.commit()
    assert confirm(client, batch).status_code == 409
    assert not db.scalar(select(Price).filter_by(effective_date=date(2027, 1, 19)))
    updated = upload(client, next_day).json()
    assert updated["rows"][0]["old"] == "83000"
    assert confirm(client, updated).json()["inserted"] == 2


def test_malformed_price_and_day_are_not_silently_accepted(client):
    body = b"sku,unit,price_vnd,effective_date\nTON-045,m2,88_000,2027-01-18\nTON-050,m2,97000,2027-W03-1"
    batch = upload(client, body).json()
    assert [r["status"] for r in batch["rows"]] == ["invalid", "invalid"]
    assert confirm(client, batch).json()["inserted"] == 0


def test_stale_order_does_not_select_an_unrelated_job(client, db):
    seed(db, "before")
    db.commit()
    assert client.get("/api/v1/stock?order=PC-404").json()["selected"] is None


def test_multiple_effective_dates_in_one_file(client):
    batch = upload(
        client,
        b"sku,unit,price_vnd,effective_date\nTON-045,m2,88000,2027-01-18\nTON-045,m2,99000,2027-01-19",
    ).json()
    assert confirm(client, batch).json()["inserted"] == 2
    prices = [r for r in client.get("/api/v1/prices").json() if r["sku"] == "TON-045"]
    assert [r["price"] for r in prices] == ["99000", "88000", "80000"]
    assert all(r["unit"] == "m2" for r in prices)
    assert client.get("/api/v1/quotes/PC-001").json()["impact"]["unit_price"] == "88000"


def test_issue_rollback_after_both_writes(db):
    seed(db, "before")
    db.commit()
    warehouse = logged("warehouse")
    opening = db.get(Lot, slip["lot"]).on_hand

    def fail_after_writes(session, flush_context):
        if any(
            isinstance(row, Movement) and row.reference == "PX-FAIL"
            for row in session.new
        ):
            # Both writes have reached PostgreSQL, but the HTTP transaction is still open.
            connection = session.connection()
            assert (
                connection.scalar(select(Lot.on_hand).where(Lot.code == slip["lot"]))
                == opening - 5
            )
            assert connection.scalar(
                select(Movement.reference).where(Movement.reference == "PX-FAIL")
            )
            raise RuntimeError("forced failure after flush")

    request = {**slip, "key": "PX-FAIL", "reference": "PX-FAIL", "kind": "ISSUE"}
    event.listen(Session, "after_flush", fail_after_writes)
    try:
        with pytest.raises(RuntimeError, match="forced failure after flush"):
            warehouse.post(move, json=request)
    finally:
        event.remove(Session, "after_flush", fail_after_writes)
    db.expire_all()
    assert db.get(Lot, slip["lot"]).on_hand == opening
    assert not db.scalar(select(Movement).filter_by(reference="PX-FAIL"))
    assert warehouse.post(move, json=request).status_code == 200
    db.expire_all()
    assert db.get(Lot, slip["lot"]).on_hand == opening - 5


def test_reconciliation_summary_respects_stock_grant(client, db):
    seed(db, "after")
    username = "report_reader"
    db.add(
        User(
            username=username,
            name="Đọc báo cáo",
            role="sales",
            password_hash=db.get(User, "sales").password_hash,
            permissions=["quotes.read", "reconciliation.read"],
        )
    )
    db.commit()
    reader = logged(username)
    report = reader.get(url).json()
    assert report["actual"] == "28060000"
    assert reader.get(move + "/PT-004").status_code == 403
    assert {m["reference"] for m in report["movements"]} == {"PX-031", "PT-004"}
    for item in report["movements"]:
        assert set(item) == {"reference", "kind", "quantity", "lot", "sku", "unit"}
    assert "username" in client.get(url).json()["movements"][0]
