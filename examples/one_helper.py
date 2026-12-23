"""One helper, two windows: the lead asks, the helper reads, the lead gets one line."""
import json

from agent.context.window import Window
from agent.control.control import Control
from agent.control.loopguard import Guard
from agent.control.policy import Limits
from agent.demo_team import worker
from agent.loop import run_agent
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.team.share import Slice
from agent.team.spawn import Team, short, spawn_tool
from agent.tools.registry import Registry
from agent.workflows.shared import SharedMeter
from examples._frozen import frozen

GOAL = "Is the money rounded right in these files?"
FILES = ["shop/refunds.py"]


def lead(call_id, messages):
    """The stand-in lead: one brief out, then the helper's line is the answer."""
    results = [m["content"] for m in messages if m["role"] == "tool"]
    if not results:
        return ask(call_id, "spawn_agent", {"goal": GOAL, "files": FILES})
    return answer("The helper says: " + results[0].split("\n")[1])


if __name__ == "__main__":
    meter = SharedMeter(Limits(tokens=200_000))
    team = Team(frozen(), worker, meter)
    tools = Registry(10_000)
    tools.add(spawn_tool(team, 0))
    window = Window("You are the lead. Give each job to a helper.", 12_000)
    run = run_agent("check the rounding in shop/refunds.py", RuleModel([], lead), tools,
                    window=window, max_steps=4,
                    control=Control(Slice(meter, Limits(steps=4)), Guard([]), say=print))
    helper = team.reports[0]
    print("LEAD  request sizes:", ", ".join(f"{n:,}" for n in window.sizes()))
    print("HELPER request sizes:", ", ".join(f"{n:,}" for n in helper.sizes))
    print(f"helper opened: {', '.join(path for path, _ in helper.opened)}")
    report = short(helper)
    print(f"helper report ({len(report)} characters):\n  " + report.replace("\n", "\n  "))
    held = "ROUND_DOWN" in json.dumps(window.requests)
    print(f"does the lead's window hold any file text? {held}")
    print(f"lead ended {run.stop}: {run.text}")
    print(f"team meter: spent {meter.budget.spent:,} tokens, held {meter.held}")
