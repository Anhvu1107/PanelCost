from decimal import Decimal as D
from decimal import localcontext
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select

from .auth import Reconciler, authenticated, require
from .db import DB
from .models import Lot, Movement, Proof, Quote, User
from .permissions import grants
from .pricing import fixed, money, overview
from .quotes import current
from .schemas import Amount

router = APIRouter(
    prefix="/api/v1/orders",
    tags=["Đối chiếu"],
    dependencies=[require("reconciliation.read")],
)


class Confirmation(BaseModel):
    revision: int
    reference: str = Field(min_length=1, max_length=100)
    actual_price: Amount = Field(gt=0)
    movement_ids: list[int]
    confirmed: Literal[True]

    @field_validator("confirmed", mode="before")
    @classmethod
    def require_confirmation(cls, value):
        if value is not True:
            raise ValueError("Cần xác nhận đủ chứng từ")
        return value


def movements(db, v):
    return db.execute(
        select(Movement, Lot.sku)
        .join(Lot, Lot.code == Movement.lot)
        .where(Movement.version_id == v.id)
        .order_by(Movement.id)
    ).all()


def proof(db, v, username, reference, actual_price, ids):
    db.add(
        Proof(
            version_id=v.id,
            username=username,
            reference=reference,
            actual_price=actual_price,
            movement_ids=ids,
        )
    )
    db.flush()


def breakdown(v, quantity, price):
    with localcontext() as ctx:
        ctx.prec = 90
        old_sheet = D(v.snapshot["sheet_cost_vnd"])
        new_sheet = money(quantity * price)
        repriced = money(v.sheet * price)
        # Round extended costs before subtraction so the two differences telescope.
        price_part = repriced - old_sheet
        quantity_part = new_sheet - repriced
        total = v.cost - old_sheet + new_sheet
        delta = total - v.cost
        return {
            "initial": str(v.cost),
            "actual": str(total),
            "delta": str(delta),
            "price_part": str(price_part),
            "usage_part": str(quantity_part),
            "change_pct": fixed(delta * 100 / v.cost) if v.cost else None,
            "unit_change": str(price - v.base_price),
            "actual_price": str(price),
            "used": str(quantity),
            "excess": str(quantity - v.sheet),
            **overview(total, v.sale, v.target),
        }


def report(db, code):
    q, v = current(db, code)
    rows = movements(db, v)
    slips = [m.result for m, sku in rows if sku == v.sku]
    ids = [m.id for m, _ in rows]
    info = {
        "code": code,
        "project": q.project,
        "version": v.number,
        "revision": q.revision,
        "planned": str(v.sheet),
        "sale": str(v.sale),
        "area": v.snapshot.get("area_m2"),
        "base_price": str(v.base_price),
        "movements": slips,
        "movement_ids": ids,
        "status": "pending",
        "can_confirm": False,
    }
    if not v.inputs:
        return {**info, "reason": "Thiếu định mức chi tiết của báo giá."}
    if v.locked is None or v.locked != 0:
        return {
            **info,
            "reason": "Cần xác minh chứng từ giá. Báo cáo một giá chỉ dùng khi chưa chốt trước.",
        }
    if q.status not in ("approved", "signed"):
        return {**info, "reason": "Đơn chưa được duyệt."}
    if not {"ISSUE", "RETURN"}.issubset({s["kind"] for s in slips}):
        return {**info, "reason": "Thiếu phiếu xuất hoặc phiếu trả tôn."}
    last = db.scalar(
        select(Proof).filter_by(version_id=v.id).order_by(Proof.id.desc()).limit(1)
    )
    if not last or last.movement_ids != ids:
        return {
            **info,
            "can_confirm": True,
            "reason": (
                "Có phiếu kho mới sau lần xác nhận trước. Kiểm tra và xác nhận lại chứng từ."
                if last
                else "Cần xác nhận đủ phiếu và đơn giá mua thực tế."
            ),
            "new_references": [
                m.reference for m, _ in rows if m.id not in last.movement_ids
            ]
            if last
            else [],
        }
    net = sum(
        (D(s["quantity"]) if s["kind"] == "ISSUE" else -D(s["quantity"])) for s in slips
    )
    return {
        **info,
        **breakdown(v, net, last.actual_price),
        "status": "ready",
        "reference": last.reference,
        "confirmed_by": last.username,
        "confirmed_at": last.confirmed_at,
    }


def visible_report(db, code, user):
    result = report(db, code)
    if "stock.read" not in grants(user):
        fields = ("reference", "kind", "quantity", "lot", "sku", "unit")
        result["movements"] = [{k: m[k] for k in fields} for m in result["movements"]]
        result.pop("new_references", None)
    return result


@router.get("/{code}/reconciliation")
def get_report(code: str, db: DB, user: Annotated[User, Depends(authenticated)]):
    return visible_report(db, code, user)


@router.post("/{code}/reconciliation")
def confirm_report(code: str, data: Confirmation, db: DB, user: Reconciler):
    q = db.scalar(select(Quote).where(Quote.code == code).with_for_update())
    if not q:
        raise HTTPException(404, "Không tìm thấy đơn.")
    initial = report(db, code)
    if (
        q.revision != data.revision
        or not initial["can_confirm"]
        or initial["movement_ids"] != data.movement_ids
    ):
        raise HTTPException(
            409, "Kiểm tra lại phiên bản và phiếu kho trước khi xác nhận."
        )
    if not data.reference.strip():
        raise HTTPException(422, "Thiếu mã chứng từ mua.")
    _, v = current(db, code)
    proof(
        db,
        v,
        user.username,
        data.reference.strip(),
        data.actual_price,
        data.movement_ids,
    )
    return visible_report(db, code, user)
