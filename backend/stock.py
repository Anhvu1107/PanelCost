from datetime import datetime
from decimal import Decimal as D
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, text

from .auth import StockReader, StockReturner
from .db import DB, ZONE, today
from .models import Lot, Material, Movement, Quote, Version
from .permissions import grants
from .schemas import Amount

router = APIRouter(prefix="/api/v1/stock", tags=["Kho"])


class Slip(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    reference: str = Field(pattern="^[A-Z0-9-]{2,60}$")
    key: str = Field(min_length=1, max_length=128)
    kind: Literal["ISSUE", "RETURN", "RECEIPT"]
    lot: str
    unit: str
    quantity: Amount = Field(gt=0)
    order: str | None = Field(default=None, min_length=1, max_length=32)
    note: str = Field(default="", max_length=500)


def volume(db, version_id, lot=None, sku=None):
    stmt = (
        select(Movement.kind, func.sum(Movement.quantity))
        .join(Lot, Lot.code == Movement.lot)
        .where(Movement.version_id == version_id)
        .group_by(Movement.kind)
    )
    if lot:
        stmt = stmt.where(Lot.code == lot)
    if sku:
        stmt = stmt.where(Lot.sku == sku)
    totals = dict(db.execute(stmt).all())
    issued = totals.get("ISSUE", D(0))
    returned = totals.get("RETURN", D(0))
    return issued, returned, issued - returned


def order_version(db, code, lock=False):
    stmt = select(Quote).where(Quote.code == code)
    # Running usage spans lots of the same material on this order.
    # Serialize movements so a second writer sees the first one's quantity.
    q = db.scalar(stmt.with_for_update() if lock else stmt)
    if not q or q.status not in ("approved", "signed"):
        raise HTTPException(409, "Đơn chưa được duyệt để xuất kho.")
    return q, db.scalar(select(Version).filter_by(code=q.code, number=q.latest))


def transact(db, data, user, at=None):
    # Serialize retries even if another request supplies a different lot.
    for value in ["key:" + data.key, "ref:" + data.reference]:
        db.execute(
            text("select pg_advisory_xact_lock(hashtextextended(:value,0))"),
            {"value": value},
        )
    existing = db.scalar(
        select(Movement).where(
            (Movement.request_key == data.key) | (Movement.reference == data.reference)
        )
    )
    if existing:
        got = existing.result
        if (
            all(
                getattr(data, k) == got[k]
                for k in ("reference", "kind", "lot", "order", "unit", "note")
            )
            and data.quantity == existing.quantity
            and data.key == existing.request_key
        ):
            return got
        raise HTTPException(
            409, "Mã phiếu hoặc khóa yêu cầu đã được dùng với nội dung khác."
        )
    if (data.kind == "RECEIPT") != (data.order is None):
        raise HTTPException(
            422, "Phiếu xuất và trả phải có đơn. Phiếu nhập không gắn đơn."
        )
    version = order_version(db, data.order, True)[1] if data.order else None
    lot = db.scalar(
        select(Lot)
        .where(Lot.code == data.lot)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not lot:
        raise HTTPException(404, "Không thấy lô.")
    material = db.get(Material, lot.sku)
    if material.unit != data.unit:
        raise HTTPException(422, "Sai đơn vị lô.")
    delta = data.quantity * (-1 if data.kind == "ISSUE" else 1)
    if lot.on_hand + delta < lot.reserved:
        raise HTTPException(409, "Không đủ lượng có thể xuất.")
    used = None
    if version:
        if (
            data.kind == "ISSUE"
            and lot.sku.startswith("TON-")
            and lot.sku != version.sku
        ):
            raise HTTPException(422, "Loại tôn không khớp định mức đơn.")
        if (
            data.kind == "RETURN"
            and data.quantity > volume(db, version.id, lot=lot.code)[2]
        ):
            raise HTTPException(409, "Số trả vượt lượng đã xuất ròng của đơn và lô.")
        used = str(volume(db, version.id, sku=lot.sku)[2] - delta)
    lot.on_hand += delta
    at = at or datetime.combine(today(), datetime.now(ZONE).time(), ZONE)
    response = {
        **data.model_dump(mode="json", exclude={"key"}),
        "sku": lot.sku,
        "time": at.isoformat(),
        "username": user.username,
        "on_hand": str(lot.on_hand),
        "available": str(lot.on_hand - lot.reserved),
        "used": used,
    }
    db.add(
        Movement(
            reference=data.reference,
            request_key=data.key,
            version_id=version.id if version else None,
            lot=lot.code,
            kind=data.kind,
            quantity=data.quantity,
            username=user.username,
            note=data.note,
            at=at,
            result=response,
        )
    )
    db.flush()
    return response


@router.post("/movements")
def post_slip(data: Slip, db: DB, user: StockReader):
    if "stock." + data.kind.lower() not in grants(user):
        raise HTTPException(403, "Tài khoản không có quyền ghi loại phiếu này.")
    return transact(db, data, user)


@router.get("/movements/{reference}")
def receipt(reference: str, db: DB, user: StockReader):
    slip = db.scalar(select(Movement).filter_by(reference=reference))
    if not slip:
        raise HTTPException(404, "Không tìm thấy phiếu.")
    return slip.result


@router.get("")
def stock(
    db: DB,
    user: StockReader,
    order: str | None = None,
):
    lots = []
    for lot, m in db.execute(
        select(Lot, Material).join(Material).order_by(Lot.position, Lot.code)
    ):
        lots.append(
            {
                "sku": lot.sku,
                "lot": lot.code,
                "unit": m.unit,
                "name": m.name,
                "on_hand": str(lot.on_hand),
                "reserved": str(lot.reserved),
                "minimum": str(lot.minimum),
                "available": str(lot.on_hand - lot.reserved),
                "low": lot.on_hand - lot.reserved < lot.minimum,
            }
        )
    records = db.scalars(select(Movement).order_by(Movement.id.desc())).all()
    orders = []
    for q, v in db.execute(
        select(Quote, Version)
        .join(Version, (Version.code == Quote.code) & (Version.number == Quote.latest))
        .where(Quote.status.in_(["approved", "signed"]))
        .order_by(Quote.code)
    ):
        issued, returned, used = volume(db, v.id, sku=v.sku)
        orders.append(
            {
                "code": q.code,
                "project": q.project,
                "sku": v.sku,
                "planned": str(v.sheet),
                "issued": str(issued),
                "returned": str(returned),
                "used": str(used),
                "excess": str(used - v.sheet),
            }
        )
    selected = (
        next((o for o in orders if o["code"] == order), None)
        if order
        else next(iter(orders), None)
    )
    return {
        "date": today(),
        "lots": lots,
        "orders": orders,
        "selected": selected,
        "movements": [r.result for r in records],
    }


@router.get("/returns/{order}")
def return_info(
    order: str, db: DB, user: StockReturner, lot: str, quantity: Amount = 0
):
    q, v = order_version(db, order)
    item = db.get(Lot, lot)
    if not item or item.sku != v.sku:
        raise HTTPException(422, "Chọn đúng lô tôn.")
    issued, returned, used = volume(db, v.id, sku=v.sku)
    capacity = volume(db, v.id, lot=lot)[2]
    return {
        "order": order,
        "project": q.project,
        "name": db.get(Material, item.sku).name,
        "lot": lot,
        "issued": str(issued),
        "returned": str(returned),
        "planned": str(v.sheet),
        "capacity": str(capacity),
        "used": str(used - quantity) if quantity <= capacity else None,
    }
