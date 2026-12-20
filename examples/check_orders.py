"""Refund one tee from many orders, and count how often the customer loses a cent."""
import sys

sys.path.insert(0, ".")

from shop.cart import Cart                  # noqa: E402  (after the path is set)
from shop.orders import place_order         # noqa: E402
from shop.pricing import to_money           # noqa: E402
from shop.refunds import refund_amount      # noqa: E402

short = 0
for percent_off in range(0, 100):
    cart = Cart()
    cart.add("TEE-02", 3)
    order = place_order(cart, order_id=1000 + percent_off, percent_off=percent_off)
    paid_back = refund_amount(order, "TEE-02", 1)
    fair = to_money(order.total / 3)
    short += paid_back != fair
    print("order", order.order_id, "refund", paid_back, "fair", fair)
print(short, "of 100 customers got a cent too little")
