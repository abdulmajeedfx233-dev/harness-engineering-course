"""What breaks the cache: three edits to request 15, and the test our harness passes."""
import json

from agent.context.prefix import layout, shared_start
from agent.demo_edit import HELP_EVERYWHERE
from examples._run4 import run_job
from agent.cli import read_prompt

system = read_prompt("system.md")
run = run_job(system=system)
window = run["window"]
tools = window.tools
before, now = window.requests[-2], window.requests[-1]
base = layout(before, tools)
print(f"request 14 is {len(base):,} characters; request 15 is {len(layout(now, tools)):,}.")


def show(label, request, defs):
    text = layout(request, defs)
    print(f"{label:<42} shared start {shared_start(base, text):6,} of {len(text):,}")


show("as sent (nothing changed)", now, tools)
stamped = [dict(m) for m in now]
stamped[0]["content"] = "Current time: 14:03:07\n" + stamped[0]["content"]
show("a time at the top of the system prompt", stamped, tools)
show("the tools in a different order", now, list(reversed(tools)))
edited = [dict(m) for m in now]
edited[3]["content"] = edited[3]["content"] + " (edited)"
show("an old message edited (message 3)", edited, tools)

layouts = [layout(q, tools) for q in window.requests]
ok = all(layouts[i + 1].startswith(layouts[i]) for i in range(len(layouts) - 1))
print(f"our harness: request n is an exact start of request n+1 for all {len(layouts)} requests: {ok}")
