"""A shopping cart: SKU -> quantity."""
from dataclasses import dataclass, field
from decimal import Decimal

from shop.catalog import price_of
from shop.pricing import line_total


@dataclass
class Cart:
    items: dict[str, int] = field(default_factory=dict)

    def add(self, sku: str, quantity: int = 1) -> None:
        price_of(sku)  # unknown products raise KeyError
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        self.items[sku] = self.items.get(sku, 0) + quantity

    def subtotal(self) -> Decimal:
        return sum(
            (line_total(price_of(sku), qty) for sku, qty in self.items.items()),
            Decimal("0.00"),
        )
