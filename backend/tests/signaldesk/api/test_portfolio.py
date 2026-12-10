from datetime import UTC, datetime

import pytest

from app.api.routes import signaldesk as routes
from app.signaldesk import market_data
from tests.signaldesk.market_fixtures import fake_market


@pytest.fixture(autouse=True)
def _patched(monkeypatch):
    market_data.clear_cache()
    monkeypatch.setattr(market_data, "fetch_market_data_sync", fake_market)
    # Portfolio pricing: flat Rs 100 for every symbol (deterministic).
    monkeypatch.setattr(
        routes.market_data,
        "get_last_close_sync",
        lambda symbol: (datetime.now(UTC), 100.0),
    )
    yield
    market_data.clear_cache()


def _buy(client, symbol, qty):
    return client.post(
        "/api/v1/signaldesk/portfolio/orders",
        json={"symbol": symbol, "side": "buy", "quantity": qty},
    )


def test_initial_portfolio(client):
    body = client.get("/api/v1/signaldesk/portfolio").json()
    assert body["cash_inr"] == 1_000_000
    assert body["positions"] == []


def test_buy_fill_then_weight_rejection(client):
    r = _buy(client, "RELIANCE", 1000)
    assert r.json()["status"] == "filled", r.text
    r2 = _buy(client, "RELIANCE", 2000)  # would reach 30% > 25% cap
    assert r2.json()["status"] == "rejected"
    assert r2.json()["reject_rule"] == "max_weight"


def test_insufficient_cash_and_unheld_sell(client):
    r = _buy(client, "RELIANCE", 20000)
    assert r.json()["reject_rule"] == "insufficient_cash"
    s = client.post(
        "/api/v1/signaldesk/portfolio/orders",
        json={"symbol": "INFY", "side": "sell", "quantity": 1},
    )
    assert s.json()["reject_rule"] == "position_not_held"


def test_sixth_position_rejected(client):
    for sym in ["RELIANCE", "TCS", "HDFCBANK", "INFY", "SBIN"]:
        assert _buy(client, sym, 10).json()["status"] == "filled"
    r = _buy(client, "BHARTIARTL", 10)
    assert r.json()["reject_rule"] == "max_positions"


def test_bad_quantity_422(client):
    r = client.post(
        "/api/v1/signaldesk/portfolio/orders",
        json={"symbol": "TCS", "side": "buy", "quantity": 0},
    )
    assert r.status_code == 422
