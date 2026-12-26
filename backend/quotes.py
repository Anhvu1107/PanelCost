from datetime import date, datetime, timedelta
from decimal import Decimal as D
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from .auth import require
from .db import DB, ZONE, today
from .models import Customer, Line, Movement, Quote, Version
from .prices import impact
from .pricing import calculate, sizes
from .schemas import Amount, Estimate

router = APIRouter(
    prefix="/api/v1/quotes", tags=["Báo giá"], dependencies=[require("quotes.read")]
)
Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]


class Save(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    inputs: Estimate
    valid_until: date = Field(default_factory=lambda: today() + timedelta(days=30))
    locked_m2: Amount | None = None
    lock_ref: str | None = Field(default=None, max_length=100)


class Create(Save):
    code: str = Field(pattern=r"^[A-Z0-9][A-Z0-9-]{1,31}$")
    project: Name
    customer: Name | None = None


class Next(Save):
    revision: int


class Action(BaseModel):
    revision: int


def current(db, code, revision=None):
    stmt = select(Quote).where(Quote.code == code)
    q = db.scalar(stmt.with_for_update() if revision is not None else stmt)
    if q is None:
        raise HTTPException(404, "Không tìm thấy báo giá.")
    if revision is not None and (q.revision != revision or q.status == "signed"):
        raise HTTPException(409, "Đơn đã thay đổi hoặc đã ký. Vui lòng tải lại.")
    v = db.scalar(select(Version).filter_by(code=code, number=q.latest))
    return q, v


def write_version(db, q, data):
    a = data.inputs
    area, sheet = sizes(a)
    result = calculate(a)
    if data.locked_m2 is not None and (
        data.locked_m2 > sheet or (data.locked_m2 and not data.lock_ref)
    ):
        raise HTTPException(422, "Lượng đã chốt cần chứng từ và không vượt định mức.")
    version = Version(
        code=q.code,
        number=q.latest,
        inputs=a.model_dump(mode="json"),
        snapshot=result.model_dump(),
        sale=a.sale_vnd,
        cost=D(result.direct_cost_vnd),
        target=a.target_pct,
        sku="TON-045",
        sheet=sheet,
        base_price=a.sheet_price_vnd_m2,
        locked=data.locked_m2,
        lock_ref=data.lock_ref,
        valid_until=data.valid_until,
    )
    db.add(version)
    db.flush()
    for item, sku, unit, qty, price, total in [
        (
            "sheet",
            version.sku,
            "m2",
            sheet,
            a.sheet_price_vnd_m2,
            result.sheet_cost_vnd,
        ),
        ("core", "PU-100", "m2", area, a.core_price_vnd_m2, result.core_cost_vnd),
        ("glue", "KEO-PU", "batch", 1, a.glue_vnd, result.glue_vnd),
        ("labor", None, "order", 1, a.labor_vnd, result.labor_vnd),
    ]:
        db.add(
            Line(
                version_id=version.id,
                item=item,
                sku=sku,
                unit=unit,
                quantity=qty,
                price=price,
                total=D(total),
            )
        )
    db.flush()
    return version


def describe(q, v):
    return {
        "code": q.code,
        "project": q.project,
        "status": q.status,
        "revision": q.revision,
        "version": v.number,
        "latest": q.latest,
        "sent_at": v.sent_at,
        "valid_until": v.valid_until,
        "sale_vnd": str(v.sale),
        "sheet_m2": str(v.sheet),
        "sheet_price": str(v.base_price),
        "target_pct": str(v.target),
        "locked_m2": None if v.locked is None else str(v.locked),
        "lock_ref": v.lock_ref,
        "snapshot": v.snapshot,
        "inputs": v.inputs,
    }


@router.get("")
def listing(db: DB):
    rows = db.execute(
        select(Quote, Version)
        .join(Version, (Version.code == Quote.code) & (Version.number == Quote.latest))
        .order_by(Quote.code)
    )
    items = [{**describe(q, v), "impact": impact(db, q, v)} for q, v in rows]
    reviews = [i["impact"] for i in items if i["impact"]["review"]]
    return {
        "date": today(),
        "quotes": items,
        "review_count": len(reviews),
        "total_delta": str(sum(max(0, D(r["delta"])) for r in reviews)),
    }


@router.get("/{code}")
def detail(
    code: str, db: DB, version: int | None = None, locked_m2: Amount | None = None
):
    q, v = current(db, code)
    if version is not None:
        v = db.scalar(select(Version).filter_by(code=code, number=version))
    if not v:
        raise HTTPException(404, "Không thấy phiên bản.")
    lines = db.scalars(select(Line).where(Line.version_id == v.id).order_by(Line.id))
    return {
        **describe(q, v),
        "impact": impact(db, q, v, locked_m2),
        "customer": db.get(Customer, q.customer_id).name if q.customer_id else None,
        "lines": [
            {
                "item": line.item,
                "unit": line.unit,
                "quantity": str(line.quantity),
                "price": str(line.price),
                "total": str(line.total),
            }
            for line in lines
        ],
    }


@router.post("", status_code=201, dependencies=[require("quotes.write")])
def create(data: Create, db: DB):
    customer = None
    if data.customer:
        db.execute(insert(Customer).values(name=data.customer).on_conflict_do_nothing())
        customer = db.scalar(select(Customer.id).filter_by(name=data.customer))
    added = db.scalar(
        insert(Quote)
        .values(
            code=data.code, project=data.project, customer_id=customer, status="draft"
        )
        .on_conflict_do_nothing()
        .returning(Quote.code)
    )
    if not added:
        raise HTTPException(409, "Mã báo giá đã tồn tại.")
    q = db.get(Quote, added)
    return describe(q, write_version(db, q, data))


@router.post(
    "/{code}/versions", status_code=201, dependencies=[require("quotes.write")]
)
def next_version(code: str, data: Next, db: DB):
    q, original = current(db, code, data.revision)
    if db.scalar(select(Movement.id).filter_by(version_id=original.id).limit(1)):
        raise HTTPException(409, "Đơn đã có giao dịch kho.")
    q.latest += 1
    q.revision += 1
    q.status = "draft"
    return describe(q, write_version(db, q, data))


@router.post("/{code}/send", dependencies=[require("quotes.send")])
def send(code: str, data: Action, db: DB):
    q, v = current(db, code, data.revision)
    if q.status != "draft" or v.sent_at or v.valid_until < today():
        raise HTTPException(409, "Bản này đã gửi hoặc hết hiệu lực.")
    if v.locked is None:
        raise HTTPException(422, "Cần xác minh lượng chốt giá.")
    v.sent_at = datetime.now(ZONE)
    q.revision += 1
    q.status = "sent"
    return describe(q, v)
