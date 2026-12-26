import json
import os
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import seed_users
from .db import DEMO, ZONE, engine
from .demo_stock import seed_stock
from .models import Material, Price, Quote, Version
from .pricing import overview
from .quotes import Save, write_version


def fixture(name):
    return json.loads(
        (
            Path(__file__).resolve().parent.parent / "fixtures" / (name + ".json")
        ).read_text(encoding="utf8")
    )


def seed(db, scenario=None):
    if not DEMO:
        raise RuntimeError("Seed only in development/test")
    seed_users(db)
    data = fixture("quotes")
    day = date.fromisoformat(data["as_of"])
    for lot in [
        *fixture("inventory")["lots"],
        {"sku": "TON-060", "name": "Tôn 0,60 mm", "unit": "m2"},
    ]:
        if not db.get(Material, lot["sku"]):
            db.add(Material(**{k: lot[k] for k in ("sku", "name", "unit")}))
    db.flush()
    for sku, price in [
        (data["material"], data["price_before"]),
        ("TON-050", 92000),
        ("TON-060", 110000),
    ]:
        before = day - timedelta(days=1)
        if not db.scalar(select(Price).filter_by(sku=sku, effective_date=before)):
            db.add(Price(sku=sku, price=price, effective_date=before))
    for item in data["quotes"]:
        if db.get(Quote, item["code"]):
            continue
        q = Quote(code=item["code"], project=item["project"], status="sent")
        db.add(q)
        db.flush()
        until = day + timedelta(days=30)
        if q.code == "PC-001":
            v = write_version(
                db,
                q,
                Save(
                    inputs=fixture(q.code)["cases"][0]["request"],
                    locked_m2=item["locked_m2"],
                    valid_until=until,
                ),
            )
        else:
            cost, sale, target = (
                D(item["initial_direct_vnd"]),
                D(item["sale_vnd"]),
                D(data["threshold_pct"]),
            )
            v = Version(
                code=q.code,
                number=1,
                sale=sale,
                cost=cost,
                target=target,
                sku=data["material"],
                sheet=item["sheet_m2"],
                base_price=data["price_before"],
                locked=item["locked_m2"],
                valid_until=until,
                snapshot=overview(cost, sale, target),
            )
            db.add(v)
        v.sent_at = datetime.combine(day - timedelta(days=1), datetime.min.time(), ZONE)
    db.flush()

    seed_stock(
        db,
        fixture("inventory"),
        scenario or os.getenv("SCENARIO", "review"),
        data["price_after"],
    )


if __name__ == "__main__":
    with Session(engine) as db, db.begin():
        seed(db)
    print("Seed OK")
