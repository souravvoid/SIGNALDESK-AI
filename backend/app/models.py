import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from pydantic import EmailStr
from sqlalchemy import JSON, Column
from sqlmodel import Field, Relationship, SQLModel


def get_datetime_utc() -> datetime:
    return datetime.now(UTC)


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(SQLModel):
    email: EmailStr | None = Field(default=None, max_length=255)
    is_active: bool | None = None
    is_superuser: bool | None = None
    full_name: str | None = Field(default=None, max_length=255)
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


# Database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    created_at: datetime | None = Field(default_factory=get_datetime_utc)
    items: list[Item] = Relationship(back_populates="owner", cascade_delete=True)


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID
    created_at: datetime | None = None


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(default_factory=get_datetime_utc)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime | None = None


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


# --- SignalDesk AI tables (specs/001-signaldesk-mvp/data-model.md) ---
# Dialect-portable types only (SQLite local, Postgres possible later).


class Report(SQLModel, table=True):
    __tablename__ = "signaldesk_report"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    symbol: str = Field(index=True, max_length=32)
    status: str = Field(default="draft", max_length=32)
    provenance: str = Field(default="live", max_length=16)
    model_id: str | None = Field(default=None, max_length=128)
    data_as_of: datetime | None = Field(default=None)
    statistics: dict[str, Any] = Field(
        default_factory=dict, sa_column=Column(JSON)
    )
    bull: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    bear: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    risk: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    verdict: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    baseline_verdict: dict[str, Any] | None = Field(
        default=None, sa_column=Column(JSON)
    )
    gaps: list[Any] = Field(default_factory=list, sa_column=Column(JSON))
    held_by_guard: bool = Field(default=False)
    created_at: datetime | None = Field(default_factory=get_datetime_utc)
    updated_at: datetime | None = Field(default_factory=get_datetime_utc)
    evidence: list[EvidenceItem] = Relationship(
        back_populates="report", cascade_delete=True
    )


class EvidenceItem(SQLModel, table=True):
    __tablename__ = "signaldesk_evidence"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    report_id: uuid.UUID = Field(
        foreign_key="signaldesk_report.id", ondelete="CASCADE", index=True
    )
    evidence_id: str = Field(max_length=16)
    kind: str = Field(max_length=32)
    source: str = Field(max_length=128)
    source_url: str | None = Field(default=None, max_length=1024)
    trust: str = Field(max_length=32)
    title: str = Field(max_length=512)
    content: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    observed_at: datetime | None = Field(default=None)
    rejected: bool = Field(default=False)
    reason: str | None = Field(default=None, max_length=512)
    created_at: datetime | None = Field(default_factory=get_datetime_utc)
    report: Report | None = Relationship(back_populates="evidence")


class PaperPortfolio(SQLModel, table=True):
    __tablename__ = "signaldesk_portfolio"

    id: int = Field(default=1, primary_key=True)
    cash_inr: Decimal = Field(default=Decimal("1000000.00"))
    created_at: datetime | None = Field(default_factory=get_datetime_utc)


class Position(SQLModel, table=True):
    __tablename__ = "signaldesk_position"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    portfolio_id: int = Field(foreign_key="signaldesk_portfolio.id", index=True)
    symbol: str = Field(index=True, max_length=32)
    quantity: int = Field(default=0)
    avg_cost_inr: Decimal = Field(default=Decimal("0"))
    updated_at: datetime | None = Field(default_factory=get_datetime_utc)


class PaperOrder(SQLModel, table=True):
    __tablename__ = "signaldesk_paper_order"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    portfolio_id: int = Field(foreign_key="signaldesk_portfolio.id", index=True)
    symbol: str = Field(max_length=32)
    side: str = Field(max_length=8)
    quantity: int = Field(default=0)
    price_inr: Decimal = Field(default=Decimal("0"))
    status: str = Field(default="filled", max_length=16)
    reject_rule: str | None = Field(default=None, max_length=32)
    created_at: datetime | None = Field(default_factory=get_datetime_utc)
