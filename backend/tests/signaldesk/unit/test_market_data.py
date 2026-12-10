"""Market-data adapter: fake yfinance module, no network."""

import sys
import time
import types
from datetime import UTC, datetime

import pandas as pd
import pytest

from app.signaldesk import market_data


@pytest.fixture(autouse=True)
def _clean_cache():
    market_data.clear_cache()
    yield
    market_data.clear_cache()


def _install_yf(monkeypatch, ticker):
    module = types.ModuleType("yfinance")
    module.Ticker = lambda _symbol: ticker
    monkeypatch.setitem(sys.modules, "yfinance", module)


class _GoodTicker:
    def __init__(self, hist, fin, news):
        self._hist = hist
        self._fin = fin
        self._news = news

    def history(self, **_kwargs):
        return self._hist

    @property
    def financials(self):
        return self._fin

    @property
    def news(self):
        return self._news


class _EmptyTicker:
    def history(self, **_kwargs):
        return pd.DataFrame()

    @property
    def financials(self):
        return pd.DataFrame()

    @property
    def news(self):
        return []


class _BrokenTicker:
    def history(self, **_kwargs):
        raise RuntimeError("down")

    @property
    def financials(self):
        raise RuntimeError("down")

    @property
    def news(self):
        raise RuntimeError("down")


def test_fetch_sync_parses_history_financials_news(monkeypatch):
    index = pd.DatetimeIndex(
        [datetime(2026, 12, 8, tzinfo=UTC), datetime(2026, 12, 9, tzinfo=UTC)]
    )
    hist = pd.DataFrame({"Close": [100.0, 101.5]}, index=index)
    fin = pd.DataFrame(
        {"latest": [1000.0, True, "n/a"]},
        index=["revenue", "flag", "note"],
    )
    news = [
        {
            "providerPublishTime": 1765300000,
            "title": "x" * 400,
            "publisher": "Wire",
            "link": "https://example.invalid/a",
        },
        {"provider": "Other", "title": "no timestamp"},
    ]
    _install_yf(monkeypatch, _GoodTicker(hist, fin, news))

    data = market_data.fetch_market_data_sync("reliance")

    assert data["gaps"] == []
    assert [close for _, close in data["closes"]] == [100.0, 101.5]
    assert data["financials"]["revenue"] == 1000.0
    assert data["financials"]["flag"] == "True"
    assert data["financials"]["note"] == "n/a"
    assert len(data["news"]) == 2
    assert len(data["news"][0]["title"]) == 300
    assert data["news"][0]["source"] == "Wire"
    assert data["news"][0]["url"] == "https://example.invalid/a"
    assert data["news"][0]["observed_at"] is not None
    assert data["news"][1]["source"] == "Other"
    assert data["news"][1]["observed_at"] is None


def test_fetch_sync_parses_new_nested_news_schema(monkeypatch):
    news = [
        {
            "id": "x",
            "content": {
                "title": "Jio venture announced",
                "pubDate": "2026-12-04T12:16:43Z",
                "provider": {"displayName": "Investment Monitor"},
                "canonicalUrl": {"url": "https://example.invalid/story"},
            },
        }
    ]
    _install_yf(monkeypatch, _GoodTicker(pd.DataFrame(), pd.DataFrame(), news))

    data = market_data.fetch_market_data_sync("RELIANCE")

    item = data["news"][0]
    assert item["title"] == "Jio venture announced"
    assert item["source"] == "Investment Monitor"
    assert item["url"] == "https://example.invalid/story"
    assert item["observed_at"] == datetime(2026, 12, 4, 12, 16, 43, tzinfo=UTC)


def test_fetch_sync_adds_utc_to_naive_timestamps(monkeypatch):
    index = pd.DatetimeIndex([datetime(2026, 12, 9)])
    hist = pd.DataFrame({"Close": [50.0]}, index=index)
    _install_yf(monkeypatch, _GoodTicker(hist, pd.DataFrame(), []))

    data = market_data.fetch_market_data_sync("RELIANCE")

    assert data["closes"][0][0].tzinfo is UTC
    assert "financial statements unavailable" in data["gaps"]


def test_fetch_sync_names_gaps_when_source_is_empty(monkeypatch):
    _install_yf(monkeypatch, _EmptyTicker())

    data = market_data.fetch_market_data_sync("RELIANCE")

    assert data["gaps"] == [
        "no price history returned by market data source",
        "financial statements unavailable",
    ]
    assert data["financials"] is None
    assert data["news"] == []


def test_fetch_sync_names_gaps_when_source_raises(monkeypatch):
    _install_yf(monkeypatch, _BrokenTicker())

    data = market_data.fetch_market_data_sync("RELIANCE")

    assert data["gaps"] == [
        "price history fetch failed",
        "financial statements unavailable",
        "news fetch failed",
    ]


def test_is_number_rejects_bools_and_strings():
    assert market_data._is_number(1)
    assert market_data._is_number(1.5)
    assert not market_data._is_number(True)
    assert not market_data._is_number("1")
    assert not market_data._is_number(None)


@pytest.mark.asyncio
async def test_fetch_async_caches_success(monkeypatch):
    calls: list[str] = []
    observed = datetime(2026, 12, 9, tzinfo=UTC)

    def fake_sync(symbol):
        calls.append(symbol)
        return {
            "closes": [(observed, 1.0)],
            "financials": None,
            "news": [],
            "gaps": [],
        }

    monkeypatch.setattr(market_data, "fetch_market_data_sync", fake_sync)

    first = await market_data.fetch_market_data("reliance")
    second = await market_data.fetch_market_data("RELIANCE")

    assert first is second
    assert calls == ["RELIANCE"]


@pytest.mark.asyncio
async def test_fetch_async_timeout_returns_gap(monkeypatch):
    async def fake_wait_for(awaitable, **_kwargs):
        awaitable.close()
        raise TimeoutError

    monkeypatch.setattr(market_data.asyncio, "wait_for", fake_wait_for)

    data = await market_data.fetch_market_data("RELIANCE")

    assert data == {
        "closes": [],
        "financials": None,
        "news": [],
        "gaps": ["market data fetch timed out"],
    }


def test_get_last_close_uses_fresh_cache():
    observed = datetime(2026, 12, 9, tzinfo=UTC)
    market_data._cache["X"] = (
        time.monotonic() + 60,
        {"closes": [(observed, 9.5)]},
    )

    assert market_data.get_last_close_sync("x") == (observed, 9.5)


def test_get_last_close_fetches_and_caches(monkeypatch):
    observed = datetime(2026, 12, 9, tzinfo=UTC)

    def fake_sync(_symbol):
        return {"closes": [(observed, 7.0)]}

    monkeypatch.setattr(market_data, "fetch_market_data_sync", fake_sync)
    monkeypatch.setattr(market_data, "EVIDENCE_CACHE_TTL_S", 60.0)

    assert market_data.get_last_close_sync("y") == (observed, 7.0)
    assert "Y" in market_data._cache


def test_get_last_close_returns_none_without_closes(monkeypatch):
    monkeypatch.setattr(
        market_data, "fetch_market_data_sync", lambda _symbol: {"closes": []}
    )

    assert market_data.get_last_close_sync("z") is None
