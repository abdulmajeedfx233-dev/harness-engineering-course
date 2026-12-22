"""What does a loop cost? The long way, the shortcut, and 10, 100 and 1,000 steps."""
import sys

from examples._log_sizes import request_sizes

PATH = sys.argv[1] if len(sys.argv) > 1 else "runs/v05/.agent/sessions/s5.jsonl"
PRICE_IN = 1.00      # dollars per million tokens: the invented price from Video 1, not a real one
rows = request_sizes(PATH)
sizes = [whole for _, whole, _ in rows[:10]]
first, grow = sizes[0], sizes[1] - sizes[0]
print(f"the first request is {first:,} characters; every step adds {grow}")
print("long way: " + " + ".join(f"{s:,}" for s in sizes[:3]) + " + ... + " + f"{sizes[-1]:,} = {sum(sizes):,}")
print(f"shortcut: ({sizes[0]:,} + {sizes[-1]:,}) / 2 x {len(sizes)} = {(sizes[0] + sizes[-1]) / 2 * len(sizes):,.0f}")
print("\nsteps   characters sent   tokens (divide by 3)   dollars at $1 per million (invented)")
for steps in (10, 100, 1000):
    last = first + grow * (steps - 1)
    sent = (first + last) * steps // 2
    tokens = sent / 3
    print(f"{steps:>5} {sent:>17,} {tokens:>16,.0f} {tokens * PRICE_IN / 1_000_000:>16.2f}")
print(f"\n1,000 steps instead of 10 (100 times the steps) cost {((first + first + grow * 999) * 1000 // 2) / sum(sizes):,.0f} times the characters")
