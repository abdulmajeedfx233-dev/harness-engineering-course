"""The easy job of Video 5 (one help text), with and without a plan: same diff, same tests, more steps."""
import json
import os

from agent import cli
from agent.control.plan import Plan, plan_tool
from agent.context.ledger import ledger, total
from agent.memory import checkpoint, runner
from agent.memory.session import read_events
from agent.memory.tools import parse_parts
from agent.tools.precise import precise_tools
from examples._scratch import copy


def request_chars(path, with_plan):
    """Characters sent in all: every request, tool definitions included, from the session log."""
    ws = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(path))))
    registry, _ = runner.setup_tools(ws, precise_tools, parse_parts("log"), "x")
    if with_plan:
        registry.add(plan_tool(Plan()))
    messages, sent = [], 0
    for event in read_events(path)[0]:
        if event["kind"] == "start":
            system = {"role": "system", "content": event["system"]}
            messages = [{"role": "user", "content": event["task"]}]
        elif event["kind"] == "reply":
            sent += total(ledger([system] + messages, registry.definitions()))
            messages.append({"role": "assistant", "content": event["text"], "tool_calls": event["tool_calls"]})
        elif event["kind"] == "tool_result":
            messages.append(event["result"])
        elif event["kind"] == "harness_message":
            messages.append({"role": "user", "content": event["text"]})
    return sent


rows = []
for title, script, extra in (("without a plan", "help-one", []), ("with a plan", "help-one-plan", ["--control", "plan"])):
    ws = copy()
    lines = []
    cli.main(["run", "Add help text to line_for.", "--script", script, "--memory", "log", "--session", "s6", *extra,
              "--workspace", ws], input_fn=lambda prompt="": "y", print_fn=lines.append)
    events = read_events(os.path.join(ws, ".agent", "sessions", "s6.jsonl"))[0]
    steps = sum(1 for e in events if e["kind"] == "reply")
    orders = open(os.path.join(ws, "shop", "orders.py"), encoding="utf-8").read()
    final = checkpoint.test_state(ws)[0]                 # the shop's tests, run for real at the end
    rows.append((title, steps, request_chars(os.path.join(ws, ".agent", "sessions", "s6.jsonl"), bool(extra)), orders, final))
print(f"{'':<16}{'steps':>6}{'characters sent':>18}")
for title, steps, sent, _, _ in rows:
    print(f"{title:<16}{steps:>6}{sent:>18,}")
print("\nthe same change to shop/orders.py:", rows[0][3] == rows[1][3])
print(f"tests at the end: {rows[0][4]} and {rows[1][4]}")
print(f"the plan cost {rows[1][1] - rows[0][1]} more steps and {rows[1][2] - rows[0][2]:,} more characters,")
print("and brought nothing a three-step job needed. Plan when 3 or more steps depend on each other, or one cannot be undone.")
