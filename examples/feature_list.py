"""The feature list: the rows, and the guard that lets only a status change."""
import copy
import sys

from agent.memory import tasks

ws = sys.argv[1]
features = tasks.load(ws)
print(f"{len(features)} features in {tasks.FEATURES}:")
for f in features:
    print(f"  {f['id']}  {f['status']:<8} {f['title']}")
    print(f"      check: {f['check']}")
print("\nthe guard (checked on copies; the file is not touched):")
renamed = copy.deepcopy(features)
renamed[1]["title"] = "Refunds are fine"
removed = copy.deepcopy(features)[:-1]
flipped = copy.deepcopy(features)
flipped[1]["status"] = "passing"
for name, changed in (("a title renamed", renamed), ("an item removed", removed)):
    print(f"  {name}: " + "; ".join(tasks.only_status_changed(features, changed)))
print(f"  F2 set to passing by hand: " + "; ".join(tasks.only_status_changed(features, flipped) + tasks.claims_not_backed(ws, features, flipped)))
print("\nthe only way a status changes is mark_feature: it runs the item's check and writes what the check says:")
status, detail = tasks.run_check(ws, features[1])
print(f"  F2's check right now: {'passes' if status else 'fails'} ({detail}), so F2 stays failing")
