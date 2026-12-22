"""One controlled agent, every protection on, asked to audit every Python file here."""
import os

from agent import cli
from agent.control.control import Control
from agent.control.loopguard import Guard
from agent.control.policy import Limits, Meter
from agent.control.stop import render
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, ask
from agent.tools.precise import precise_tools
from examples._saved import scratch


JOB = "audit every Python file in this repository for rounding"
SKIP = {"runs", "__pycache__", ".git", ".pytest_cache"}


def python_files(root):
    """Every .py file under root: the shop first, then A to Z. No runs/, no caches."""
    found = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        found += [os.path.relpath(os.path.join(folder, n), root).replace(os.sep, "/")
                  for n in names if n.endswith(".py")]
    return sorted(found, key=lambda path: (not path.startswith("shop/"), path))


root = os.getcwd()
files = python_files(root)
size = sum(len(open(path, encoding="utf-8").read()) for path in files)
print(f"repository: {len(files)} Python files, {size:,} characters (read as UTF-8; no runs/, "
      "no __pycache__, no .git)")
window = cli.make_window(scratch())
windows = size / window.limit
print(f"window: {window.limit:,} characters (scale model): {windows:.1f} windows' worth")
print(f"job: {JOB}")
print("The stand-in was handed the list by our program: shop/ first, then A to Z.\n")
model = ScriptedToolModel([ask(f"call_{i}", "view_file", {"path": path})
                           for i, path in enumerate(files, 1)])
control = Control(Meter(Limits(tokens=100_000)), Guard([]), say=print)


def show(step, call, result):
    print(f"step {step}  view_file {call['args']['path']}")


result = run_agent(JOB, model, precise_tools(root), window=window, max_steps=len(files) + 1,
                   control=control, report=show)
print("\nrequest sizes (characters): " + ", ".join(f"{n:,}" for n in window.sizes()))
for event in window.events:
    what = (f"cleared {event['cleared']} old results" if event["kind"] == "clear"
            else "compacted the older history into one note")
    print(f"request {event['step']}: {what}, {event['before']:,} -> {event['after']:,}")
opened = len(model.calls)
print(f"\nended {result.stop}: {result.text}")
print(f"files opened: {opened}. files never opened: {len(files) - opened}. "
      f"{opened} + {len(files) - opened} = {len(files)}")
first = result.conv.messages[0]["content"].splitlines()
note = [line for line in first if line.startswith("Files viewed")]
print("the note the window left: " + (note[0] if note else "(no note yet)"))
asked = result.report.asked.split("\n")[0]
print("\nstop report (the `asked` line is cropped: after compaction it also holds the note):")
print(render(result.report._replace(asked=asked)))
