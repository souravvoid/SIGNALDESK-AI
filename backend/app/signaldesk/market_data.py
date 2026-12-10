"""yfinance adapter (research D4).

yfinance is synchronous and unofficial: every call runs in a thread with a
timeout, every missing field degrades to a named gap, timestamps are kept.
Nothing here may raise into the pipeline — gaps, not explosions.
"""

import asyncio
import time
from datetime import UTC, datetime
from typing import Any

from app.signaldesk.constants import (
    EVIDENCE_CACHE_TTL_S,
    MARKET_FETCH_TIMEOUT_S,
)
from app.signaldesk.universe import get_stock

_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def clear_cache() -> None:
    _cache.clear()


def fetch_market_data_sync(symbol: str) -> dict[str, Any]:
    """Blocking fetch. Returns {closes, financials, news, gaps}."""
    gaps: list[str] = []
    closes: list[tuple[datetime, float]] = []
    financials: dict[str, Any] | None = None
    news: list[dict[str, Any]] = []

    stock = get_stock(symbol)
    yf_symbol = stock.yfinance_symbol if stock else f"{symbol.upper()}.NS"

    try:
        import yfinance as yf

        ticker = yf.Ticker(yf_symbol)
        hist = ticker.history(period="1y", interval="1d", auto_adjust=False)
        if hist is not None and len(hist) > 0 and "Close" in hist.columns:
            for ts, close in zip(hist.index, hist["Close"], strict=True):
                dt = ts.to_pydatetime()
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=UTC)
                closes.append((dt, float(close)))
        else:
            gaps.append("no price history returned by market data source")
    except Exception:
        gaps.append("price history fetch failed")

    try:
        fin = ticker.financials  # type: ignore[has-type]
        if fin is not None and len(fin) > 0:
            latest = fin.iloc[:, 0]
            financials = {
                str(k): (float(v) if _is_number(v) else str(v))
                for k, v in list(latest.items())[:12]
            }
        else:
            gaps.append("financial statements unavailable")
    except Exception:
        gaps.append("financial statements unavailable")

    try:
        raw_news = ticker.news or []  # type: ignore[has-type]
        for item in raw_news[:5]:
            news.append(_news_item(item))
    except Exception:
        gaps.append("news fetch failed")

    return {
        "closes": closes,
        "financials": financials,
        "news": news,
        "gaps": gaps,
    }


def _news_item(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize yfinance news across the old flat and new nested schemas."""
    content = item.get("content")
    content = content if isinstance(content, dict) else {}
    provider = content.get("provider")
    provider_name = provider.get("displayName") if isinstance(provider, dict) else None
    canonical = content.get("canonicalUrl")
    canonical_url = canonical.get("url") if isinstance(canonical, dict) else None

    observed: datetime | None = None
    pub_date = content.get("pubDate") or content.get("displayTime")
    if isinstance(pub_date, str):
        try:
            observed = datetime.fromisoformat(pub_date.replace("Z", "+00:00"))
        except ValueError:
            observed = None
    if observed is None:
        ts = item.get("providerPublishTime")
        if isinstance(ts, (int, float)):
            observed = datetime.fromtimestamp(int(ts), tz=UTC)

    legacy_provider = item.get("provider")
    return {
        "title": str(content.get("title") or item.get("title") or "untitled")[:300],
        "source": str(
            provider_name
            or item.get("publisher")
            or (legacy_provider if isinstance(legacy_provider, str) else None)
            or "news"
        )[:128],
        "url": str(canonical_url or item.get("link") or "")[:1024] or None,
        "observed_at": observed,
    }


def _is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


async def fetch_market_data(symbol: str) -> dict[str, Any]:
    """Cached async wrapper: threadpool + timeout, failures → gaps."""
    key = symbol.upper()
    now = time.monotonic()
    hit = _cache.get(key)
    if hit and hit[0] > now:
        return hit[1]
    try:
        data = await asyncio.wait_for(
            asyncio.to_thread(fetch_market_data_sync, key),
            timeout=MARKET_FETCH_TIMEOUT_S,
        )
    except TimeoutError:
        return {
            "closes": [],
            "financials": None,
            "news": [],
            "gaps": ["market data fetch timed out"],
        }
    if data.get("closes"):
        _cache[key] = (now + EVIDENCE_CACHE_TTL_S, data)
    return data


def get_last_close_sync(symbol: str) -> tuple[float, datetime] | None:
    """Last close for portfolio pricing (call via to_thread from async)."""
    key = symbol.upper()
    hit = _cache.get(key)
    now = time.monotonic()
    if hit and hit[0] > now:
        closes = hit[1].get("closes") or []
        return closes[-1] if closes else None
    data = fetch_market_data_sync(key)
    closes = data.get("closes") or []
    if closes:
        _cache[key] = (now + EVIDENCE_CACHE_TTL_S, data)
        return closes[-1]
    return None
