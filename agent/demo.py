"""Scripts for the scripted model in the Level 2 demos. Each reply plays the model.

Ids look like call_1 because WE wrote them; a real provider makes its own ids.
"""
from agent.providers.scripted import answer, ask

# The whole new refunds.py that the scripted model sends to write_file.
# The fix is two lines; the rest of the file came back different too.
NEW_REFUNDS = '''"""Refunds for returned items."""
from decimal import Decimal

from shop.orders import Order
from shop.pricing import to_money


def refund_amount(order: Order, sku: str, quantity: int) -> Decimal:
    line = order.line_for(sku)
    if quantity < 1 or quantity > line.quantity:
        raise ValueError(f"can refund 1 to {line.quantity} units of {sku}")
    share = line.total * quantity / line.quantity
    return to_money(share)
'''

REFUND_FIX = [
    ask("call_1", "run_tests", {}, "First, let me see what fails."),
    ask("call_2", "read_file", {"path": "shop/refunds.py"}),
    ask("call_3", "write_file", {"path": "shop/refunds.py", "content": NEW_REFUNDS},
        "It rounds down. I'll round to the nearest cent with to_money."),
    ask("call_4", "run_tests", {}),
    answer("Fixed: refund_amount now rounds to the nearest cent. All 6 shop tests pass."),
]

# The cliffhanger: asked for one docstring, the whole-file write drops a property.
NEW_ORDERS = '''"""Orders: what was bought and what was actually paid per line."""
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
        """The line for one product. KeyError if the order has none."""
        for line in self.lines:
            if line.sku == sku:
                return line
        raise KeyError(f"order {self.order_id} has no line for {sku}")


def place_order(cart: Cart, order_id: int, percent_off: int = 0) -> Order:
    if not cart.items:
        raise ValueError("cart is empty")
    lines = tuple(
        OrderLine(sku, qty, line_total(price_of(sku), qty, percent_off))
        for sku, qty in sorted(cart.items.items())
    )
    return Order(order_id, lines)
'''

ORDERS_DOCSTRING = [
    ask("call_1", "read_file", {"path": "shop/orders.py"}),
    ask("call_2", "write_file", {"path": "shop/orders.py", "content": NEW_ORDERS},
        "Adding a docstring to line_for."),
    ask("call_3", "run_tests", {}),
    answer("Added the docstring to Order.line_for. All 6 shop tests pass."),
]
