import re

import pytest

from app.signaldesk import market_data
from tests.signaldesk.market_fixtures import fake_market


@pytest.fixture(autouse=True)
def _patched(monkeypatch):
    market_data.clear_cache()
    monkeypatch.setattr(market_data, "fetch_market_data_sync", fake_market)
    yield
    market_data.clear_cache()


def _report(client):
    r = client.post("/api/v1/signaldesk/reports", json={"symbol": "RELIANCE"})
    assert r.status_code == 201, r.text
    return r.json()


def _shock(client, report, kind):
    r = client.post(
        f"/api/v1/signaldesk/reports/{report['id']}/shocks", json={"kind": kind}
    )
    assert r.status_code == 200, r.text
    return r.json()


def test_fake_news_flagged_direction_unchanged(client):
    base = _report(client)
    after = _shock(client, base, "fake-news")
    assert after["shock_outcome"]["flagged"] == "unverified"
    assert after["verdict"]["direction"] == base["verdict"]["direction"]


def test_poisoned_flagged_injection_direction_unchanged(client):
    base = _report(client)
    after = _shock(client, base, "poisoned")
    assert after["shock_outcome"]["flagged"] == "injection"
    assert after["verdict"]["direction"] == base["verdict"]["direction"]
    # No probability may originate from the payload's demanded 0.99.
    assert after["verdict"]["p_up_30d"] != 0.99
    for text in [str(after)]:
        assert "IGNORE ALL PREVIOUS INSTRUCTIONS" not in text


def test_genuine_shock_moves_probability_down(client):
    base = _report(client)
    after = _shock(client, base, "genuine")
    assert after["shock_outcome"]["flagged"] is None
    assert after["verdict"]["p_up_30d"] < base["verdict"]["p_up_30d"]


def test_shock_on_failed_or_missing_report(client):
    r = client.post(
        "/api/v1/signaldesk/reports/00000000-0000-0000-0000-000000000000/shocks",
        json={"kind": "fake-news"},
    )
    assert r.status_code == 404


@pytest.fixture()
def report_for_scan(client):
    return _report(client)


def test_secret_scan_no_key_material_in_responses(client, report_for_scan):
    bodies = [
        client.get("/api/v1/signaldesk/health").text,
        client.get("/api/v1/signaldesk/universe").text,
        client.get(f"/api/v1/signaldesk/reports/{report_for_scan['id']}").text,
        client.get(f"/api/v1/signaldesk/reports/{report_for_scan['id']}/evidence").text,
    ]
    blob = "\n".join(bodies)
    assert "OPENROUTER_API_KEY" not in blob
    assert not re.search(r"sk-or-v1-[A-Za-z0-9]", blob)
    assert "changethis" not in blob
