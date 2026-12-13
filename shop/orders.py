"""Orders: what was bought and what was actually paid per line."""
from dataclasses import dataclass
from decimal import Decimal

from shop.cart import Cart
from shop.catalog import price_of
from shop.pricing import line_total


@dataclass(frozen=True)
class OrderLine:
    sku: str
    quantity: int
    total: Decimal  # paid for the whole line, after any discount


@dataclass(frozen=True)
class Order:
    order_id: int
    lines: tuple[OrderLine, ...]

    def line_for(self, sku: str) -> OrderLine:
        for line in self.lines:
            if line.sku == sku:
                return line
        raise KeyError(f"order {self.order_id} has no line for {sku}")

    @property
    def total(self) -> Decimal:
        return sum((line.total for line in self.lines), Decimal("0.00"))


def place_order(cart: Cart, order_id: int, percent_off: int = 0) -> Order:
    if not cart.items:
        raise ValueError("cart is empty")
    lines = tuple(
        OrderLine(sku, qty, line_total(price_of(sku), qty, percent_off))
        for sku, qty in sorted(cart.items.items())
    )
    return Order(order_id, lines)
