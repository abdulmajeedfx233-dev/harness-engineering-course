"""Compaction: fold the older history into one handover note, and check the pins."""
from agent.context.checks import pins_missing
from agent.context.compact import careless_compact, compact
from agent.context.ledger import size
from examples._run4 import TASK, run_job

run = run_job(max_steps=12)               # the first twelve steps; the last test run (step 1) is in the older part
print("this note comes from the first 12 steps of the job, run by the Video 3 harness")
history = run["result"].conv.messages
before = sum(size(m) for m in history)
new = compact(history, keep_tail=6)
print("the note (written by code, not by a model):")
print(new[0]["content"])
print(f"\nbefore: {len(history)} messages, {before:,} characters")
print(f"after:  {len(new)} messages, {sum(size(m) for m in new):,} characters")
print(f"the kept tail starts with an {new[1]['role']} message, so no result lost its call")
pins = [TASK, "test_partial_refund_rounds_to_nearest_cent"]
print("\npinned check on the note:", pins_missing(new, pins) or "both pins survive")
careless = careless_compact(history, keep_tail=6)
print("the careless version keeps only the first line of each result:")
print("  its note holds:", [line for line in careless[0]["content"].splitlines()[2:] if "passed" in line][:1])
print("  pinned check on it, missing:", pins_missing(careless, pins))
