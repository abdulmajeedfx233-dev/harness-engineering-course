"""Just in time: paste every file into the window, or fetch what the step needs."""
import os
import tempfile

from agent.cli import copy_project
from agent.context.checks import stale_copies
from examples._run4 import run_job

work = copy_project(tempfile.mkdtemp())
pasted = {}
for folder in ("shop", "tests/shop"):
    for name in sorted(os.listdir(os.path.join(work, folder))):
        if name.endswith(".py"):
            with open(os.path.join(work, folder, name), encoding="utf-8") as f:
                pasted[folder + "/" + name] = f.read()
extra = sum(len(t) for t in pasted.values())
run = run_job(workspace=work)
from agent.context.ledger import definitions_size
sizes = [s - definitions_size(run["window"].tools) for s in run["sizes"]]   # the history only, as in Video 3
print(f"fetch on demand (the Video 3 run): all {len(sizes)} requests together {sum(sizes):,} characters")
print(f"stuff every file in first: {extra:,} more characters on each of {len(sizes)} requests"
      f" = {extra * len(sizes):,} more, {sum(sizes) + extra * len(sizes):,} in total")
print("files the fetching run actually viewed:",
      ", ".join(sorted({c["args"]["path"] for m in run["result"].conv.messages
                        for c in m.get("tool_calls", []) if c["name"] == "view_file"})))
print("pasted copies that are stale after the run:", ", ".join(stale_copies(pasted, work)))
