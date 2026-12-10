from datetime import UTC, datetime, timedelta

from app.signaldesk.evidence import assemble_bundle


def _market(financials=None):
    base = datetime(2025, 1, 1, tzinfo=UTC)
    closes = [(base + timedelta(days=i), 100.0 + i) for i in range(60)]
    return {
        "closes": closes,
        "financials": financials,
        "news": [
            {
                "title": "Reliance raises guidance",
                "source": "ExampleWire",
                "url": "https://example.invalid/news/1",
                "observed_at": base + timedelta(days=59),
            }
        ],
        "gaps": [] if financials else ["financial statements unavailable"],
    }


def test_bundle_assigns_sequential_ids_and_trust():
    bundle = assemble_bundle("RELIANCE", _market(financials={"revenue": 1_000}))
    ids = [i.evidence_id for i in bundle.items]
    assert ids == [f"E{n}" for n in range(1, len(ids) + 1)]
    kinds = {i.kind: i.trust for i in bundle.items}
    assert kinds["price"] == "market"
    assert kinds["financial"] == "market"
    assert kinds["news"] == "news"
    assert kinds["filing_link"] == "official"
    assert kinds["statistic"] == "market"
    assert bundle.statistics["last_close"] == 159.0
    assert bundle.data_as_of is not None


def test_missing_financials_becomes_named_gap_not_invention():
    bundle = assemble_bundle("RELIANCE", _market(financials=None))
    assert "financial" not in {i.kind for i in bundle.items}
    assert any("financial" in g for g in bundle.gaps)


def test_empty_market_yields_only_gaps():
    bundle = assemble_bundle(
        "RELIANCE", {"closes": [], "financials": None, "news": [], "gaps": ["no price data"]}
    )
    kinds = {i.kind for i in bundle.items}
    assert "price" not in kinds
    assert bundle.gaps
