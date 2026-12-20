"""A longer job with good tools. How much do we send with each request?"""
import json
import tempfile

from agent.cli import copy_project
from agent.demo_edit import HELP_EVERYWHERE
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel
from agent.tools.precise import precise_tools



def size(message):
    """The text of one message, plus the inputs of any tool calls in it."""
    total = len(message["content"])
    for call in message.get("tool_calls", []):
        total += len(json.dumps(call["args"]))
    return total


model = ScriptedToolModel(HELP_EVERYWHERE)
tools = precise_tools(copy_project(tempfile.mkdtemp()))
result = run_agent("Add help text to every function in shop/.", model, tools,
                   max_steps=20, approve=lambda call: True)

total = 0
for number, messages in enumerate(model.calls, start=1):
    sent = sum(size(message) for message in messages)
    total += sent
    if number in (1, 5, 10, 15):
        print(f"request {number:2}: {sent:6,} characters")
results = sum(size(m) for m in model.calls[-1] if m["role"] == "tool")
print(f"all {len(model.calls)} requests together: {total:,} characters")
print(f"in the last request, {results * 100 // sent} of every 100 characters were old tool results")
print(result.stop, "after", result.steps, "steps")
