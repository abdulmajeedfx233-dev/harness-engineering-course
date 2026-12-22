"""Three patterns through the real loop with the guard on: round and round, edit-undo, and honest work."""
from agent.control.control import Control
from agent.control.loopguard import Guard
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import tool_call
from agent.tools.precise import precise_tools
from examples._scratch import copy

CATALOG = "shop/catalog.py"
LINE = '"""Products sold at example.com. Every name and price is made up."""'
labels = {}                                   # call id -> a few words, for the screen


def edit(n, old, new, label):
    labels[f"call_{n}"] = label
    return ask(f"call_{n}", "replace_text", {"path": CATALOG, "old_text": old, "new_text": new})


def view(n, path):
    return ask(f"call_{n}", "view_file", {"path": path})


def scenario(title, replies):
    workspace = copy()
    registry = precise_tools(workspace)
    registry.dispatch(tool_call("seen", "view_file", {"path": CATALOG}))     # it looked at the file before
    changing = [t.name for t in registry.tools.values() if t.needs_ok]
    control = Control(guard=Guard(changing), say=lambda line: print("          " + line))
    print(f"== {title}")

    def report(step, call, result):
        note = labels.get(call["id"]) or call["args"].get("path", "")
        print(f"step {step:<3} {call['name']:<13} {note}")

    result = run_agent("go", ScriptedToolModel(replies), registry, max_steps=len(replies), control=control,
                       approve=lambda call: True, report=report)
    print(f"-> {result.stop} after {result.steps} steps\n")


scenario("view A, view B, view A, view B ...",
         [view(n, "shop/cart.py" if n % 2 else "shop/pricing.py") for n in range(1, 9)])

round_and_round = []
for n in range(1, 13):
    kind = (n - 1) % 4
    if kind == 0:
        round_and_round.append(edit(n, LINE, LINE + " (edited)", "edit: add (edited)"))
    elif kind == 2:
        round_and_round.append(edit(n, LINE + " (edited)", LINE, "undo: take it out again"))
    else:
        round_and_round.append(view(n, CATALOG))
scenario("edit, look, undo, look, again and again", round_and_round)

tries = ["", " (try 1)", " (try 2)", " (try 3)", " (try 4)"]
honest = []
for i in range(4):
    honest.append(edit(2 * i + 1, LINE + tries[i], LINE + tries[i + 1], f"edit: a NEW edit, try {i + 1}"))
    honest.append(view(2 * i + 2, CATALOG))
scenario("edit, look, a NEW edit, look: left alone", honest + [answer("Finished.")])
