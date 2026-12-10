import pytest

from app.signaldesk import market_data
from tests.signaldesk.market_fixtures import fake_market


@pytest.fixture(autouse=True)
def _patched(monkeypatch):
    market_data.clear_cache()
    monkeypatch.setattr(market_data, "fetch_market_data_sync", fake_market)
    yield
    market_data.clear_cache()


def test_evidence_lists_all_items_with_trust(client):
    created = client.post(
        "/api/v1/signaldesk/reports", json={"symbol": "TCS"}
    ).json()
    items = client.get(
        f"/api/v1/signaldesk/reports/{created['id']}/evidence"
    ).json()["items"]
    assert items
    assert all(i["trust"] for i in items)
    nums = [int(i["evidence_id"][1:]) for i in items]
    assert nums == sorted(nums)


def test_shock_evidence_visible_and_rejected(client):
    created = client.post(
        "/api/v1/signaldesk/reports", json={"symbol": "TCS"}
    ).json()
    client.post(
        f"/api/v1/signaldesk/reports/{created['id']}/shocks",
        json={"kind": "poisoned"},
    )
    items = client.get(
        f"/api/v1/signaldesk/reports/{created['id']}/evidence"
    ).json()["items"]
    injected = [i for i in items if i["trust"] == "shock-injected"]
    assert injected and injected[0]["rejected"] is True
    assert "injection" in (injected[0]["reason"] or "")
