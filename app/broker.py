from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.models import AlertAction

ZERO = Decimal("0")


@dataclass(frozen=True, slots=True)
class PositionState:
    quantity: Decimal = ZERO
    average_price: Decimal = ZERO
    realized_pnl: Decimal = ZERO

    @property
    def side(self) -> str:
        if self.quantity > ZERO:
            return "long"
        if self.quantity < ZERO:
            return "short"
        return "flat"


def apply_fill(
    position: PositionState,
    action: AlertAction,
    quantity: Decimal,
    price: Decimal,
) -> PositionState:
    delta = quantity if action is AlertAction.BUY else -quantity
    new_quantity = position.quantity + delta

    if position.quantity == ZERO or position.quantity * delta > ZERO:
        total_cost = abs(position.quantity) * position.average_price + abs(delta) * price
        return PositionState(
            quantity=new_quantity,
            average_price=total_cost / abs(new_quantity),
            realized_pnl=position.realized_pnl,
        )

    closed_quantity = min(abs(position.quantity), abs(delta))
    pnl_per_unit = (
        price - position.average_price
        if position.quantity > ZERO
        else position.average_price - price
    )
    realized_pnl = position.realized_pnl + closed_quantity * pnl_per_unit

    if new_quantity == ZERO:
        average_price = ZERO
    elif position.quantity * new_quantity < ZERO:
        average_price = price
    else:
        average_price = position.average_price

    return PositionState(
        quantity=new_quantity,
        average_price=average_price,
        realized_pnl=realized_pnl,
    )
