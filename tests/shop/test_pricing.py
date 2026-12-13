from decimal import Decimal

from shop.cart import Cart
from shop.pricing import line_total, to_money


def test_line_total_applies_discount():
    assert line_total(Decimal("18.50"), 3, percent_off=5) == Decimal("52.73")


def test_half_cent_rounds_up():
    assert to_money(Decimal("0.125")) == Decimal("0.13")


def test_cart_subtotal():
    cart = Cart()
    cart.add("MUG-01", 2)
    cart.add("PIN-03")
    assert cart.subtotal() == Decimal("28.00")
