"""Scripts for the stand-in model in the Level 3 demos. They use the precise tools.

The model is an actor here too: every line below was prepared, slips included.
"""
from agent.providers.scripted import answer, ask

ORDERS, REFUNDS = "shop/orders.py", "shop/refunds.py"

HELP_LINE = '        """The line for one product. KeyError if the order has none."""'

# The line as the model "remembers" it. The real line also has type notes.
FROM_MEMORY = "    def line_for(self, sku):"
REAL_LINE = "    def line_for(self, sku: str) -> OrderLine:"

# The same job that broke the shop in Level 2, and a slip on the way.
DOCSTRING_EDIT = [
    ask("call_1", "search_text", {"text": "def line_for"}),
    ask("call_2", "view_file", {"path": ORDERS}),
    ask("call_3", "replace_text", {"path": ORDERS, "old_text": FROM_MEMORY,
                                   "new_text": FROM_MEMORY + "\n" + HELP_LINE}),
    ask("call_4", "replace_text", {"path": ORDERS, "old_text": REAL_LINE,
                                   "new_text": REAL_LINE + "\n" + HELP_LINE}),
    ask("call_5", "run_tests", {}),
    answer("Added the help text to Order.line_for. All 6 shop tests pass."),
]

OLD_IMPORTS = """from decimal import ROUND_DOWN, Decimal

from shop.orders import Order
from shop.pricing import CENT"""

NEW_IMPORTS = """from decimal import Decimal

from shop.orders import Order
from shop.pricing import to_money"""

# The refund bug from Levels 1 and 2, fixed with two small edits.
REFUND_EDIT = [
    ask("call_1", "run_tests", {}, "First, let me see what fails."),
    ask("call_2", "view_file", {"path": REFUNDS}),
    ask("call_3", "replace_text", {
        "path": REFUNDS,
        "old_text": "    return share.quantize(CENT, rounding=ROUND_DOWN)",
        "new_text": "    return to_money(share)"}),
    ask("call_4", "replace_text", {"path": REFUNDS, "old_text": OLD_IMPORTS,
                                   "new_text": NEW_IMPORTS}),
    ask("call_5", "run_tests", {}),
    answer("Fixed: refund_amount now rounds to the nearest cent. All 6 shop tests pass."),
]


def add_help(path, first_line, help_text):
    """One edit: the same first line, with its help text under it."""
    indent = " " * (len(first_line) - len(first_line.lstrip()) + 4)
    return {"path": path, "old_text": first_line,
            "new_text": f'{first_line}\n{indent}"""{help_text}"""'}


# A longer job: every shop function gets help text. Level 4 starts from this run.
HELP_EVERYWHERE = [
    ask("call_1", "run_tests", {}, "First, let me see where we stand."),
    ask("call_2", "search_text", {"text": "def ", "folder": "shop"}),
    ask("call_3", "view_file", {"path": "shop/cart.py"}),
    ask("call_4", "replace_text", add_help(
        "shop/cart.py", "    def add(self, sku: str, quantity: int = 1) -> None:",
        "Put some of one product in the cart.")),
    ask("call_5", "replace_text", add_help(
        "shop/cart.py", "    def subtotal(self) -> Decimal:",
        "What the cart costs before any discount.")),
    ask("call_6", "view_file", {"path": "shop/catalog.py"}),
    ask("call_7", "view_file", {"path": ORDERS}),
    ask("call_8", "replace_text", add_help(
        ORDERS, REAL_LINE, "The line for one product. KeyError if the order has none.")),
    ask("call_9", "replace_text", add_help(
        ORDERS, "    def total(self) -> Decimal:", "What the customer paid for the whole order.")),
    ask("call_10", "replace_text", add_help(
        ORDERS, "def place_order(cart: Cart, order_id: int, percent_off: int = 0) -> Order:",
        "Turn a cart into an order, with an optional discount.")),
    ask("call_11", "view_file", {"path": "shop/pricing.py"}),
    ask("call_12", "view_file", {"path": REFUNDS}),
    ask("call_13", "run_tests", {}),
    ask("call_14", "view_file", {"path": ORDERS}, "One last look at the longest file."),
    answer("Every function in shop/ has help text now."),
]


# Level 4 cliffhanger: a new run, with nothing from yesterday in its window. One prepared reply.
WHAT_WERE_WE_DOING = [
    answer("I can't tell. This is the first message I can see."),
]
