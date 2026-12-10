from decimal import Decimal

from app.signaldesk.portfolio import PositionState, validate_and_apply

CASH = Decimal("1000000")


def test_buy_fill_and_avg_cost():
    r = validate_and_apply(CASH, {}, {}, "RELIANCE", "buy", 100, Decimal("100"))
    assert r.ok and r.cash_inr == Decimal("990000")
    assert r.positions["RELIANCE"].quantity == 100
    r2 = validate_and_apply(
        r.cash_inr, r.positions, {"RELIANCE": Decimal("100")},
        "RELIANCE", "buy", 100, Decimal("200"),
    )
    assert r2.ok
    assert r2.positions["RELIANCE"].avg_cost_inr == Decimal("150")


def test_exactly_25pct_passes_over_fails():
    ok = validate_and_apply(CASH, {}, {}, "RELIANCE", "buy", 2500, Decimal("100"))
    assert ok.ok
    over = validate_and_apply(CASH, {}, {}, "RELIANCE", "buy", 2501, Decimal("100"))
    # cost 250100 < cash, so cash check passes; weight 25.01% must reject
    assert not over.ok and over.reject_rule == "max_weight"


def test_insufficient_cash_precedes_weight():
    r = validate_and_apply(CASH, {}, {}, "RELIANCE", "buy", 20000, Decimal("100"))
    assert not r.ok and r.reject_rule == "insufficient_cash"


def test_sixth_position_rejected():
    positions = {
        f"S{i}": PositionState(f"S{i}", 1, Decimal("100")) for i in range(5)
    }
    prices = {f"S{i}": Decimal("100") for i in range(5)}
    r = validate_and_apply(
        CASH, positions, prices, "NEW", "buy", 1, Decimal("100")
    )
    assert not r.ok and r.reject_rule == "max_positions"


def test_sell_rules():
    held = {"RELIANCE": PositionState("RELIANCE", 10, Decimal("100"))}
    prices = {"RELIANCE": Decimal("120")}
    not_held = validate_and_apply(CASH, held, prices, "INFY", "sell", 1, Decimal("100"))
    assert not_held.reject_rule == "position_not_held"
    too_many = validate_and_apply(CASH, held, prices, "RELIANCE", "sell", 11, Decimal("120"))
    assert too_many.reject_rule == "insufficient_shares"
    ok = validate_and_apply(CASH, held, prices, "RELIANCE", "sell", 10, Decimal("120"))
    assert ok.ok and ok.cash_inr == CASH + Decimal("1200")
    assert "RELIANCE" not in ok.positions
