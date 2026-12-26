from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), unique=True, nullable=False)


class Material(Base):
    __tablename__ = "materials"
    sku = Column(String(40), primary_key=True)
    name = Column(String(120), nullable=False)
    unit = Column(String(8), CheckConstraint("unit in ('m2','kg','m')"), nullable=False)


class Price(Base):
    __tablename__ = "prices"
    id = Column(Integer, primary_key=True)
    sku = Column(ForeignKey("materials.sku"), nullable=False)
    effective_date = Column(Date, nullable=False)
    price = Column(Numeric, CheckConstraint("price>0"), nullable=False)
    __table_args__ = (UniqueConstraint("sku", "effective_date"),)


class Quote(Base):
    __tablename__ = "quotes"
    code = Column(String(32), primary_key=True)
    project = Column(String(160), nullable=False)
    customer_id = Column(ForeignKey("customers.id"))
    latest = Column(Integer, nullable=False, default=1)
    status = Column(
        String(20),
        CheckConstraint("status in ('draft','sent','approved','signed')"),
        nullable=False,
    )
    revision = Column(Integer, nullable=False, default=1)


class Version(Base):
    __tablename__ = "versions"
    id = Column(Integer, primary_key=True)
    code = Column(ForeignKey("quotes.code"), nullable=False)
    number = Column(Integer, nullable=False)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    valid_until = Column(Date, nullable=False)
    sent_at = Column(DateTime(timezone=True))
    inputs = Column(JSONB(none_as_null=True))
    snapshot = Column(JSONB, nullable=False)
    sale = Column(Numeric, CheckConstraint("sale>0"), nullable=False)
    cost = Column(Numeric, CheckConstraint("cost>=0"), nullable=False)
    target = Column(
        Numeric, CheckConstraint("target>=0 and target<100"), nullable=False
    )
    sku = Column(ForeignKey("materials.sku"), nullable=False)
    sheet = Column(Numeric, CheckConstraint("sheet>0"), nullable=False)
    base_price = Column(Numeric, nullable=False)
    locked = Column(Numeric, CheckConstraint("locked >= 0 and locked <= sheet"))
    lock_ref = Column(String(100))
    __table_args__ = (UniqueConstraint("code", "number"),)


class Line(Base):
    __tablename__ = "cost_lines"
    id = Column(Integer, primary_key=True)
    version_id = Column(ForeignKey("versions.id"), nullable=False)
    item = Column(String(40), nullable=False)
    sku = Column(ForeignKey("materials.sku"))
    unit = Column(
        String(8), CheckConstraint("unit in ('m2','batch','order')"), nullable=False
    )
    quantity = Column(Numeric, CheckConstraint("quantity>0"), nullable=False)
    price = Column(Numeric, CheckConstraint("price>=0"), nullable=False)
    total = Column(Numeric, CheckConstraint("total>=0"), nullable=False)
    __table_args__ = (UniqueConstraint("version_id", "item"),)


class ImportBatch(Base):
    __tablename__ = "import_batches"
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    rows = Column(JSONB, nullable=False)
    confirmed = Column(Integer)


class User(Base):
    __tablename__ = "users"
    username = Column(String(64), primary_key=True)
    password_hash = Column(String, nullable=False)
    role = Column(
        String,
        CheckConstraint(
            "role in ('sales','manager','warehouse','admin')", name="ck_user_role"
        ),
        nullable=False,
    )
    name = Column(String, nullable=False)

    permissions = Column(JSONB(none_as_null=True))
    active = Column(Boolean, server_default="true", nullable=False)
    revision = Column(Integer, server_default="1", nullable=False)


class AccountEvent(Base):
    __tablename__ = "account_events"
    id = Column(Integer, primary_key=True)
    actor = Column(ForeignKey("users.username"), nullable=False)
    username = Column(ForeignKey("users.username"), nullable=False)
    at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    before = Column(JSONB(none_as_null=True))
    after = Column(JSONB, nullable=False)
    password_reset = Column(Boolean, nullable=False)


class LoginSession(Base):
    __tablename__ = "sessions"
    digest = Column(String(64), primary_key=True)
    username = Column(ForeignKey("users.username"), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)


class Approval(Base):
    __tablename__ = "approvals"
    id = Column(Integer, primary_key=True)
    version_id = Column(ForeignKey("versions.id"), nullable=False, unique=True)
    username = Column(ForeignKey("users.username"), nullable=False)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    before = Column(String, nullable=False)
    after = Column(String, nullable=False)
    reason = Column(String(500), nullable=False)
    price_id = Column(ForeignKey("prices.id"), nullable=False)
    margin = Column(Numeric, nullable=False)


class Lot(Base):
    __tablename__ = "lots"
    code = Column(String(48), primary_key=True)
    sku = Column(ForeignKey("materials.sku"), nullable=False)
    position = Column(Integer, nullable=False, default=0)
    opening = Column(Numeric, CheckConstraint("opening>=0"), nullable=False)
    on_hand = Column(Numeric, CheckConstraint("on_hand>=reserved"), nullable=False)
    reserved = Column(Numeric, CheckConstraint("reserved>=0"), nullable=False)
    minimum = Column(Numeric, CheckConstraint("minimum>=0"), nullable=False)


class Movement(Base):
    __tablename__ = "movements"
    id = Column(Integer, primary_key=True)
    reference = Column(String(60), nullable=False, unique=True)
    request_key = Column(String(128), nullable=False, unique=True)
    version_id = Column(ForeignKey("versions.id"), index=True)
    lot = Column(ForeignKey("lots.code"), nullable=False)
    kind = Column(
        String, CheckConstraint("kind in ('RECEIPT','ISSUE','RETURN')"), nullable=False
    )
    quantity = Column(Numeric, CheckConstraint("quantity>0"), nullable=False)
    note = Column(String(500), nullable=False)
    username = Column(ForeignKey("users.username"), nullable=False)
    at = Column(DateTime(timezone=True), nullable=False)
    result = Column(JSONB, nullable=False)
    __table_args__ = (CheckConstraint("(kind='RECEIPT')=(version_id IS NULL)"),)


class Proof(Base):
    __tablename__ = "reconciliation_proofs"
    id = Column(Integer, primary_key=True)
    version_id = Column(ForeignKey("versions.id"), nullable=False, index=True)
    username = Column(ForeignKey("users.username"), nullable=False)
    confirmed_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    reference = Column(String(100), nullable=False)
    actual_price = Column(Numeric, CheckConstraint("actual_price>0"), nullable=False)
    movement_ids = Column(JSONB, nullable=False)
