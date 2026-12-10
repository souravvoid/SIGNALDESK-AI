import pytest

from app.signaldesk import market_data
from tests.signaldesk.market_fixtures import fake_market


@pytest.fixture(autouse=True)
def _patched(monkeypatch):
    market_data.clear_cache()
    monkeypatch.setattr(market_data, "fetch_market_data_sync", fake_market)
    yield
    market_data.clear_cache()


def test_create_report_mock_ready(client):
    r = client.post("/api/v1/signaldesk/reports", json={"symbol": "RELIANCE"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "ready"
    assert body["provenance"] == "mock"  # no key in test env
    assert body["model_id"] == "mock"
    assert body["bull"]["claims"]
    assert body["bear"]["claims"]
    v = body["verdict"]
    assert v["disclaimer"]
    total = v["scenarios"]["bull"] + v["scenarios"]["base"] + v["scenarios"]["bear"]
    assert abs(total - 1.0) < 0.001
    ev = client.get(f"/api/v1/signaldesk/reports/{body['id']}/evidence").json()
    ids = {i["evidence_id"] for i in ev["items"]}
    for claim in body["bull"]["claims"] + body["bear"]["claims"]:
        assert set(claim["evidence_ids"]) <= ids


def test_create_report_unknown_symbol(client):
    r = client.post("/api/v1/signaldesk/reports", json={"symbol": "NOPE"})
    assert r.status_code == 404


def test_get_report_roundtrip(client):
    created = client.post(
        "/api/v1/signaldesk/reports", json={"symbol": "INFY"}
    ).json()
    got = client.get(f"/api/v1/signaldesk/reports/{created['id']}")
    assert got.status_code == 200
    assert got.json()["id"] == created["id"]
    assert client.get("/api/v1/signaldesk/reports/00000000-0000-0000-0000-000000000000").status_code == 404
