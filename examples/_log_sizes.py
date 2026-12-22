"""Shared by three examples: how big was each request in a saved session log?"""
import os

from agent.context.ledger import ledger, total
from agent.control.plan import Plan, plan_tool
from agent.control.stop import ask_person_tool
from agent.memory import runner
from agent.memory.session import read_events
from agent.memory.tools import parse_parts
from agent.tools.precise import precise_tools


def definitions_for(workspace, memory="all", control=()):
    """The tool definitions a run sent: the Level 3 tools, the memory tools, and the Level 6 tools that were on."""
    registry, _ = runner.setup_tools(workspace, precise_tools, parse_parts(memory), "sizes")
    if "plan" in control:
        registry.add(plan_tool(Plan()))
    if "ask" in control:
        registry.add(ask_person_tool())
    return registry.definitions()


def request_sizes(path):
    """One row per model call: (step, characters in the request, characters added since the one before)."""
    workspace = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(path))))
    events, _ = read_events(path)
    start = events[0]
    definitions = definitions_for(workspace, ",".join(start.get("memory", ["log"])), start.get("control", ()))
    messages, rows, last = [], [], 0
    for event in events:
        if event["kind"] == "start":
            system = {"role": "system", "content": event["system"]}
            messages = [{"role": "user", "content": event["task"]}]
        elif event["kind"] == "reply":
            whole = total(ledger([system] + messages, definitions))
            rows.append((event["step"], whole, whole - last if rows else 0))
            last = whole
            messages.append({"role": "assistant", "content": event["text"], "tool_calls": event["tool_calls"]})
        elif event["kind"] == "tool_result":
            messages.append(event["result"])
        elif event["kind"] == "harness_message":
            messages.append({"role": "user", "content": event["text"]})
    return rows
