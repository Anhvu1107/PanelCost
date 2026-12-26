import csv
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from .approval import record
from .db import ZONE
from .models import Lot, Movement, Price, Proof, Quote, User, Version
from .prices import impact, inspect_rows
from .reconcile import movements, proof
from .stock import Slip, transact


def seed_stock(db, inventory, scenario, price):
    if scenario not in ("review", "before", "after"):
        raise ValueError("SCENARIO: review, before, after")
    for index, item in enumerate(inventory["lots"]):
        if not db.get(Lot, item["lot"]):
            db.add(
                Lot(
                    code=item["lot"],
                    sku=item["sku"],
                    opening=item["opening"],
                    on_hand=item["opening"],
                    reserved=item["reserved_for_other_orders"],
                    minimum=item["min_available"],
                    position=index,
                )
            )
    db.flush()
    if scenario == "review":
        return
    day = date.fromisoformat(inventory["local_date"])
    with (Path(__file__).resolve().parent.parent / "fixtures/bang-gia.csv").open(
        encoding="utf-8-sig"
    ) as f:
        for row in inspect_rows(db, list(csv.reader(f))[1:]):
            if row["status"] == "valid":
                db.add(
                    Price(
                        sku=row["sku"],
                        price=Decimal(row["price"]),
                        effective_date=date.fromisoformat(row["day"]),
                    )
                )
    db.flush()
    q = db.get(Quote, "PC-001")
    v = db.scalar(select(Version).filter_by(code=q.code, number=1))
    if q.latest != 1:
        raise ValueError("Use a fresh demo database")
    if q.status == "sent":
        metrics = impact(db, q, v)
        record(
            db,
            q,
            v,
            db.get(User, "manager"),
            "Giữ giá cho khách hàng cũ (mẫu)",
            metrics["price_id"],
            metrics["margin_pct"],
        )
    units = {r["lot"]: r["unit"] for r in inventory["lots"]}
    for item in inventory["movements"][: 4 if scenario == "before" else None]:
        ref = item["reference"]
        if db.scalar(select(Movement).filter_by(reference=ref)):
            continue
        slip = Slip(
            reference=ref,
            key=ref,
            kind=item["type"],
            quantity=item["quantity"],
            lot=item["lot"],
            order=item["order"],
            unit=units[item["lot"]],
            note="Tôn dư còn sử dụng được" if item["type"] == "RETURN" else "",
        )
        transact(
            db,
            slip,
            db.get(User, "warehouse"),
            datetime.combine(day, time.fromisoformat(item["time"]), ZONE),
        )
    if scenario == "after" and not db.scalar(select(Proof).filter_by(version_id=v.id)):
        proof(
            db, v, "manager", "MẪU-ĐƠN-GIÁ", price, [m.id for m, _ in movements(db, v)]
        )
