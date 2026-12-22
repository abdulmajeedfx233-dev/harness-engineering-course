"""A stronger check for F2: state the promise, not one example. Copied only into the arc 9 workspace.

The promise: for EVERY quantity, the refund is within half a cent of the exact share of what was paid.
It must NOT live in tests/shop: that would change "1 failed, 6 passed" in every earlier video.
"""
from decimal import Decimal

import pytest

from shop.cart import Cart
from shop.orders import place_order
from shop.refunds import refund_amount

HALF_CENT = Decimal("0.005")


def make_order_1042():
    cart = Cart()
    cart.add("TEE-02", 3)  # 3 x 18.50 = 55.50, 5% off -> 52.73 paid
    return place_order(cart, order_id=1042, percent_off=5)


@pytest.mark.parametrize("quantity", [1, 2, 3])
def test_refund_is_within_half_a_cent_of_the_exact_share(quantity):
    order = make_order_1042()
    exact = order.line_for("TEE-02").total * quantity / 3
    refund = refund_amount(order, "TEE-02", quantity)
    assert abs(refund - exact) <= HALF_CENT
