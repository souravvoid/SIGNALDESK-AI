"""Evidence bundle assembly (pure given market payload — unit-testable).

Assigns stable report-scoped IDs (E1, E2, …), trust levels, and computed
statistic items. Missing fields become named gaps, never inventions.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.signaldesk import market_data
from app.signaldesk.constants import (
    TRUST_MARKET,
    TRUST_NEWS,
    TRUST_OFFICIAL,
)
from app.signaldesk.statistics import compute_statistics


@dataclass
class EvidenceItemData:
    evidence_id: str
    kind: str
    source: str
    trust: str
    title: str
    content: dict[str, Any] = field(default_factory=dict)
    source_url: str | None = None
    observed_at: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "kind": self.kind,
            "source": self.source,
            "source_url": self.source_url,
            "trust": self.trust,
            "title": self.title,
            "content": self.content,
            "observed_at": self.observed_at.isoformat()
            if self.observed_at
            else None,
        }


@dataclass
class Bundle:
    symbol: str
    items: list[EvidenceItemData]
    statistics: dict[str, Any]
    gaps: list[str]
    data_as_of: datetime | None
    closes: list[tuple[datetime, float]] = field(default_factory=list)

    def id_map(self) -> dict[str, EvidenceItemData]:
        return {i.evidence_id: i for i in self.items}


def assemble_bundle(symbol: str, market: dict[str, Any]) -> Bundle:
    items: list[EvidenceItemData] = []

    def add(**kw: Any) -> None:
        items.append(
            EvidenceItemData(evidence_id=f"E{len(items) + 1}", **kw)
        )

    closes = market.get("closes") or []
    stats, stat_gaps = compute_statistics(closes)

    if closes:
        add(
            kind="price",
            source="yfinance (daily bars)",
            trust=TRUST_MARKET,
            title=f"{symbol} daily closes — {len(closes)} sessions",
            content={
                "points": len(closes),
                "first_close": closes[0][1],
                "last_close": closes[-1][1],
            },
            observed_at=closes[-1][0],
        )

    financials = market.get("financials")
    if financials:
        add(
            kind="financial",
            source="yfinance (company financials)",
            trust=TRUST_MARKET,
            title=f"{symbol} reported financials (latest period)",
            content={"figures": financials},
            observed_at=closes[-1][0] if closes else None,
        )

    for n in market.get("news") or []:
        add(
            kind="news",
            source=str(n.get("source", "news"))[:128],
            trust=TRUST_NEWS,
            title=str(n.get("title", "untitled"))[:300],
            content={"excerpt": str(n.get("title", ""))[:300]},
            source_url=n.get("url"),
            observed_at=n.get("observed_at"),
        )

    add(
        kind="filing_link",
        source="NSE (link)",
        trust=TRUST_OFFICIAL,
        title=f"{symbol} NSE quote & filings page (link only, not parsed)",
        content={"note": "Outbound link; filing PDFs are not parsed in MVP."},
        source_url=(
            f"https://www.nseindia.com/get-quotes/equity?symbol={symbol.upper()}"
        ),
        observed_at=None,
    )

    if closes:
        add(
            kind="statistic",
            source="computed (deterministic)",
            trust=TRUST_MARKET,
            title=f"{symbol} computed returns/volatility/drawdown",
            content={"statistics": stats},
            observed_at=closes[-1][0],
        )

    gaps: list[str] = []
    for g in list(market.get("gaps") or []) + stat_gaps:
        if g not in gaps:
            gaps.append(g)

    observed = [i.observed_at for i in items if i.observed_at is not None]
    data_as_of = max(observed) if observed else None

    return Bundle(
        symbol=symbol.upper(),
        items=items,
        statistics=stats,
        gaps=gaps,
        data_as_of=data_as_of,
        closes=closes,
    )


async def build_evidence_bundle(symbol: str) -> Bundle:
    market = await market_data.fetch_market_data(symbol)
    return assemble_bundle(symbol.upper(), market)
