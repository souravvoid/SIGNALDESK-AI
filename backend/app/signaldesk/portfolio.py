"""Deterministic paper-portfolio rules (Constitution II, FR-011).

Pure functions over Decimal state. The LLM is never consulted here.
Check order (first failure named): position_not_held → insufficient_shares
→ insufficient_cash → max_positions → max_weight.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from app.signaldesk.constants import MAX_POSITIONS, MAX_WEIGHT_PCT


@dataclass
class PositionState:
    symbol: str
    quantity: int = 0
    avg_cost_inr: Decimal = Decimal("0")


@dataclass
class OrderResult:
    ok: bool
    reject_rule: str | None
    cash_inr: Decimal
    positions: dict[str, PositionState] = field(default_factory=dict)


def portfolio_value(
    cash: Decimal,
    positions: dict[str, PositionState],
    prices: dict[str, Decimal],
) -> Decimal:
    total = cash
    for sym, pos in positions.items():
        price = prices.get(sym, pos.avg_cost_inr)
        total += Decimal(pos.quantity) * price
    return total


def validate_and_apply(
    cash: Decimal,
    positions: dict[str, PositionState],
    prices: dict[str, Decimal],
    symbol: str,
    side: str,
    quantity: int,
    price: Decimal,
) -> OrderResult:
    new_positions = {
        s: PositionState(p.symbol, p.quantity, p.avg_cost_inr)
        for s, p in positions.items()
    }

    def reject(rule: str) -> OrderResult:
        return OrderResult(False, rule, cash, new_positions)

    if quantity < 1:
        raise ValueError("quantity must be >= 1")

    held = new_positions.get(symbol)

    if side == "sell":
        if held is None or held.quantity <= 0:
            return reject("position_not_held")
        if quantity > held.quantity:
            return reject("insufficient_shares")
        held.quantity -= quantity
        new_cash = cash + Decimal(quantity) * price
        if held.quantity == 0:
            del new_positions[symbol]
        return OrderResult(True, None, new_cash, new_positions)

    # buy
    cost = Decimal(quantity) * price
    if cost > cash:
        return reject("insufficient_cash")
    is_new = held is None or held.quantity == 0
    if is_new and len([p for p in new_positions.values() if p.quantity > 0]) >= MAX_POSITIONS:
        return reject("max_positions")
    value_before = portfolio_value(cash, new_positions, prices)
    if value_before > 0:
        held_qty = held.quantity if held else 0
        weight_after = (
            Decimal(held_qty + quantity) * price / value_before * Decimal(100)
        )
        if weight_after > MAX_WEIGHT_PCT:
            return reject("max_weight")

    new_cash = cash - cost
    if held is None:
        new_positions[symbol] = PositionState(symbol, quantity, price)
    else:
        total_qty = held.quantity + quantity
        held.avg_cost_inr = (
            held.avg_cost_inr * Decimal(held.quantity) + cost
        ) / Decimal(total_qty)
        held.quantity = total_qty
    return OrderResult(True, None, new_cash, new_positions)
