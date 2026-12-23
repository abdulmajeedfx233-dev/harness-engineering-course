"""The last brief: did the rounding cost order 1042 a cent? The helper needs a tool we lack.

run(registry=None) uses the team's normal reader tools. Video 9 passes the same registry with
one more plug (get_order) and runs this same helper on this same task."""
import json

from agent.control.policy import Limits
from agent.demo_team import order_worker
from agent.providers.reactive import RuleModel
from agent.team.brief import Brief
from agent.team.spawn import Team, short
from agent.workflows.shared import SharedMeter
from examples._frozen import frozen

TASK = "Did the rounding in refunds cost the customer of order 1042 a cent?"
FILES = ["shop/refunds.py"]


def run(registry=None):
    """(report, [(call, result text)]) for one helper. registry None: the normal readers."""
    models = []

    def model_for(brief):
        models.append(RuleModel([], order_worker))
        return models[-1]
    team = Team(frozen(), model_for, SharedMeter(Limits(tokens=200_000)))
    report = team.hire(Brief(TASK, FILES), registry=registry)
    last = models[0].calls[-1]
    results = {m["tool_call_id"]: m["content"] for m in last if m["role"] == "tool"}
    calls = [(c, results.get(c["id"], "")) for m in last for c in m.get("tool_calls", [])]
    return report, calls


def screen(report, calls):
    """The last screen of Video 8, in one piece. Video 9 opens on the same text."""
    lines = ["lead -> helper, the last brief:", "  GOAL: " + TASK,
             "  FILES: " + ", ".join(FILES), ""]
    for call, result in calls:
        lines.append(f"helper asks for {call['name']} {json.dumps(call['args'])}")
        lines.append("  tool answers: " + result.split("\n")[0])
    lines += ["", "helper's report:"] + ["  " + row for row in short(report).split("\n")]
    return "\n".join(lines)


if __name__ == "__main__":
    print(screen(*run()))
