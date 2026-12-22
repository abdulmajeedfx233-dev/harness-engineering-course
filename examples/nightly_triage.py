"""Twenty made-up support tickets, each handled by a full controlled agent run. How many paths did they take?"""
import os
import shutil
import time

from agent.control.control import Control
from agent.control.loopguard import Guard
from agent.control.policy import Limits, Meter
from agent.control.verify import Verifier
from agent.context.ledger import ledger, total
from agent.demo_control import triage_rules
from agent.loop import run_agent
from agent.memory import checkpoint
from agent.providers.scripted import ScriptedToolModel
from agent.tools.precise import precise_tools
from examples._scratch import copy

workspace = copy()
shutil.copytree(os.path.join("examples", "tickets"), os.path.join(workspace, "tickets"))
names = sorted(os.listdir(os.path.join(workspace, "tickets")))
baseline = checkpoint.test_state(workspace)          # triage never edits a file, so one count serves all twenty runs


class Counting:
    """Wraps the model to count calls and the characters sent."""

    def __init__(self, model):
        self.model, self.calls, self.sent = model, 0, 0

    def complete(self, messages, tools):
        self.calls += 1
        self.sent += total(ledger(messages, tools))
        return self.model.complete(messages, tools)


paths, totals, passes, began = set(), [0, 0, 0], 0, time.monotonic()
for name in names:
    text = open(os.path.join(workspace, "tickets", name), encoding="utf-8").read()
    registry = precise_tools(workspace)
    model = Counting(ScriptedToolModel(triage_rules(name, text)))
    control = Control(Meter(Limits(steps=10)), Guard([]), Verifier(workspace, None, tests=lambda ws: baseline),
                      say=lambda line: None)
    result = run_agent("Triage this ticket: " + name, model, registry, max_steps=10, control=control)
    tools = [c["name"] for m in result.conv.messages for c in m.get("tool_calls", [])]
    paths.add(tuple(tools))
    totals[0] += model.calls
    totals[1] += len(tools)
    totals[2] += model.sent
    passes += result.stop == "done" and result.report.last_check.startswith("pass")
    label = result.text.split(" (")[0]
    print(f"{name[:-4]}  {result.stop}  {model.calls} model calls, {len(tools)} tool calls  {label}")
print(f"\ntotals for {len(names)} runs: {totals[0]} model calls, {totals[1]} tool calls, {totals[2]:,} characters sent, "
      f"{time.monotonic() - began:.0f} seconds")
print(f"different tool paths taken: {len(paths)}")
print(f"runs that ended 'done' with a report whose last check passed: {passes} of {len(names)}")
