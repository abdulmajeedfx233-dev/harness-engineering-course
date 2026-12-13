from decimal import Decimal

import pytest

from shop.cart import Cart
from shop.orders import place_order
from shop.refunds import refund_amount


def make_order_1042():
    cart = Cart()
    cart.add("TEE-02", 3)  # 3 x 18.50 = 55.50, 5% off -> 52.73 paid
    return place_order(cart, order_id=1042, percent_off=5)


def test_full_line_refund_is_what_was_paid():
    order = make_order_1042()
    assert refund_amount(order, "TEE-02", 3) == Decimal("52.73")


def test_partial_refund_rounds_to_nearest_cent():
    order = make_order_1042()
    # 52.73 / 3 = 17.5766... -> 17.58 to the nearest cent
    assert refund_amount(order, "TEE-02", 1) == Decimal("17.58")


def test_cannot_refund_more_than_bought():
    order = make_order_1042()
    with pytest.raises(ValueError):
        refund_amount(order, "TEE-02", 4)
