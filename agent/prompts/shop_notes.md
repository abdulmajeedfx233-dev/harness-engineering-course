# example-shop notes

Where things are (every path below exists):
- `shop/catalog.py`: products and `price_of`
- `shop/cart.py`: `Cart.add`, `Cart.subtotal`
- `shop/pricing.py`: money rounding, `to_money`, `line_total`
- `shop/orders.py`: `Order`, `place_order`
- `shop/refunds.py`: `refund_amount`
- `tests/shop/`: the shop's tests; run them with run_tests

House rules:
- Money is Decimal, rounded to the nearest cent with `to_money`.
- Do not edit `tests/shop/` unless the task says so.
- One failing refund test is known and not part of unrelated jobs.
