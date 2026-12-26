from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from .auth import Approver, require
from .db import DB
from .models import Approval, Material, Version
from .prices import impact
from .quotes import current

router = APIRouter(
    prefix="/api/v1/quotes", tags=["Phê duyệt"], dependencies=[require("quotes.read")]
)


class Decision(BaseModel):
    revision: int
    price_id: int
    reason: str = Field(default="", max_length=500)


def record(db, q, v, user, reason, price_id, margin):
    db.add(
        Approval(
            version_id=v.id,
            username=user.username,
            before=q.status,
            after="approved",
            reason=reason,
            price_id=price_id,
            margin=margin,
        )
    )
    q.status = "approved"
    q.revision += 1
    db.flush()


@router.post("/{code}/approve")
def approve(code: str, data: Decision, db: DB, user: Approver):
    q, v = current(db, code, data.revision)
    db.get(Material, v.sku, with_for_update=True)
    metrics = impact(db, q, v)
    if (
        not metrics["active"]
        or metrics["verify"]
        or data.price_id != metrics["price_id"]
    ):
        raise HTTPException(409, "Phiên bản hoặc giá đã thay đổi, hãy kiểm tra lại.")
    if metrics["requires_review"] and not data.reason.strip():
        raise HTTPException(422, "Cần lý do giữ giá dưới ngưỡng.")
    record(db, q, v, user, data.reason.strip(), data.price_id, metrics["margin_pct"])
    return {"code": code, "revision": q.revision, "status": q.status}


@router.get("/{code}/approvals")
def history(code: str, db: DB):
    rows = db.execute(
        select(Approval, Version.number)
        .join(Version)
        .where(Version.code == code)
        .order_by(Approval.id.desc())
    )
    return [
        {
            "user": r.username,
            "at": r.created_at,
            "before": r.before,
            "after": r.after,
            "version": version,
            "reason": r.reason,
            "margin": str(r.margin),
            "price_id": r.price_id,
        }
        for r, version in rows
    ]
