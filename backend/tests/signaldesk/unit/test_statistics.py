from datetime import UTC, datetime, timedelta

from app.signaldesk.statistics import compute_statistics


def _series(n: int, start: float = 100.0, step: float = 0.1):
    base = datetime(2025, 1, 1, tzinfo=UTC)
    return [(base + timedelta(days=i), start + step * i) for i in range(n)]


def test_empty_series_reports_gaps_no_crash():
    stats, gaps = compute_statistics([])
    assert stats["last_close"] is None
    assert gaps


def test_single_point_no_division_by_zero():
    stats, gaps = compute_statistics(_series(1))
    assert stats["last_close"] == 100.0
    assert stats["volatility_pct"] is None
    assert stats["returns_pct"] == {}


def test_window_returns_and_last_close():
    stats, _ = compute_statistics(_series(300, start=100.0, step=1.0))
    assert stats["last_close"] == 399.0
    assert stats["points"] == 300
    # 1y window (~252 trading rows back): 399 vs value 252 rows earlier.
    assert stats["returns_pct"]["1y"] > 0
    assert stats["returns_pct"]["1m"] > 0


def test_flat_series_zero_volatility_and_drawdown():
    base = datetime(2025, 1, 1, tzinfo=UTC)
    closes = [(base + timedelta(days=i), 50.0) for i in range(100)]
    stats, _ = compute_statistics(closes)
    assert stats["volatility_pct"] == 0.0
    assert stats["max_drawdown_pct"] == 0.0


def test_drawdown_computed_on_decline():
    base = datetime(2025, 1, 1, tzinfo=UTC)
    closes = [(base + timedelta(days=i), 100.0 - i) for i in range(51)]
    stats, _ = compute_statistics(closes)
    # peak 100 -> trough 50 = -50%
    assert stats["max_drawdown_pct"] == -50.0
