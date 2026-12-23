"""Two correct helpers, one cent apart. --decided puts the decision in the brief."""
import sys

from agent.loop import run_agent
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.team.brief import Brief, brief_text
from agent.tools.precise import precise_tools
from agent.workflows.parallel import run_all
from examples._scratch_shop import fresh, pytest, python

RECEIPT = '''"""What the receipt shows for one unit of a line."""
from decimal import Decimal

from shop.orders import OrderLine
from shop.pricing import to_money


def unit_paid(line: OrderLine) -> Decimal:
    """What one unit really cost the customer, to the nearest cent."""
    return to_money(line.total / line.quantity)
'''
RECEIPT_TEST = '''from decimal import Decimal

from shop.cart import Cart
from shop.orders import place_order
from shop.receipt import unit_paid


def test_one_unit_to_the_nearest_cent():
    cart = Cart()
    cart.add("TEE-02", 3)  # 52.73 paid, 52.73 / 3 = 17.5766...
    order = place_order(cart, order_id=1042, percent_off=5)
    assert unit_paid(order.line_for("TEE-02")) == Decimal("17.58")
'''
JOINT = '''from shop.cart import Cart
from shop.orders import place_order
from shop.receipt import unit_paid
from shop.refunds import refund_amount


def test_the_receipt_and_the_refund_say_the_same():
    cart = Cart()
    cart.add("TEE-02", 2)  # 2 x 18.50 = 37.00, 15% off -> 31.45 paid
    order = place_order(cart, order_id=1061, percent_off=15)
    assert unit_paid(order.line_for("TEE-02")) == refund_amount(order, "TEE-02", 1)
'''
GOAL_A = "Add shop/receipt.py: what the receipt shows for one unit of a line, with a test."
GOAL_B = "Repair shop/refunds.py: the refund must be to the nearest cent."
DECIDED = "round money with shop.pricing.to_money"
REFUNDS = "shop/refunds.py"
NEAREST = "    return share.quantize(CENT, rounding=ROUND_DOWN)"


def edit(old, new):
    return {"path": REFUNDS, "old_text": old, "new_text": new}


def helper_a(call_id, messages):
    """Stand-in A: write the receipt with the shop's own to_money, and its test."""
    steps = [("create_file", {"path": "shop/receipt.py", "content": RECEIPT}),
             ("create_file", {"path": "tests/shop/test_receipt.py", "content": RECEIPT_TEST})]
    done = sum(1 for m in messages if m["role"] == "tool")
    return ask(call_id, *steps[done]) if done < len(steps) else answer("Done.")


def helper_b(call_id, messages):
    """Stand-in B: repair the refund. It uses to_money only if its brief DECIDED that."""
    brief = next(m["content"] for m in messages if m["role"] == "user")
    if "DECIDED" in brief:
        steps = [("replace_text", edit(NEAREST, "    return to_money(share)")),
                 ("replace_text", edit("from decimal import ROUND_DOWN, Decimal",
                                       "from decimal import Decimal")),
                 ("replace_text", edit("import CENT", "import to_money"))]
    else:
        steps = [("replace_text", edit("share.quantize(CENT, rounding=ROUND_DOWN)",
                                       "share.quantize(CENT)")),
                 ("replace_text", edit("import ROUND_DOWN, Decimal", "import Decimal"))]
    done = sum(1 for m in messages if m["role"] == "tool")
    if done == 0:
        return ask(call_id, "view_file", {"path": REFUNDS})
    return ask(call_id, *steps[done - 1]) if done <= len(steps) else answer("Done.")


def work(folder, brief, model):
    """One helper writes inside the scratch folder. Every change is approved."""
    run = run_agent(brief_text(brief, 8).replace("Change nothing.", "Make the change."),
                    RuleModel([], model), precise_tools(folder), max_steps=8,
                    approve=lambda call: True)
    return run.stop


def rarity(folder):
    """Try many price, quantity and discount cases on the two finished files."""
    code = (
        "from decimal import Decimal\n"
        "from shop.cart import Cart\nfrom shop.orders import place_order\n"
        "from shop.catalog import PRODUCTS\nfrom shop.receipt import unit_paid\n"
        "from shop.refunds import refund_amount\n"
        "total = differ = 0\n"
        "for sku in PRODUCTS:\n"
        "    for quantity in range(2, 7):\n"
        "        for percent in range(0, 55, 5):\n"
        "            cart = Cart(); cart.add(sku, quantity)\n"
        "            order = place_order(cart, 1, percent)\n"
        "            total += 1\n"
        "            line = order.line_for(sku)\n"
        "            differ += unit_paid(line) != refund_amount(order, sku, 1)\n"
        "print(total, differ)\n")
    return python(folder, code)


if __name__ == "__main__":
    decided = "--decided" in sys.argv
    a = Brief(GOAL_A, ["shop/pricing.py"])
    b = Brief(GOAL_B, [REFUNDS], DECIDED if decided else "")
    print("two helpers, two jobs, two different files (stand-ins), in a scratch copy"
          + (", with the decision in brief B" if decided else ""))
    only = fresh("a-alone")
    work(only, a, helper_a)
    print("A alone, its own test:   ", pytest(only, "tests/shop/test_receipt.py")[0])
    only = fresh("b-alone")
    work(only, b, helper_b)
    print("B alone, all shop tests: ", pytest(only)[0])
    both = fresh("decided" if decided else "apart")
    jobs = [lambda: work(both, a, helper_a), lambda: work(both, b, helper_b)]
    stops = run_all(jobs, workers=2)
    print("both helpers ended:      ", [d.value for d in stops])
    print("together, all shop tests:", pytest(both)[0])
    with open(both + "/tests/shop/test_same_cent.py", "w", encoding="utf-8") as f:
        f.write(JOINT)
    last, why = pytest(both)
    print("plus the joint test:     ", last)
    for line in why:
        print("   ", line)
    print("31.45 / 2 = 15.725 by hand: a half cent. Which way does each file send it?")
    print("cases tried and cases that differ (4 products x 5 quantities x 11 discounts):",
          rarity(both))
