"""Orchestrator-workers: the same program on three shop files. The model names the pieces."""
import os

from agent.demo_workflows import JOIN, NOTE, PIECES, Counting, stand_in
from agent.workflows.split import split_and_run
from agent.workflows.step import ask_once

ALLOWED = sorted(name[:-3] for name in os.listdir("shop") if name.endswith(".py")
                 and name != "__init__.py")
model = Counting(stand_in())


def read(name):
    return f"shop/{name}.py:\n" + open(f"shop/{name}.py", encoding="utf-8").read()


def work(piece):
    return ask_once(model, NOTE + "File " + read(piece))


def join(notes):
    return ask_once(model, JOIN + "\n".join(notes))


print("Question: Which other files must we read to judge the money in this one?")
print(f"Allowed pieces: {', '.join(ALLOWED)}. At most four.")
print("Prepared stand-in: it reads the import lines at the top of the file.\n")
for name in ("refunds", "orders", "pricing"):
    before = model.calls
    result = split_and_run(model, PIECES + "File " + read(name), ALLOWED, work, join)
    print(f"shop/{name}.py: {len(result.pieces)} pieces {result.pieces}, "
          f"{model.calls - before} model calls")
    print("  joined: " + (result.text or "(nothing to join)"))
