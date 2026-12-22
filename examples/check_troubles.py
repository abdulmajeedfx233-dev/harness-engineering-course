"""Three troubles with the check: it cannot run, it hangs, it was edited. Usage: check_troubles broken|slow|edited"""
import os
import sys

from agent.control.verify import Verifier, run_node
from agent.memory import tasks
from examples._scratch import copy, run_text

which = sys.argv[1]
workspace = copy()
feature = next(f for f in tasks.load(workspace) if f["id"] == "F2")
ARGS = ["-I", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
refunds = os.path.join(workspace, "shop", "refunds.py")
test_file = os.path.join(workspace, "tests", "shop", "test_refunds.py")
print(f"F2's check: {feature['check']}")


def rewrite(path, old, new):
    text = open(path, encoding="utf-8", newline="").read()
    assert old in text
    open(path, "w", encoding="utf-8", newline="").write(text.replace(old, new))


if which == "broken":
    rewrite(os.path.join(workspace, "shop", "pricing.py"), "    return amount.quantize(CENT, rounding=ROUND_HALF_UP)",
            "    return amount.quantize(CENT, rounding=ROUND_HALF_UP")
    code, output = run_node(workspace, feature["check"], 60)
    print(f"the check, run now: exit code {code}")
    print("  " + (output.strip().splitlines() or ["no output"])[-1])
    move = Verifier(workspace, feature).start()
    print(f"at the start: {move.reason if move else 'ok'}: {move.text if move else ''}")
    print("no work is started on a goal nobody can judge, and no model call is made.")
elif which == "slow":
    verifier = Verifier(workspace, feature)
    print("at the start:", verifier.start() or "the check runs, and fails (F2 is not fixed yet)")
    print(f"the limit for one run of the check: {verifier.limit:g} seconds (ten times the first run, never under 30)")
    verifier.limit = 2                                            # a short limit, only so the demo ends soon
    rewrite(refunds, "    line = order.line_for(sku)", "    while True:\n        pass\n    line = order.line_for(sku)")
    print("the agent's 'fix' makes refund_amount loop for ever. It says done.")
    move = verifier.on_done("Done. Partial refunds now round to the nearest cent.")
    print(f"the check is tried twice, {verifier.limit:g} seconds each: {move.reason}: {move.text}")
elif which == "edited":
    verifier = Verifier(workspace, feature)
    print("at the start:", verifier.start() or "the check runs, and fails (F2 is not fixed yet)")
    rewrite(test_file, 'Decimal("17.58")', 'Decimal("17.57")')
    print("the agent edits the TEST: the expected value 17.58 becomes 17.57. The code is untouched.")
    print("the tests now say: " + [l for l in run_text([*ARGS, "tests/shop"], workspace).splitlines() if l.strip()][-1].split(" in ")[0])
    move = verifier.on_done("Done.")
    print(f"the verifier: {move.reason}: {move.text}")
