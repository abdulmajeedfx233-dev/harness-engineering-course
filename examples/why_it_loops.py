"""Why does it loop? Per step: the request size, what was added, and whether it was new to the model."""
import json
import sys

from examples._log_sizes import request_sizes
from agent.memory.session import read_events

path = sys.argv[1]
events, _ = read_events(path)
results = {}
for event in events:
    if event["kind"] == "tool_result":
        results[event["result"]["tool_call_id"]] = event["result"]["content"]
seen = set()
print("step  request   added  call -> result                       new to the model?")
rows = request_sizes(path)
replies = [e for e in events if e["kind"] == "reply"]
for (step, whole, added), reply in zip(rows, replies):
    for call in reply["tool_calls"]:
        key = (call["name"], json.dumps(call["args"], sort_keys=True), results.get(call["id"]))
        new = "yes" if key not in seen else "no"
        seen.add(key)
        print(f"{step:>4} {whole:>8,} {added:>7,}  {call['name']} -> {(results.get(call['id'], '').splitlines() or [''])[0]!r:<28} {new}")
    if not reply["tool_calls"]:
        print(f"{step:>4} {whole:>8,} {added:>7,}  (the final answer)")
sent = sum(whole for _, whole, _ in rows)
print(f"\n{len(rows)} requests sent {sent:,} characters in all.")
steps = [whole for _, whole, _ in rows]
print(f"sanity check: {steps[0]:,} + {len(rows) - 1} x {steps[1] - steps[0]} = {steps[0] + (len(rows) - 1) * (steps[1] - steps[0]):,}; the last request is {steps[-1]:,}")
