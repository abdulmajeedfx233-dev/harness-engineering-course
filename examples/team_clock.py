"""The clock: the same audit, helpers one at a time and four at a time. The pause is ours."""
import time

from agent.control.policy import Limits
from agent.demo_team import GOAL, worker
from agent.demo_workflows import Slow
from agent.team.brief import Brief, pack
from agent.team.spawn import Team
from agent.workflows.shared import SharedMeter
from examples._frozen import frozen, read
from examples.answer_key import places

PAUSE = 0.3


def run(root, groups, at_once):
    meter = SharedMeter(Limits(tokens=400_000))
    team = Team(root, lambda b: Slow(worker(), PAUSE), meter, most=16, at_once=at_once)
    began = time.perf_counter()
    team.hire_all([Brief(GOAL, g) for g in groups])
    return time.perf_counter() - began, meter, team


if __name__ == "__main__":
    root = frozen()
    short_list = list(dict.fromkeys(p for p, _, _ in places(root)))
    groups = pack([(p, len(read(root, p))) for p in short_list], 8_000)
    print(f"{len(groups)} helpers, the same briefs each time. A pause of {PAUSE:g} seconds "
          "is added to every call (pause added by us).")
    for at_once in (1, 4, 10):
        seconds, meter, team = run(root, groups, at_once)
        # A request that was too big never went out: it is a step, but not a call.
        longest = max(r.steps - (r.stop == "window_full") for r in team.reports)
        print(f"{at_once:2} at a time: {seconds:5.1f} seconds, {meter.calls} calls, "
              f"{meter.budget.spent:,} tokens")
    print(f"floor: the longest helper makes {longest} calls, {longest * PAUSE:.1f} seconds, "
          "however many you hire")
