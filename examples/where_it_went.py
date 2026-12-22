"""Where did the characters go? One agent run on T-01, then the saved night of twenty."""
import os
import shutil
import sys

from agent.context.ledger import definitions_size, ledger, total
from agent.demo_control import triage_rules
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel
from agent.tools.precise import precise_tools
from examples._saved import saved_run, tickets, scratch



class Watching:
    """Wraps the model and writes down every request: its size and the tool list in it."""

    def __init__(self, model):
        self.model, self.sizes = model, []

    def complete(self, messages, tools):
        self.sizes.append((total(ledger(messages, tools)), definitions_size(tools)))
        return self.model.complete(messages, tools)


workspace = scratch()
shutil.copytree(os.path.join("examples", "tickets"), os.path.join(workspace, "tickets"))
model = Watching(ScriptedToolModel(triage_rules("T-01.txt", tickets()["T-01"])))
run_agent("Triage this ticket: T-01.txt", model, precise_tools(workspace), max_steps=10)
print("T-01, one agent run: six requests, one at a time")
print("request  characters  of them the tool list")
for number, (size, listed) in enumerate(model.sizes, 1):
    print(f"{number:>7}  {size:>10,}  {listed:>10,}  ({listed / size:.0%})")
_, night = saved_run(sys.argv[1] if len(sys.argv) > 1 else None)
listed = model.sizes[0][1]
rest = night["chars"] - listed * night["calls"]
print(f"\nThe whole night (saved run, 22 December): {night['calls']} requests, "
      f"{night['chars']:,} characters")
print(f"the tool list, sent {night['calls']} times: {listed:,} x {night['calls']} = "
      f"{listed * night['calls']:,} ({listed * night['calls'] / night['chars']:.0%} of it)")
print(f"everything else: {rest:,}.  Check: {listed * night['calls']:,} + {rest:,} = "
      f"{listed * night['calls'] + rest:,}")
