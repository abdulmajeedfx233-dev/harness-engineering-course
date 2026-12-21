---
name: write-a-shop-test
description: Write a new test for the shop. Use it when the task asks for a test, or when a feature needs one that does not exist yet.
---
# Write a test for the shop

1. Look at how the tests are written: `view_file tests/shop/test_pricing.py`. Tests are plain functions called `test_...`, with a plain `assert`.
2. Put a new test in `tests/shop/test_<module>.py`, where `<module>` is the shop module it checks: `test_cart.py` for `shop/cart.py`.
3. Money is `Decimal`, written from a string: `Decimal("0.00")`. Never a float, and never compare money with `==` against a float.
4. Import only what the test uses, for example `from decimal import Decimal` and `from shop.cart import Cart`.
5. Make the test small: one thing, one `assert`, and a name that says what must be true, such as `test_empty_cart_costs_nothing`.
6. Make the file with `create_file`. It never replaces a file that exists; to add to an existing test file use `replace_text`.
7. Run `run_tests`. A new test that passes first time is fine when the code already does the right thing. Say so.

A feature in `features.json` points at one test by its path and name, so use exactly the name the feature expects.
