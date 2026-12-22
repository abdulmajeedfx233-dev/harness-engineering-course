"""All seven tests pass, and the fix is wrong. A check that states the PROMISE catches it."""
import os
import shutil

from examples._scratch import copy, run_text

workspace = copy()
os.makedirs(os.path.join(workspace, "checks"))          # not in tests/shop: that folder is the shop's own
shutil.copy(os.path.join("agent", "demo_checks", "test_refund_share.py"), os.path.join(workspace, "checks"))
path = os.path.join(workspace, "shop", "refunds.py")
original = open(path, encoding="utf-8", newline="").read()
F2 = "tests/shop/test_refunds.py::test_partial_refund_rounds_to_nearest_cent"
ARGS = ["-I", "-m", "pytest", "-q", "-p", "no:cacheprovider"]


def last(text):
    return [line for line in text.splitlines() if line.strip()][-1].split(" in ")[0]


def show(title):
    whole = run_text([*ARGS, "tests/shop"], workspace)
    own = run_text([*ARGS, F2], workspace)
    promise = run_text([*ARGS, "-rf", "checks/test_refund_share.py"], workspace)
    print(f"== {title}")
    print(f"   the shop's own tests:   {last(whole)}")
    print(f"   F2's own check:         {last(own)}")
    print(f"   the promise, every quantity: {last(promise)}")
    for line in promise.splitlines():
        if line.startswith("FAILED"):
            print("      " + line.split(" - ")[0].split("::")[-1])


show("before any fix (ROUND_DOWN)")
wrong = original.replace("ROUND_DOWN", "ROUND_UP")
open(path, "w", encoding="utf-8", newline="").write(wrong)
show("a wrong fix: ROUND_UP")
print("   the order paid 52.73 for 3 shirts. One back: 17.5766 -> 17.58 either way. Two back: 35.1533 ->")
print("   nearest cent 35.15, but rounding up gives 35.16: off by 0.0067, more than half a cent (0.005)")
true_fix = (original.replace("from decimal import ROUND_DOWN, Decimal", "from decimal import Decimal")
            .replace("from shop.pricing import CENT", "from shop.pricing import to_money")
            .replace("share.quantize(CENT, rounding=ROUND_DOWN)", "to_money(share)"))
open(path, "w", encoding="utf-8", newline="").write(true_fix)
show("the true fix: to_money")
