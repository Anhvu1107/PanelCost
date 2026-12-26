"""Acceptance criteria T01–T15 from the project tracker; run with pytest -v -s."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from threading import Barrier

from sqlalchemy import func, select

from backend.models import Lot, Movement, Quote
from backend.seed import seed

from .conftest import logged
from .test_preview import sample
from .test_prices import confirm, path, quotes, upload
from .test_stock import move, slip

job = quotes + "/PC-001"
report = "/api/v1/orders/PC-001/reconciliation"


def preview(client, **changes):
    response = client.post(quotes + "/preview", json={**sample, **changes})
    assert response.status_code == 200
    return response.json()


def apply_prices(client):
    response = confirm(client, upload(client).json())
    assert response.json()["inserted"] == 2
    return client.get(job).json()


def test_T01_original(client):
    result = preview(client)
    print(result)
    assert D(result["sheet_m2"]) == 210
    assert result["direct_cost_vnd"] == "25500000" and result["margin_pct"] == "15.00"


def test_T02_higher_price(client):
    impact = apply_prices(client)["impact"]
    print(impact)
    assert (
        impact["held"],
        impact["direct_cost_vnd"],
        impact["margin_pct"],
        impact["review"],
    ) == ("0", "27180000", "9.40", True)
    assert client.get(quotes).json()["total_delta"] == "2320000"


def test_T03_locked_portion(client):
    apply_prices(client)
    alt = client.get(job + "?locked_m2=100").json()["impact"]
    print(alt)
    assert D(alt["exposed"]) == 110 and alt["delta"] == "880000"
    assert alt["margin_pct"] == "12.07" and not alt["review"]
    assert client.get(job).json()["locked_m2"] == "0"


def test_T04_minimum_sale(client):
    price = {"sheet_price_vnd_m2": "88000"}
    minimum = preview(client, **price)["min_sale_vnd"]
    assert minimum == "30887000"
    for sale, expected in [(minimum, False), (str(int(minimum) - 1000), True)]:
        result = preview(client, **price, sale_vnd=sale)
        print(sale, result["margin_pct"], result["requires_review"])
        assert result["requires_review"] is expected


def test_T05_sent_and_signed(client, db):
    signed = quotes + "/PC-002"
    db.get(Quote, "PC-002").status = "signed"
    db.commit()
    before = [client.get(p).json() for p in (job, signed)]
    apply_prices(client)
    for code, original in zip((job, signed), before, strict=True):
        current = client.get(code).json()
        print(
            code,
            current["status"],
            current["sale_vnd"],
            current["snapshot"]["direct_cost_vnd"],
        )
        for key in (
            "snapshot",
            "inputs",
            "lines",
            "sale_vnd",
            "version",
            "sent_at",
            "status",
        ):
            assert original[key] == current[key]
    assert current["status"] == "signed" and not current["impact"]["review"]
    assert (
        client.post(
            signed + "/versions", json={"inputs": sample, "revision": 1}
        ).status_code
        == 409
    )


def test_T06_wrong_unit(client):
    batch = upload(client).json()
    bad = batch["rows"][3]
    print(bad)
    assert (bad["line"], bad["status"], bad["unit"], bad["expected_unit"]) == (
        5,
        "invalid",
        "kg",
        "m2",
    )
    assert "kg" in bad["note"] and "m²" in bad["note"]
    assert confirm(client, batch).json()["inserted"] == 2
    assert [r["price"] for r in client.get(path).json() if r["sku"] == "TON-060"] == [
        "110000"
    ]


def test_T07_duplicate(client):
    batch = upload(client).json()
    print(batch["rows"][2])
    assert batch["rows"][2]["status"] == "duplicate"
    assert confirm(client, batch).json()["inserted"] == 2
    assert confirm(client, upload(client).json()).json()["inserted"] == 0
    rates = client.get(path).json()
    assert (
        len(
            [
                r
                for r in rates
                if r["sku"] == "TON-050" and r["effective_date"] == "2027-01-18"
            ]
        )
        == 1
    )


def test_T08_no_warehouse_approval(client):
    q = apply_prices(client)
    response = logged("warehouse").post(
        job + "/approve",
        json={
            "revision": q["revision"],
            "price_id": q["impact"]["price_id"],
            "reason": "Thử quyền",
        },
    )
    print(response.status_code, client.get(job).json()["status"])
    assert response.status_code == 403 and client.get(job).json() == q
    assert not client.get(job + "/approvals").json()


def test_T09_reason_and_audit(client):
    q = apply_prices(client)
    decision = {"revision": q["revision"], "price_id": q["impact"]["price_id"]}
    assert client.post(job + "/approve", json=decision).status_code == 422
    assert not client.get(job + "/approvals").json()
    reason = "Giữ giá cho khách hàng cũ"
    assert (
        client.post(job + "/approve", json={**decision, "reason": reason}).status_code
        == 200
    )
    [event] = client.get(job + "/approvals").json()
    print(event)
    assert (
        event["at"]
        and event["user"] == "manager"
        and event["version"] == 1
        and event["reason"] == reason
    )


def test_T10_concurrent_issues(db):
    db.get(Quote, "PC-001").status = "approved"
    db.add(
        Lot(sku="TON-045", code="LAST", opening=10, on_hand=10, reserved=0, minimum=2)
    )
    db.commit()
    start = Barrier(2)

    def issue(ref):
        wh = logged("warehouse")
        start.wait(timeout=10)
        return wh.post(
            move,
            json={
                **slip,
                "kind": "ISSUE",
                "reference": ref,
                "key": ref,
                "quantity": 8,
                "lot": "LAST",
            },
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        codes = sorted(pool.map(issue, ["PX-A", "PX-B"]))
    count = db.scalar(select(func.count()).select_from(Movement))
    remaining = db.get(Lot, "LAST").on_hand
    print(codes, "recorded", count, "remaining", remaining)
    assert codes == [200, 409] and count == 1 and remaining == 2


def test_T11_return_replay(db):
    seed(db, "before")
    db.commit()
    wh = logged("warehouse")
    responses = [wh.post(move, json=slip) for _ in range(2)]
    assert responses[0].json() == responses[1].json() and [
        r.status_code for r in responses
    ] == [200, 200]
    count = db.scalar(
        select(func.count()).select_from(Movement).filter_by(reference="PT-004")
    )
    print("PT-004", count, responses[0].json())
    assert count == 1 and db.get(Lot, "T-012").on_hand == 180


def test_T12_cost_split(client, db):
    seed(db, "after")
    db.commit()
    r = client.get(report).json()
    keys = (
        "used",
        "price_part",
        "usage_part",
        "delta",
        "actual",
        "contribution_vnd",
        "margin_pct",
    )
    print({k: r[k] for k in keys})
    assert [r[k] for k in keys] == [
        "220",
        "1680000",
        "880000",
        "2560000",
        "28060000",
        "1940000",
        "6.47",
    ]
    assert {m["reference"] for m in r["movements"]} == {"PX-031", "PT-004"}


def test_T13_unconfirmed(client, db):
    seed(db, "before")
    db.commit()
    for step in (0, 1):
        if step:
            assert logged("warehouse").post(move, json=slip).status_code == 200
        r = client.get(report).json()
        print(r["status"], r["reason"])
        assert r["status"] == "pending" and "actual" not in r and "delta" not in r


def test_T14_return_six_after_issuing_five(db):
    db.get(Quote, "PC-001").status = "approved"
    db.commit()
    wh = logged("warehouse")
    issue = wh.post(
        move, json={**slip, "kind": "ISSUE", "key": "PX-FIVE", "reference": "PX-FIVE"}
    )
    assert issue.status_code == 200
    attempt = wh.post(move, json={**slip, "quantity": "6"})
    print(
        "issued",
        issue.json()["quantity"],
        "returned 6",
        attempt.status_code,
        "on hand",
        db.get(Lot, "T-012").on_hand,
    )
    assert attempt.status_code == 409
    assert db.get(Lot, "T-012").on_hand == D(issue.json()["on_hand"]) == 395
    assert db.scalar(select(func.count()).select_from(Movement)) == 1


def test_T15_equal_threshold(client):
    r = preview(client, labor_vnd="2400000")
    print(r)
    assert (
        r["direct_cost_vnd"] == "26400000"
        and r["margin_pct"] == "12.00"
        and not r["requires_review"]
    )
    lower = preview(client, labor_vnd="2400001")
    assert lower["margin_pct"] == "12.00" and lower["requires_review"]
