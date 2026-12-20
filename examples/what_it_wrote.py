"""How much did the model have to write for each job? Less text, fewer chances to slip."""
import json

from agent.demo import ORDERS_DOCSTRING, REFUND_FIX
from agent.demo_edit import DOCSTRING_EDIT, REFUND_EDIT


def size(script):
    """All the inputs the model wrote in its tool calls, as characters of JSON."""
    total = 0
    for reply in script:
        for call in reply.tool_calls:
            total += len(json.dumps(call["args"]))
    return total


jobs = [("one line of help text", ORDERS_DOCSTRING, DOCSTRING_EDIT),
        ("the refund fix", REFUND_FIX, REFUND_EDIT)]
for job, old, new in jobs:
    print(job)
    print("   whole file :", size(old), "characters written, in", len(old), "steps")
    print("   small edits:", size(new), "characters written, in", len(new), "steps")
