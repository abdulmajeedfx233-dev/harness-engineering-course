"""Level 6, plan and replan: a plan is data the harness holds, ticks need evidence, surprises make it stale."""
import pytest

from agent.control.plan import Plan, parse, plan_tool
from agent.control.stop import Say
from level6_helpers import call, result

ONE = "[>] open shop/refund.py\n[ ] fix the rounding line\n[ ] run the tests"


def worked(plan, step=1):
    plan.saw([call("view_file")], [result("fine")], step)


def test_parse_reads_one_step_per_line_and_ignores_our_step_numbers():
    assert parse("[x] open (step 4)\n[>] edit\n[ ] test") == [("x", "open"), (">", "edit"), (" ", "test")]
    with pytest.raises(ValueError, match="is not a step"):
        parse("open the file")


def test_a_plan_has_three_to_seven_steps():
    with pytest.raises(ValueError, match="3 to 7 steps, this one has 2"):
        Plan().update("[>] one\n[ ] two")
    with pytest.raises(ValueError, match="3 to 7 steps, this one has 8"):
        Plan().update("[>] a\n" + "\n".join(f"[ ] s{i}" for i in range(7)))


def test_exactly_one_step_is_being_done_unless_all_are_done():
    with pytest.raises(ValueError, match="exactly one step"):
        Plan().update("[ ] a\n[ ] b\n[ ] c")
    with pytest.raises(ValueError, match="exactly one step"):
        Plan().update("[>] a\n[>] b\n[ ] c")
    plan = Plan()
    plan.update(ONE)
    for step in (2, 3, 4):
        worked(plan, step)
    assert "[x] open shop/refund.py (step 2)" in plan.update("[x] open shop/refund.py\n[x] fix the rounding line\n[x] run the tests")


def test_a_tick_needs_a_tool_call_that_worked_and_gets_its_step_number():
    plan = Plan()
    plan.update(ONE)
    ticked = "[x] open shop/refund.py\n[>] fix the rounding line\n[ ] run the tests"
    with pytest.raises(ValueError, match="you ticked 1 steps, but only 0 tool calls worked"):
        plan.update(ticked)
    worked(plan, 2)
    assert "[x] open shop/refund.py (step 2)" in plan.update(ticked)
    assert len(plan.versions) == 2 and plan.ok_steps == []


def test_a_failed_call_is_no_evidence():
    plan = Plan()
    plan.update(ONE)
    plan.saw([call("view_file")], [result("view_file failed: ValueError: no file", is_error=True)], 2)
    with pytest.raises(ValueError, match="only 0 tool calls worked"):
        plan.update("[x] open shop/refund.py\n[>] fix the rounding line\n[ ] run the tests")


def test_a_surprise_makes_one_message_and_wants_a_why():
    plan = Plan()
    plan.update(ONE)
    miss = [result("view_file failed: ValueError: there is no file called shop/refund.py", is_error=True)]
    first = plan.saw([call("view_file")], miss, 2)
    assert isinstance(first, Say) and first.text == (
        "[harness] Surprise: there is no file called shop/refund.py. Does your plan still hold? "
        "Update it, or say why it holds.")
    assert plan.saw([call("view_file")], miss, 3) is None            # once per surprise
    with pytest.raises(ValueError, match="a surprise is waiting"):
        plan.update(ONE)
    plan.update(ONE.replace("refund.py", "refunds.py"), why="the file is refunds.py")
    assert plan.saw([call("view_file")], miss, 4) is not None       # answered: a new surprise may speak


def test_more_failing_tests_than_before_is_a_surprise():
    plan = Plan()
    plan.update(ONE)
    plan.failures = 1
    assert plan.saw([call("run_tests")], [result("1 failed, 6 passed")], 2) is None
    said = plan.saw([call("run_tests")], [result("2 failed, 5 passed")], 3)
    assert "the tests went from 1 failed to 2 failed" in said.text


def test_with_no_plan_the_harness_is_silent_but_still_counts():
    plan = Plan()
    assert plan.saw([call("view_file")], [result("x", is_error=True)], 1) is None
    assert plan.surprise is False


def test_refusing_the_plan_tool_itself_is_not_a_surprise():
    plan = Plan()
    plan.update(ONE)
    assert plan.saw([call("update_plan")], [result("update_plan failed: ValueError: no", is_error=True)], 2) is None


def test_the_tool_is_called_update_plan_and_needs_no_approval():
    tool = plan_tool(Plan())
    assert tool.name == "update_plan" and not tool.needs_ok and tool.schema["required"] == ["plan"]
