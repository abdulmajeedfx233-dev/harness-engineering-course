"""Print a receipt with the shop code found in one folder (default: this project)."""
import sys

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else ".")

from shop.cart import Cart            # noqa: E402  (after the path is set)
from shop.orders import place_order   # noqa: E402

cart = Cart()
cart.add("TEE-02", 2)
order = place_order(cart, order_id=1042)
for line in order.lines:
    print(line.quantity, "x", line.sku, line.total)
print("total", order.total)
