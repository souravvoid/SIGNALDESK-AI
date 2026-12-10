"""Shared fake market payload (no network)."""

from datetime import UTC, datetime, timedelta


def fake_market(_symbol: str = "RELIANCE") -> dict:
    base = datetime(2025, 1, 1, tzinfo=UTC)
    closes = [(base + timedelta(days=i), 100.0 + i) for i in range(300)]
    return {
        "closes": closes,
        "financials": {"total_revenue": 1_000_000.0, "net_income": 50_000.0},
        "news": [
            {
                "title": "ExampleWire: company update",
                "source": "ExampleWire",
                "url": "https://example.invalid/news/1",
                "observed_at": base + timedelta(days=299),
            }
        ],
        "gaps": [],
    }
