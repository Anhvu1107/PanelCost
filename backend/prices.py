import csv
import re
from datetime import date, datetime
from decimal import Decimal as D
from decimal import InvalidOperation, localcontext
from io import BytesIO, StringIO
from zipfile import ZipFile

from fastapi import APIRouter, HTTPException, UploadFile
from openpyxl import load_workbook
from sqlalchemy import select

from .auth import require
from .db import DB, today
from .models import ImportBatch, Material, Price
from .pricing import money, overview

router = APIRouter(
    prefix="/api/v1/prices", tags=["Bảng giá"], dependencies=[require("prices.preview")]
)
HEADER = ["sku", "unit", "price_vnd", "effective_date"]


def latest(db, sku, day):
    return db.scalar(
        select(Price)
        .where(Price.sku == sku, Price.effective_date <= day)
        .order_by(Price.effective_date.desc())
        .limit(1)
    )


def impact(db, q, v, locked=None):
    held = v.locked if locked is None else locked
    if held is not None and not 0 <= held <= v.sheet:
        raise HTTPException(422, "Lượng chốt ngoài định mức.")
    price = latest(db, v.sku, today())
    active = (
        q.latest == v.number
        and q.status == "sent"
        and v.sent_at is not None
        and v.valid_until >= today()
    )
    if held is None or not price:
        return {"verify": True, "review": False, "active": active}
    with localcontext() as ctx:
        ctx.prec = 90
        change = price.price - v.base_price
        exposed = v.sheet - held
        delta = money(exposed * change)
        result = overview(v.cost + delta, v.sale, v.target)
        steel = D(v.snapshot["sheet_cost_vnd"]) if v.inputs else None
        return {
            **result,
            "verify": False,
            "review": active and result["requires_review"],
            "active": active,
            "price_id": price.id,
            "unit_price": str(price.price),
            "effective_date": price.effective_date,
            "delta": str(delta),
            "change": str(change),
            "exposed": str(exposed),
            "held": str(held),
            "other": str(v.cost - steel) if steel is not None else None,
            "steel": str(steel + delta) if steel is not None else None,
            "increase": str(max(D(0), D(result["min_sale_vnd"]) - v.sale)),
        }


def parse(file):
    raw = file.file.read(2_000_001)
    if len(raw) > 2_000_000:
        raise HTTPException(413, "Tệp vượt quá 2 MB.")
    name = (file.filename or "").lower()
    try:
        if name.endswith(".csv"):
            rows = list(csv.reader(StringIO(raw.decode("utf-8-sig")), strict=True))
        elif name.endswith(".xlsx"):
            with ZipFile(BytesIO(raw)) as archive:
                if sum(i.file_size for i in archive.infolist()) > 15_000_000:
                    raise ValueError()
            book = load_workbook(
                BytesIO(raw), read_only=True, data_only=False, keep_links=False
            )
            try:
                if len(book.worksheets) != 1:
                    raise ValueError()
                sheet = book.active
                if (sheet.max_row or 0) > 5001 or (sheet.max_column or 0) > 4:
                    raise ValueError()
                rows = list(
                    sheet.iter_rows(
                        values_only=True,
                        max_row=min(sheet.max_row or 5002, 5002),
                        max_col=4,
                    )
                )
            finally:
                book.close()
        else:
            raise ValueError()
        if not 2 <= len(rows) <= 5001:
            raise ValueError()
        header = list(rows[0])
        if header:
            header[0] = str(header[0]).removeprefix("\ufeff")
        if header != HEADER:
            raise ValueError()
    except Exception as exc:
        raise HTTPException(
            422,
            "Cần CSV UTF-8 hoặc XLSX một trang, tối đa 5.000 dòng với cột "
            + ", ".join(HEADER),
        ) from exc
    return [
        [
            str(
                x.date() if isinstance(x, datetime) else x if x is not None else ""
            ).strip()
            for x in row
        ]
        for row in rows[1:]
    ]


def inspect_rows(db, rows):
    results = []
    index = {}
    materials = {m.sku: m for m in db.scalars(select(Material))}
    for line, fields in enumerate(rows, 2):
        sku, unit, value, day = (fields + [""] * 4)[:4]
        m = materials.get(sku)
        unit_name = m.unit if m else None
        row = {
            "line": line,
            "sku": sku,
            "unit": unit,
            "price": value,
            "day": day,
            "expected_unit": unit_name,
            "status": "invalid",
            "note": "Thiếu hoặc sai dữ liệu",
        }
        results.append(row)
        try:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
                row["note"] = "Ngày cần có dạng YYYY-MM-DD"
                continue
            if not re.fullmatch(r"[0-9]+(?:[.]0+)?", value):
                row["note"] = "Đơn giá phải là số đồng nguyên dương"
                continue
            when = date.fromisoformat(day)
            price = D(value)
            if (
                len(fields) != 4
                or not price.is_finite()
                or not 0 < price < 10**14
                or price != price.to_integral_value()
            ):
                continue
        except (ValueError, InvalidOperation):
            continue
        if not m:
            row["note"] = "Mã vật tư không tồn tại"
            continue
        old = latest(db, sku, when)
        row.update(
            old=str(old.price) if old else None,
            price=str(int(price)),
            day=when.isoformat(),
        )
        if unit != m.unit:
            row["note"] = f"Thiếu quy đổi {unit} sang {m.unit}".replace("m2", "m²")
            continue
        key = (sku, unit, when)
        group = index.setdefault(key, [])
        group.append(row)
        if (
            (old and old.effective_date == when and old.price != price)
            or group[0]["price"] != row["price"]
            or group[0]["status"] == "conflict"
        ):
            for entry in group:
                entry.update(status="conflict", note="Xung đột giá")
        elif len(group) > 1 or (old and old.effective_date == when):
            row.update(
                status="duplicate",
                note=f"Trùng dòng {group[0]['line']:02}"
                if len(group) > 1
                else "Đã nhập",
            )
        else:
            row.update(status="valid", note="Đủ dữ liệu")
    return results


@router.post("/preview")
def preview_prices(db: DB, file: UploadFile):
    batch = ImportBatch(name=file.filename[:255], rows=inspect_rows(db, parse(file)))
    db.add(batch)
    db.flush()
    return {"id": batch.id, "name": batch.name, "rows": batch.rows}


@router.post("/{batch_id}/confirm", dependencies=[require("prices.confirm")])
def confirm(batch_id: int, db: DB):
    batch = db.get(ImportBatch, batch_id, with_for_update=True)
    if not batch:
        raise HTTPException(404, "Không tìm thấy lần xem trước.")
    if batch.confirmed is not None:
        return {"inserted": 0}
    if any(r["status"] == "conflict" for r in batch.rows):
        raise HTTPException(409, "Cần xử lý giá xung đột rồi nhập lại.")
    valid = [r for r in batch.rows if r["status"] == "valid"]
    for sku in sorted({r["sku"] for r in valid}):
        db.get(Material, sku, with_for_update=True)
    # Validate against the database as seen before this batch. Do not let
    # earlier rows in the same file invalidate later effective dates.
    pending = []
    for row in valid:
        when = date.fromisoformat(row["day"])
        old = latest(db, row["sku"], when)
        if old and old.effective_date == when:
            if old.price != D(row["price"]):
                raise HTTPException(409, "Giá đã thay đổi, hãy xem lại.")
            continue
        previous = D(row["old"]) if row["old"] is not None else None
        if (old.price if old else None) != previous:
            raise HTTPException(
                409,
                "Giá cũ đã thay đổi. Hãy chọn lại tệp để kiểm tra trước khi áp dụng.",
            )
        pending.append(
            Price(sku=row["sku"], price=D(row["price"]), effective_date=when)
        )
    db.add_all(pending)
    batch.confirmed = len(pending)
    return {"inserted": batch.confirmed}


@router.get("")
def history(db: DB):
    return [
        {
            "sku": p.sku,
            "price": str(p.price),
            "effective_date": p.effective_date,
            "unit": m.unit,
            "name": m.name,
        }
        for p, m in db.execute(
            select(Price, Material)
            .join(Material)
            .order_by(Price.effective_date.desc(), Price.sku)
        )
    ]
