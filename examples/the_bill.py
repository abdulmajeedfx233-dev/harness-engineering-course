"""The bill, both ways: one agent with no window limit, against the team. Characters sent."""
from agent.context.window import Window
from agent.control.control import Control
from agent.control.loopguard import Guard
from agent.control.policy import Limits
from agent.demo_team import GOAL, worker
from agent.loop import run_agent
from agent.team.brief import Brief, brief_text
from agent.team.share import Slice
from agent.team.spawn import ROLE, Team, sent
from agent.workflows.shared import SharedMeter
from examples._frozen import frozen
from examples.answer_key import places
from examples.audit_team import audit

STEPS = 60


def alone(root, short_list):
    """One agent, one window with no limit (only counting), the whole short list."""
    meter = SharedMeter(Limits(tokens=10_000_000))
    window = Window(ROLE, None)
    team = Team(root, worker, meter)
    run = run_agent(brief_text(Brief(GOAL, short_list), STEPS), worker(), team.registry(1),
                    window=window, max_steps=STEPS,
                    control=Control(Slice(meter, Limits()), Guard([]), say=lambda text: None))
    return run, window.sizes()


def cached(sizes):
    """Best case with Video 4's prices: text just seen costs a tenth, new text 1.25."""
    return 1.25 * sizes[-1] + 0.1 * (sum(sizes) - sizes[-1])


if __name__ == "__main__":
    root = frozen()
    short_list = list(dict.fromkeys(p for p, _, _ in places(root)))
    run, sizes = alone(root, short_list)
    total = sum(sizes)
    print(f"ONE AGENT, no window limit, the same {len(short_list)} files")
    print(f"  {run.steps} steps, first request {sizes[0]:,}, last request {sizes[-1]:,}, "
          f"characters sent in all: {total:,}")
    by_hand = (sizes[0] + sizes[-1]) / 2 * len(sizes)
    print(f"  by hand: (first + last) / 2 x steps = ({sizes[0]:,} + {sizes[-1]:,}) / 2 x "
          f"{len(sizes)} = {by_hand:,.0f}")
    team, lead, window, meter, found = audit(root)
    workers = [sent(r) for r in team.reports]
    team_total = sum(workers) + sum(window.sizes())
    print(f"\nTHE TEAM, lead and failed helpers included ({len(team.reports)} helpers)")
    print(f"  helpers sent {sum(workers):,}, the lead sent {sum(window.sizes()):,}; "
          f"in all {team_total:,}")
    print(f"  the lone agent sent {total / team_total:.1f} times as much (same reading)")
    team_cached = sum(cached([*r.sizes[:-1]] if r.stop == "window_full" else r.sizes)
                      for r in team.reports) + cached(window.sizes())
    print("\nWITH CACHING (best-case arithmetic with Video 4's prices, not a bill)")
    print(f"  lone agent {cached(sizes):,.0f}, team {team_cached:,.0f}; "
          f"the gap falls to {cached(sizes) / team_cached:.1f} times")
    print("\nBoth read the same files. Published teams read more, and are compared with a")
    print("chat, not with one agent.")
