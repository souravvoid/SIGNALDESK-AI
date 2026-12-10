"""SignalDesk HTTP endpoints (docs/API_CONTRACTS.md).

Thin handlers: parsing + status codes. All domain logic lives in
app/signaldesk/. Reports/portfolio endpoints are added by US2/US4 phases
of specs/001-signaldesk-mvp/tasks.md.
"""

import asyncio
import uuid
from collections.abc import Generator
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.core.db import engine as app_engine
from app.models import PaperOrder, PaperPortfolio, Position, Report
from app.signaldesk import evidence as evidence_mod
from app.signaldesk import market_data, pipeline
from app.signaldesk import portfolio as portfolio_mod
from app.signaldesk.constants import (
    MAX_POSITIONS,
    MAX_WEIGHT_PCT,
    STARTING_CASH_INR,
)
from app.signaldesk.dbinit import ensure_signaldesk_tables
from app.signaldesk.universe import STOCKS, featured_stocks, get_stock

router = APIRouter(tags=["signaldesk"])


def get_signaldesk_session() -> Generator[Session]:
    ensure_signaldesk_tables(app_engine)
    with Session(app_engine) as session:
        yield session


def _mock_mode() -> bool:
    from app.signaldesk import agents as _agents

    return _agents.is_mock_mode()


@router.get("/signaldesk/health")
def health() -> dict:
    from app.signaldesk import agents as _agents

    mock = _mock_mode()
    return {
        "status": "ok",
        "mock_mode": mock,
        "model_id": None if mock else _agents.active_model_id(),
    }


@router.get("/signaldesk/universe")
def universe() -> dict:
    def pub(s) -> dict:
        return {
            "symbol": s.symbol,
            "company_name": s.company_name,
            "featured": s.featured,
        }

    return {
        "featured": [pub(s) for s in featured_stocks()],
        "all": [pub(s) for s in STOCKS],
    }


DBSession = Annotated[Session, Depends(get_signaldesk_session)]


class CreateReportBody(BaseModel):
    symbol: str


class ShockBody(BaseModel):
    kind: Literal["fake-news", "poisoned", "genuine"]


class OrderBody(BaseModel):
    symbol: str
    side: Literal["buy", "sell"]
    quantity: int = Field(ge=1)


def _load_report(session: Session, report_id: str) -> Report:
    try:
        rid = uuid.UUID(report_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="report not found")
    report = session.get(Report, rid)
    if report is None:
        raise HTTPException(status_code=404, detail="report not found")
    return report


@router.get("/signaldesk/stocks/{symbol}/snapshot")
async def snapshot(symbol: str) -> dict:
    stock = get_stock(symbol)
    if stock is None:
        raise HTTPException(status_code=404, detail=f"unknown symbol: {symbol}")
    bundle = await evidence_mod.build_evidence_bundle(stock.symbol)
    return {
        "symbol": stock.symbol,
        "company_name": stock.company_name,
        "last_close": bundle.statistics.get("last_close"),
        "last_close_as_of": bundle.statistics.get("last_close_as_of"),
        "statistics": bundle.statistics,
        "data_as_of": bundle.data_as_of.isoformat() if bundle.data_as_of else None,
        "gaps": bundle.gaps,
        "series": [
            {"date": dt.isoformat(), "close": close}
            for dt, close in bundle.closes[-252:]
        ],
    }


@router.post("/signaldesk/reports")
async def create_report(body: CreateReportBody, session: DBSession):
    stock = get_stock(body.symbol)
    if stock is None:
        raise HTTPException(status_code=404, detail=f"unknown symbol: {body.symbol}")
    try:
        report = await pipeline.create_report(session, stock.symbol)
    except Exception:
        return JSONResponse(
            status_code=502,
            content={"detail": "analysis unavailable", "report_id": None},
        )
    if report.status == "failed":
        return JSONResponse(
            status_code=502,
            content={
                "detail": "analysis unavailable",
                "report_id": str(report.id),
            },
        )
    return JSONResponse(
        status_code=201, content=pipeline.serialize_report(report)
    )


@router.get("/signaldesk/reports/{report_id}")
def get_report(report_id: str, session: DBSession) -> dict:
    return pipeline.serialize_report(_load_report(session, report_id))


@router.get("/signaldesk/reports/{report_id}/evidence")
def get_evidence(report_id: str, session: DBSession) -> dict:
    from app.models import EvidenceItem

    report = _load_report(session, report_id)
    rows = session.exec(
        select(EvidenceItem).where(EvidenceItem.report_id == report.id)
    ).all()

    def _num(r) -> int:
        suffix = r.evidence_id[1:]
        return int(suffix) if suffix.isdigit() else 0

    return {"items": [pipeline.serialize_evidence(r) for r in sorted(rows, key=_num)]}


@router.post("/signaldesk/reports/{report_id}/shocks")
async def apply_shock(report_id: str, body: ShockBody, session: DBSession):
    report = _load_report(session, report_id)
    if report.status != "ready":
        return JSONResponse(
            status_code=409,
            content={"detail": "report is not ready for shocks"},
        )
    try:
        updated, outcome = await pipeline.apply_shock(session, report, body.kind)
    except RuntimeError:
        return JSONResponse(
            status_code=502,
            content={
                "detail": "analysis unavailable",
                "report_id": str(report.id),
            },
        )
    return pipeline.serialize_report(updated, shock_outcome=outcome)


def _ensure_portfolio(session: Session) -> PaperPortfolio:
    portfolio = session.get(PaperPortfolio, 1)
    if portfolio is None:
        portfolio = PaperPortfolio(id=1, cash_inr=STARTING_CASH_INR)
        session.add(portfolio)
        session.commit()
        session.refresh(portfolio)
    return portfolio


def _latest_close(session: Session, symbol: str):
    reports = session.exec(
        select(Report)
        .where(Report.symbol == symbol.upper())
        .order_by(Report.created_at.desc())  # type: ignore[attr-defined]
    ).all()
    for r in reports:
        stats = r.statistics or {}
        if stats.get("last_close") is not None:
            return Decimal(str(stats["last_close"])), stats.get("last_close_as_of")
    return None, None


def _serialize_portfolio(session: Session) -> dict:
    portfolio = _ensure_portfolio(session)
    rows = session.exec(
        select(Position).where(
            Position.portfolio_id == 1, Position.quantity > 0
        )
    ).all()
    positions: list[dict] = []
    total = Decimal(portfolio.cash_inr)
    priced: list[tuple[Position, Decimal | None, str | None, Decimal]] = []
    for row in rows:
        close, as_of = _latest_close(session, row.symbol)
        value_price = close if close is not None else Decimal(row.avg_cost_inr)
        priced.append((row, close, as_of, value_price))
        total += Decimal(row.quantity) * value_price
    for row, close, as_of, _value_price in priced:
        weight = None
        if close is not None and total > 0:
            weight = round(float(Decimal(row.quantity) * close / total * 100), 2)
        positions.append(
            {
                "symbol": row.symbol,
                "quantity": row.quantity,
                "avg_cost_inr": float(row.avg_cost_inr),
                "last_close_inr": float(close) if close is not None else None,
                "last_close_as_of": as_of,
                "weight_pct": weight,
            }
        )
    return {
        "cash_inr": float(portfolio.cash_inr),
        "portfolio_value_inr": float(total),
        "positions": positions,
        "rules": {
            "cash_start_inr": float(STARTING_CASH_INR),
            "max_positions": MAX_POSITIONS,
            "max_weight_pct": float(MAX_WEIGHT_PCT),
        },
    }


@router.get("/signaldesk/portfolio")
def get_portfolio(session: DBSession) -> dict:
    return _serialize_portfolio(session)


@router.post("/signaldesk/portfolio/orders")
async def place_order(body: OrderBody, session: DBSession):
    stock = get_stock(body.symbol)
    if stock is None:
        raise HTTPException(status_code=404, detail=f"unknown symbol: {body.symbol}")
    fetched = await asyncio.to_thread(
        market_data.get_last_close_sync, stock.symbol
    )
    if fetched is None:
        return JSONResponse(
            status_code=409,
            content={"detail": "no price available for symbol"},
        )
    _fetched_at, price_float = fetched[0], fetched[1]
    price = Decimal(str(price_float))

    portfolio = _ensure_portfolio(session)
    rows = session.exec(
        select(Position).where(
            Position.portfolio_id == 1, Position.quantity > 0
        )
    ).all()
    state = {
        r.symbol: portfolio_mod.PositionState(
            r.symbol, r.quantity, Decimal(r.avg_cost_inr)
        )
        for r in rows
    }
    prices: dict[str, Decimal] = {}
    for sym, pos in state.items():
        close, _ = _latest_close(session, sym)
        prices[sym] = close if close is not None else pos.avg_cost_inr
    prices[stock.symbol] = price

    result = portfolio_mod.validate_and_apply(
        Decimal(portfolio.cash_inr),
        state,
        prices,
        stock.symbol,
        body.side,
        body.quantity,
        price,
    )

    # Persist result state (or unchanged state on rejection) + audit row.
    portfolio.cash_inr = result.cash_inr
    session.add(portfolio)
    for row in rows:
        new = result.positions.get(row.symbol)
        if new is None or new.quantity == 0:
            session.delete(row)
        else:
            row.quantity = new.quantity
            row.avg_cost_inr = new.avg_cost_inr
            session.add(row)
    for sym, pos in result.positions.items():
        if sym not in state and pos.quantity > 0:
            session.add(
                Position(
                    portfolio_id=1,
                    symbol=sym,
                    quantity=pos.quantity,
                    avg_cost_inr=pos.avg_cost_inr,
                )
            )
    session.add(
        PaperOrder(
            portfolio_id=1,
            symbol=stock.symbol,
            side=body.side,
            quantity=body.quantity,
            price_inr=price,
            status="filled" if result.ok else "rejected",
            reject_rule=result.reject_rule,
        )
    )
    session.commit()

    return {
        "status": "filled" if result.ok else "rejected",
        "reject_rule": result.reject_rule,
        "applied_price_inr": float(price),
        "portfolio": _serialize_portfolio(session),
    }
