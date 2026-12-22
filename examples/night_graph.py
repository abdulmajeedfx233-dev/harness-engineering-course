"""The night as a graph: label, file, any left? The state is saved after every node."""
import argparse
import os
import shutil
import sys

from agent.demo_workflows import Counting, stand_in
from agent.workflows.graph import END, Graph
from agent.workflows.triage import triage
from examples._saved import tickets

FOLDER = os.path.join("runs", "v07-night")
parser = argparse.ArgumentParser()
parser.add_argument("--fresh", action="store_true", help="forget the save file and start over")
parser.add_argument("--crash-at", help="demo switch: end the process inside label for it")
args = parser.parse_args()
if args.fresh:
    shutil.rmtree(FOLDER, ignore_errors=True)
os.makedirs(os.path.join(FOLDER, "filed"), exist_ok=True)
log = os.path.join(FOLDER, "calls.log")           # every paid call, written down at once
texts, model = tickets(), Counting(stand_in(), log=log)


def label(state):
    name = state["pile"][0]
    picked = triage(texts[name], model)
    if name == args.crash_at:
        print(f"--crash-at {name}: call {model.calls} is paid for.")
        print("Ending the process now, before the save (exit code 3).")
        sys.stdout.flush()
        os._exit(3)
    return {"picked": picked}


def file(state):
    name = state["pile"][0]
    target = os.path.join(FOLDER, "filed", name + ".txt")      # named after the ticket:
    with open(target, "w", encoding="utf-8", newline="\n") as f:    # twice is the same as once
        f.write(state["picked"] + "\n")
    print(f"filed {name}: {state['picked']}")
    return {"pile": state["pile"][1:], "filed": state["filed"] + 1, "picked": ""}


edges = {"label": "file", "file": lambda state: "label" if state["pile"] else END}
saved_in = os.path.join(FOLDER, "state.json")
graph = Graph({"label": label, "file": file}, edges, "label", saved_in)
paid = len(open(log).readlines()) if os.path.exists(log) else 0
saved = graph.load()
if saved and saved[1] != END:
    left, filed = saved[0]["pile"][0], saved[0]["filed"]
    print(f"Carrying on at {saved[1]}, {left} ({filed} filed so far).")
state = graph.run({"pile": list(texts), "filed": 0, "picked": ""})
print(f"\nthis run: {model.calls} model calls. {state['filed']} tickets filed.")
if paid:
    n, in_all = state["filed"], paid + model.calls
    print(f"In all: {paid} + {model.calls} = {in_all} calls for {n} tickets.")
    print(f"Starting over would have cost {paid} + {n} = {paid + n}. Perfect luck: {n}.")
