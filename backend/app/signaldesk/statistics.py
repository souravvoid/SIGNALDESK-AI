"""Deterministic performance/risk statistics (Constitution II).

Pure functions of the closes list — no model, no network. Windows are in
trading rows (sessions), matching how daily bars arrive.
"""

import math
import statistics as _stats
from datetime import datetime

Close = tuple[datetime, float]

_WINDOWS = {"1m": 21, "3m": 63, "6m": 126, "1y": 252}


def compute_statistics(closes: list[Close]) -> tuple[dict, list[str]]:
    """closes: chronologically sorted (datetime, close) pairs."""
    gaps: list[str] = []
    if not closes:
        return (
            {
                "last_close": None,
                "last_close_as_of": None,
                "returns_pct": {},
                "volatility_pct": None,
                "max_drawdown_pct": None,
                "points": 0,
            },
            ["no price history available"],
        )

    values = [c for _, c in closes]
    last_at, last_close = closes[-1]

    returns: dict[str, float] = {}
    for label, window in _WINDOWS.items():
        if len(values) > window and values[-1 - window] > 0:
            returns[label] = round(
                (values[-1] / values[-1 - window] - 1.0) * 100.0, 2
            )

    volatility: float | None = None
    if len(values) >= 3:
        daily = [
            values[i] / values[i - 1] - 1.0
            for i in range(1, len(values))
            if values[i - 1] > 0
        ]
        if len(daily) >= 2:
            volatility = round(_stats.stdev(daily) * math.sqrt(252) * 100.0, 2)

    peak = values[0]
    max_dd = 0.0
    for v in values:
        peak = max(peak, v)
        if peak > 0:
            max_dd = min(max_dd, (v / peak - 1.0) * 100.0)

    return (
        {
            "last_close": last_close,
            "last_close_as_of": last_at.isoformat(),
            "returns_pct": returns,
            "volatility_pct": volatility,
            "max_drawdown_pct": round(max_dd, 2),
            "points": len(values),
        },
        gaps,
    )
