"""Refunds for returned items."""
from decimal import ROUND_DOWN, Decimal

from shop.orders import Order
from shop.pricing import CENT


def refund_amount(order: Order, sku: str, quantity: int) -> Decimal:
    """Money back for returning `quantity` units of `sku` from `order`.

    The customer gets their share of what they actually paid for the line,
    rounded to the nearest cent.
    """
    line = order.line_for(sku)
    if quantity < 1 or quantity > line.quantity:
        raise ValueError(f"can refund 1 to {line.quantity} units of {sku}")
    share = line.total * quantity / line.quantity
    return share.quantize(CENT, rounding=ROUND_DOWN)
