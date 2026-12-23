"""One vague sentence sent to three helpers, then three real briefs. Same small area."""
from collections import Counter

from agent.control.policy import Limits
from agent.demo_team import worker
from agent.team.brief import Brief
from agent.team.spawn import Team, sent, spawn_many_tool
from agent.tools.search import Search
from agent.workflows.shared import SharedMeter
from examples._frozen import frozen
from examples.answer_key import places

AREA = ("shop/", "agent/context/")
GOAL = "Is each rounding in these files right for money?"


def go(name, briefs, root, key):
    team = Team(root, worker, SharedMeter(Limits(tokens=400_000)), most=16)
    done = team.hire_all(briefs)
    opened, found = Counter(), Counter()
    print("\n" + name)
    for d in done:
        r = d.value
        files = list(dict.fromkeys(path for path, _ in r.opened))
        opened.update(files)
        found.update(x.split(" ")[0] for x in r.places)
        print(f"  {r.stop}, {r.steps} steps, opened {files}, {len(r.places)} places")
    outside = len([x for x in found if not x.startswith(AREA)])
    print(f"  files opened: {sum(opened.values())} in all, {len(opened)} different, "
          f"{sum(1 for v in opened.values() if v > 1)} opened by more than one helper")
    print(f"  places of the area found: {len(set(found) & key)} of {len(key)}; "
          f"{outside} places outside the area")
    print(f"  characters sent: {sum(sent(d.value) for d in done):,}")


if __name__ == "__main__":
    root = frozen()
    key = {f"{p}:{n}" for p, n, _ in places(root) if p.startswith(AREA)}
    print("the six places of the area (plain code):", sorted(key))
    print("what a search for 'round' gives every vague helper first:")
    print(Search(root).search_text("round")[:700] + " ...")
    vague = Brief("Look for rounding problems in shop and agent/context.", [])
    go("VAGUE: one sentence, three helpers", [vague] * 3, root, key)
    files = (["shop/pricing.py", "shop/refunds.py", "agent/context/ledger.py"],
             ["agent/context/meaning.py"], ["agent/context/prefix.py"])
    good = [Brief(GOAL, f) for f in files]
    go("GOOD: three briefs, each with its own files", good, root, key)
    tool = spawn_many_tool(Team(root, worker, SharedMeter(Limits(tokens=1_000)), most=16))
    try:
        tool.func([{"goal": vague.goal, "files": []}])
    except ValueError as err:
        print("\nOur tool now refuses the vague brief before any call:\n  " + str(err))
