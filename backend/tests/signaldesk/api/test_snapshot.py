from datetime import UTC, datetime, timedelta

import pytest

from app.signaldesk import market_data


@pytest.fixture(autouse=True)
def _clear_cache():
    market_data.clear_cache()
    yield
    market_data.clear_cache()


def _fake_market(_symbol: str):
    base = datetime(2025, 1, 1, tzinfo=UTC)
    closes = [(base + timedelta(days=i), 100.0 + i) for i in range(60)]
    return {
        "closes": closes,
        "financials": {"revenue": 12345},
        "news": [],
        "gaps": [],
    }


def test_snapshot_happy_path(monkeypatch, client):
    monkeypatch.setattr(market_data, "fetch_market_data_sync", _fake_market)
    r = client.get("/api/v1/signaldesk/stocks/RELIANCE/snapshot")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["symbol"] == "RELIANCE"
    assert body["last_close"] == 159.0
    assert body["last_close_as_of"]
    assert body["statistics"]["points"] == 60


def test_snapshot_unknown_symbol_404(client):
    r = client.get("/api/v1/signaldesk/stocks/NOTREAL/snapshot")
    assert r.status_code == 404


def test_universe_has_featured_shortlist(client):
    r = client.get("/api/v1/signaldesk/universe")
    assert r.status_code == 200
    body = r.json()
    assert 0 < len(body["featured"]) < len(body["all"])
    assert any(s["symbol"] == "RELIANCE" for s in body["featured"])


def test_health_no_secret_fields(client):
    r = client.get("/api/v1/signaldesk/health")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"status", "mock_mode", "model_id"}
