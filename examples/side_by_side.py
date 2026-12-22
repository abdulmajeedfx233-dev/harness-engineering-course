"""Eight tickets, one pair of hands, then four, then eight. The one-second pause is ours."""
import time

from agent.demo_workflows import Counting, Slow, stand_in
from agent.workflows.parallel import run_all
from agent.workflows.triage import triage
from examples._saved import tickets

PAUSE = 1.0
NAMES = ["T-01", "T-05", "T-09", "T-11", "T-13", "T-17", "T-03", "T-07"]
texts = tickets()
print(f"A pause of {PAUSE:g} second is added to each call by us, to stand for the network.")
print(f"Eight jobs of one second. Predicted seconds: {8 / 1:g}, {8 / 4:g} and {8 / 8:g}.\n")
print("pairs of hands  seconds  model calls  characters sent")
for workers in (1, 4, 8):
    model = Counting(Slow(stand_in(), PAUSE))
    began = time.monotonic()
    run_all([lambda n=n: triage(texts[n], model) for n in NAMES], workers)
    seconds = time.monotonic() - began
    print(f"{workers:>14}  {seconds:>7.2f}  {model.calls:>11}  {model.sent:>15,}")
print("\nParallel saves waiting, not calls: the last two columns do not move.")


def broken():
    raise RuntimeError("the model did not answer (made up by us)")


model = Counting(Slow(stand_in(), PAUSE))
jobs = [lambda n=n: triage(texts[n], model) for n in NAMES]
jobs[2] = broken                                   # job three fails
print("\nThe same eight, four at a time, and job three raises an error:")
for name, done in zip(NAMES, run_all(jobs, 4)):
    print(f"  {name}  " + (done.value if done.ok else "GAP  " + done.value))
