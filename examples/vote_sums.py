"""Counting votes, and the arithmetic of votes. The three answers are prepared."""
from agent.demo_workflows import ScriptedToolModel, answer
from agent.workflows.parallel import vote
from agent.workflows.step import ask_once


def asked_three_times(replies):
    model = ScriptedToolModel([answer(text) for text in replies])
    return [ask_once(model, "Ticket T-11: pick one label.") for _ in replies]


def majority(p):
    """All three right, plus exactly two right (the wrong one can be any of three)."""
    return p ** 3, 3 * p * p * (1 - p)


print("Prepared answers. A replayed list cannot be independent.")
print("This run shows the counting and nothing else.\n")
for replies in (["catalog", "orders", "orders"], ["catalog", "orders", "pricing"]):
    got = asked_three_times(replies)
    winner, count = vote(got, need=2)
    print(f"{got}: " + (f"{winner} wins, {count} of 3" if winner else "no majority: a person"))
print("\nIf each vote is right 8 times in 10, and the votes are independent:")
p = 0.8
every, two = majority(p)
print(f"  all three right:    {p} x {p} x {p} = {every:.3f}")
print(f"  exactly two right:  {p} x {p} x {1 - p:.1f} = {p * p * (1 - p):.3f}")
print(f"    the wrong one can be any of three: 3 x {p * p * (1 - p):.3f} = {two:.3f}")
print(f"  majority right:     {every:.3f} + {two:.3f} = {every + two:.3f}")
print("\neach vote right   one call   three independent votes")
for p in (0.8, 0.6, 0.4):
    every, two = majority(p)
    note = "   worse than asking once" if every + two < p else ""
    print(f"{p:>15.1f}   {p:>8.1f}   {every + two:>23.3f}{note}")
print("\nIf votes two and three only copy vote one, the chance stays 0.8,")
print("at three times the price.")
