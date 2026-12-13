"""Money helpers. Amounts are Decimal, never float."""
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def to_money(amount: Decimal) -> Decimal:
    """Round to whole cents; a half cent rounds up."""
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def line_total(unit_price: Decimal, quantity: int, percent_off: int = 0) -> Decimal:
    """What the customer pays for one order line, after a percentage discount."""
    if quantity < 1:
        raise ValueError("quantity must be at least 1")
    if not 0 <= percent_off <= 100:
        raise ValueError("percent_off must be between 0 and 100")
    return to_money(unit_price * quantity * (100 - percent_off) / 100)
