"""The same job again: the Video 3 harness and the Level 4 policy, one run each, same script."""
from agent.cli import WINDOW_LIMIT
from agent.context.ledger import ledger, total
from examples._run4 import fresh_total, run_job, units, v4_policy, without_help

LIMIT = WINDOW_LIMIT
old = run_job()                             # the Video 3 harness: nothing cleared, no notes
new = run_job(policy=v4_policy)             # the Level 4 policy
stopped = run_job(limit=LIMIT)              # the Video 3 harness inside the scale-model window


def last_test(run):
    for m in reversed(run["result"].conv.messages):
        if m["role"] == "tool" and "passed" in m["content"].splitlines()[0]:
            return m["content"].splitlines()[0]
    return "?"


rows = []
for label, run in (("Video 3 harness", old), ("Level 4 policy", new)):
    request_rows, fresh = fresh_total(run)
    cached = units(request_rows)
    over = [n for n, s in enumerate(run["sizes"], start=1) if s > LIMIT]
    rows.append((label, f"{max(run['sizes']):,}", "yes" if not over else f"no, over at request {over[0]}",
                 f"{fresh:,}", f"{cached[1]:,}" if cached else "not yet checked",
                 "pass" if not run["needs"] else "FAIL at step " + str(run["needs"][0][0]),
                 last_test(run), without_help(run["workspace"]), len(run["window"].events)))
print(f"scale-model window: {LIMIT:,} characters (a size we chose; real windows are bigger)")
names = ["biggest request", "fits the window", "fresh characters", "cached units", "needs check",
         "shop tests", "functions without help", "clear/compact events"]
print(f"{'':<24}{rows[0][0]:<30}{rows[1][0]}")
for i, name in enumerate(names, start=1):
    print(f"{name:<24}{str(rows[0][i]):<30}{rows[1][i]}")
print("cached units are arithmetic with dated multipliers, not a bill; the stand-in has no cache")
print(f"\nthe Video 3 harness inside the window: {stopped['result'].stop} at request {stopped['result'].steps}: "
      f"{stopped['result'].text}")
print("events in the Level 4 run:")
for e in new["window"].events:
    what = f"cleared {e['cleared']} old results" if e["kind"] == "clear" else "compacted the older history"
    print(f"  request {e['step']}: {what}, {e['before']:,} -> {e['after']:,}")
print("the stand-in replays the same answers either way: this shows our harness kept what each step")
print("copies and stayed inside the window, not that a real model would succeed (Level 14)")
