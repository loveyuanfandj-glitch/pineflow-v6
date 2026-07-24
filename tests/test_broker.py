from decimal import Decimal

from app.broker import PositionState, apply_fill
from app.models import AlertAction


# Validates same-side fills use a weighted average and a partial exit preserves entry cost.
def test_apply_fill_adds_to_and_reduces_a_long_position() -> None:
    position = apply_fill(
        PositionState(),
        AlertAction.BUY,
        Decimal("2"),
        Decimal("100"),
    )
    position = apply_fill(
        position,
        AlertAction.BUY,
        Decimal("1"),
        Decimal("130"),
    )
    position = apply_fill(
        position,
        AlertAction.SELL,
        Decimal("1"),
        Decimal("120"),
    )

    assert position.quantity == Decimal("2")
    assert position.average_price == Decimal("110")
    assert position.realized_pnl == Decimal("10")
    assert position.side == "long"


# Validates an oversized opposing fill realizes PnL and opens the remainder at the fill price.
def test_apply_fill_reverses_a_position() -> None:
    long_position = PositionState(
        quantity=Decimal("2"),
        average_price=Decimal("100"),
    )

    short_position = apply_fill(
        long_position,
        AlertAction.SELL,
        Decimal("3"),
        Decimal("90"),
    )

    assert short_position.quantity == Decimal("-1")
    assert short_position.average_price == Decimal("90")
    assert short_position.realized_pnl == Decimal("-20")
    assert short_position.side == "short"
