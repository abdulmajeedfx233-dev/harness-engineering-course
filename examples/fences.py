"""Four fences: which tools, how deep, how many, one meter. Word: depth, many or meter."""
import json
import sys

from agent.control.policy import Limits
from agent.demo_team import GOAL, worker
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.team.brief import Brief, pack
from agent.team.spawn import Team
from agent.workflows.shared import SharedMeter
from examples._frozen import frozen, python_files, read
from examples.answer_key import places


FILES = ["shop/refunds.py"]


def greedy(models):
    """A stand-in helper that wants to start its own helper, then to change a file."""
    def rules(call_id, messages):
        results = [m["content"] for m in messages if m["role"] == "tool"]
        if not results:
            return ask(call_id, "spawn_agent", {"goal": "read it for me", "files": FILES})
        if len(results) == 1:
            change = {"path": FILES[0], "old_text": "ROUND_DOWN", "new_text": "ROUND_HALF_UP"}
            return ask(call_id, "replace_text", change)
        said = ["I may not start helpers", "I may not change files"]
        return answer(json.dumps({"places": [], "not_done": said}))

    def model_for(brief):
        models.append(RuleModel([], rules))
        return models[-1]
    return model_for


def depth(root):
    print("FENCE 2, how deep: a helper asks for spawn_agent, then for replace_text")
    models = []
    team = Team(root, greedy(models), SharedMeter(Limits(tokens=200_000)))
    team.hire(Brief(GOAL, ["shop/refunds.py"]))
    for message in models[0].calls[-1]:
        if message["role"] == "tool":
            print("  the loop answered:", message["content"])
    layers = [5 ** k for k in (1, 2, 3)]
    print("  if every agent may start 5, three layers down:",
          " + ".join(map(str, layers)), "=", sum(layers), "helpers, plus the lead")
    print("  here the limit is one layer (our setting): a helper has no spawn_agent")


def many(root):
    files = python_files(root)
    rows = [(p, len(read(root, p))) for p in files]
    briefs = [Brief(GOAL, group) for group in pack(rows, 8_000)]
    meter = SharedMeter(Limits(tokens=200_000))
    team = Team(root, worker, meter, most=16)
    print("FENCE 3, how many: the whole repository, packed into 8,000-character briefs")
    try:
        team.hire_all(briefs)
    except ValueError as err:
        print(f"  {len(briefs)} briefs, refused with a sentence: {err}")
    print(f"  model calls made: {meter.calls}")


def meter_fence(root):
    found = places(root)
    short_list = list(dict.fromkeys(p for p, _, _ in found))
    groups = pack([(p, len(read(root, p))) for p in short_list], 8_000)
    meter = SharedMeter(Limits(tokens=40_000))
    team = Team(root, worker, meter, most=16)
    print("FENCE 4, one meter: ten helpers share a limit of 40,000 tokens (estimate)")
    done = team.hire_all([Brief(GOAL, g) for g in groups])
    for number, d in enumerate(done, 1):
        r = d.value
        print(f"  helper {number:2}: {r.stop:13} after {r.steps} steps  {r.why[:60]}")
    finished = sum(1 for d in done if d.value.stop == "done")
    print(f"  {finished} helpers finished, {len(done) - finished} were stopped with a reason")
    print(f"  spent {meter.budget.spent:,} of 40,000 tokens; held at the end: {meter.held}")
    print("  the split between helpers changes from run to run (threads);")
    print("  spent never passes the limit, and held ends at 0")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    root = frozen()
    for name, run in (("depth", depth), ("many", many), ("meter", meter_fence)):
        if which in ("all", name):
            run(root)
            print()
