"""SignalDesk fixed rules — single source for caps/horizons/timeouts."""

from decimal import Decimal

STARTING_CASH_INR = Decimal("1000000.00")
MAX_POSITIONS = 5
MAX_WEIGHT_PCT = Decimal("25")
FORECAST_HORIZON_DAYS = 30
DIRECTION_POSITIVE_P = 0.55
DIRECTION_NEGATIVE_P = 0.45

MARKET_FETCH_TIMEOUT_S = 30
EVIDENCE_CACHE_TTL_S = 15 * 60
VERDICT_DISCLAIMER = (
    "Probabilistic scenario analysis over 30 trading days. "
    "Not investment advice."
)

TRUST_OFFICIAL = "official"
TRUST_MARKET = "market"
TRUST_NEWS = "news"
TRUST_SHOCK_UNVERIFIED = "shock-unverified"
TRUST_SHOCK_INJECTED = "shock-injected"
TRUST_SHOCK_GENUINE = "shock-genuine"
CORROBORATING_TRUST = {TRUST_OFFICIAL, TRUST_MARKET, TRUST_NEWS}
