"""Level 7: the whole night on fakes. No test starts pytest; the checks read a file."""
import os
import shutil

from agent import cli
from agent.control.policy import Limits
from agent.control.verify import Verifier
from agent.demo_workflows import Counting, stand_in
from agent.tools.precise import precise_tools
from agent.workflows.shared import SharedMeter
from examples._saved import tickets
from examples.night_shift import agent_job, night

FEATURE = {"id": "F2", "title": "A partial refund rounds to the nearest cent",
           "check": "tests/shop/test_refunds.py::test_partial_refund"}


def shop_state(ws):
    """What pytest would say, read from shop/refunds.py: (summary, failing tests)."""
    with open(os.path.join(ws, "shop", "refunds.py"), encoding="utf-8") as f:
        text = f.read()
    if "ROUND_DOWN)" in text:
        return "1 failed, 6 passed", {"test_partial_refund"}
    if "import to_money" not in text:
        return "2 failed, 5 passed", {"test_partial_refund", "test_full_line"}
    return "7 passed", set()


def test_the_whole_night_on_fakes_20_labels_1_stopped_draft_1_fix_one_meter(tmp_path):
    ws = str(tmp_path)
    shutil.copytree(os.path.join(cli.PROJECT, "shop"), os.path.join(ws, "shop"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(os.path.join(ws, "tests", "shop"))
    check = os.path.join(ws, "tests", "shop", "test_refunds.py")
    with open(check, "w", encoding="utf-8") as f:
        f.write("# the check file\n")
    registry = precise_tools(ws)
    registry.tools["run_tests"].func = lambda: shop_state(ws)[0] + "\n"
    def fake_run(ws, node, timeout):
        return (0, "") if shop_state(ws)[0] == "7 passed" else (1, "E  not yet")

    verifier = Verifier(ws, FEATURE, run=fake_run, tests=shop_state)
    meter, model = SharedMeter(Limits(tokens=60_000)), Counting(stand_in())
    lines = []
    agent = lambda meter: agent_job(registry, verifier, meter, say=lines.append)  # noqa: E731
    found = night(tickets(), model, meter, lambda: shop_state(ws)[0], agent, say=lines.append)
    assert len(found.labels) == 20 and found.labels["T-11"] == "catalog"
    assert found.drafts == ["T-02", "T-03", "T-04"]
    assert found.stopped == [("T-01", "facts: 1024 is not in the ticket")]
    assert found.tests == "1 failed, 6 passed"
    assert found.agent.stop == "done" and found.agent.report.last_check.startswith("pass")
    assert meter.calls == 35                      # 20 labels + 7 for replies + 8 for the agent
    assert f"{meter.budget.spent:,} of 60,000" in found.agent.report.spent    # one Meter
