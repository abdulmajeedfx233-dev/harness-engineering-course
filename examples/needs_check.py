"""The needs check: did the model still have the text it copies into an edit?"""
from agent.context.clearing import ClearRule
from examples._run4 import every_step, run_job

for label, rule in [("keep the last 2 results, every step", every_step(2)),
                    ("keep the last 3 results, every step", every_step(3)),
                    ("batched: 9,000 down to 6,000, keep 2", ClearRule(9_000, 6_000, 2))]:
    run = run_job(clear=rule)
    print(label)
    if not run["needs"]:
        print("  passes: every old_text was in the window it was sent")
    for step, path, line in run["needs"]:
        print(f"  FAILS at step {step}: the edit copies this line from {path}:")
        print(f"    {line}")
        print("  but that line is no longer in the window")
print("the check tells us the text was there to copy, not what a real model would do")
