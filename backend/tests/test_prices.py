import csv
from datetime import date
from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import Workbook
from sqlalchemy import select

from backend.models import Quote, Version

raw = Path("fixtures/bang-gia.csv").read_bytes()
path = "/api/v1/prices"
quotes = "/api/v1/quotes"


def upload(client, data=raw, name="test.csv"):
    return client.post(path + "/preview", files={"file": (name, data)})


def confirm(client, batch):
    return client.post(f"{path}/{batch['id']}/confirm")


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_import(client, extension):
    data = raw
    if extension == "xlsx":
        workbook = Workbook()
        for row in csv.reader(raw.decode().splitlines()):
            workbook.active.append(row)
        workbook.active["D2"] = date(2027, 1, 18)
        buf = BytesIO()
        workbook.save(buf)
        data = buf.getvalue()
    batch = upload(client, data, "test." + extension).json()
    assert [r["status"] for r in batch["rows"]] == [
        "valid",
        "valid",
        "duplicate",
        "invalid",
    ]
    assert batch["rows"][3]["old"] == "110000"
    assert len(client.get(path).json()) == 3
    assert confirm(client, batch).json()["inserted"] == 2
    assert confirm(client, upload(client).json()).json()["inserted"] == 0
    assert len(client.get(path).json()) == 5


def test_conflict(client):
    assert upload(client, b"sku,incomplete").status_code == 422
    assert upload(client, b"invalid", "bad.xlsx").status_code == 422
    batch = upload(client, raw + b"\nTON-045,m2,99000,2027-01-18\n").json()
    assert batch["rows"][0]["status"] == "conflict"
    assert confirm(client, batch).status_code == 409
    assert len(client.get(path).json()) == 3


def test_impact(client, db):
    confirm(client, upload(client).json())
    data = client.get(quotes).json()
    assert (data["review_count"], data["total_delta"]) == (2, "2320000")
    assert [r["code"] for r in data["quotes"] if r["impact"]["review"]] == [
        "PC-001",
        "PC-002",
    ]
    url = quotes + "/PC-001"
    alt = client.get(url + "?locked_m2=100").json()["impact"]
    assert (alt["delta"], alt["margin_pct"], alt["review"]) == (
        "880000",
        "12.07",
        False,
    )
    for invalid in ["-1", "211", "NaN"]:
        assert client.get(url + "?locked_m2=" + invalid).status_code == 422
    db.get(Quote, "PC-002").status = "signed"
    db.scalar(select(Version).filter_by(code="PC-001")).valid_until = date(2027, 1, 17)
    db.commit()
    assert client.get(quotes).json()["review_count"] == 0


def test_unknown_and_future(client, db):
    confirm(client, upload(client, raw.replace(b"01-18", b"01-19")).json())
    assert client.get(quotes).json()["review_count"] == 0
    db.scalar(select(Version).filter_by(code="PC-001")).locked = None
    db.commit()
    assert client.get(quotes + "/PC-001").json()["impact"]["verify"]


def test_price_collision_between_preview_and_confirm(client):
    first = upload(client).json()
    conflicting = upload(client, raw.replace(b"88000", b"88100")).json()
    assert confirm(client, first).status_code == 200
    assert confirm(client, conflicting).status_code == 409
    assert len(client.get(path).json()) == 5
    assert client.get(quotes + "/PC-001").json()["impact"]["unit_price"] == "88000"


def test_reject_ambiguous_columns_and_missing_price(client):
    assert upload(client, raw.replace(b"sku,unit", b"unit,sku")).status_code == 422
    batch = upload(client, raw.replace(b"88000", b"")).json()
    assert batch["rows"][0]["status"] == "invalid"
