"""The agent loop and its tools (the cold open of Video 1 runs this code)."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from agent.cli import copy_project
from agent.demo import REFUND_FIX
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import CUT_OFF, ToolReply, tool_call
from agent.tools.coding import coding_tools
from agent.tools.validate import validate

PROJECT = Path(__file__).resolve().parents[2]


@pytest.fixture
def workspace(tmp_path):
    return copy_project(str(tmp_path / "work"))


def shop_tests(root):
    done = subprocess.run([sys.executable, "-B", "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/shop"],
                          cwd=root, capture_output=True, text=True)
    return done.stdout.strip().splitlines()[-1].split(" in ")[0]


def test_the_scripted_agent_fixes_the_refund_bug(workspace):
    assert shop_tests(workspace) == "1 failed, 5 passed"
    result = run_agent("Fix the failing refund test.", ScriptedToolModel(REFUND_FIX),
                       coding_tools(workspace), max_steps=10, approve=lambda call: True)
    assert result.stop == "done"
    assert result.steps == 5                      # run, read, write, run, final answer
    assert shop_tests(workspace) == "6 passed"    # the fix really works
    assert "to_money(share)" in (Path(workspace) / "shop" / "refunds.py").read_text(encoding="utf-8")


def test_a_declined_write_changes_nothing(workspace):
    before = (Path(workspace) / "shop" / "refunds.py").read_text(encoding="utf-8")
    script = [ask("call_1", "write_file", {"path": "shop/refunds.py", "content": "x = 1\n"}),
              answer("I could not write the file.")]
    result = run_agent("go", ScriptedToolModel(script), coding_tools(workspace), approve=lambda call: False)
    assert result.stop == "done"
    tool_message = result.conv.messages[2]        # user, assistant (asked), tool result
    assert tool_message["role"] == "tool" and tool_message["is_error"]
    assert (Path(workspace) / "shop" / "refunds.py").read_text(encoding="utf-8") == before


def test_every_request_carries_the_whole_history(workspace):
    model = ScriptedToolModel(REFUND_FIX)
    run_agent("Fix the failing refund test.", model, coding_tools(workspace), approve=lambda call: True)
    sizes = [len(call) for call in model.calls]
    assert sizes == [1, 3, 5, 7, 9]               # the history grows by two messages per tool trip


def test_the_loop_has_a_hard_step_limit(workspace):
    forever = [ask(f"call_{n}", "list_dir", {"path": "."}) for n in range(1, 8)]
    result = run_agent("never ends", ScriptedToolModel(forever), coding_tools(workspace), max_steps=3)
    assert result.stop == "step_limit"
    assert result.steps == 3


def test_a_cut_off_reply_runs_no_tools(workspace):
    half = ToolReply("I will read", [tool_call("call_1", "list_dir", {"path": "."})], CUT_OFF)
    result = run_agent("go", ScriptedToolModel([half]), coding_tools(workspace))
    assert result.stop == "cut_off"
    assert [m["role"] for m in result.conv.messages] == ["user", "assistant"]   # no tool result was added


def test_unknown_tools_and_bad_arguments_come_back_as_error_results(workspace):
    registry = coding_tools(workspace)
    unknown = registry.dispatch(tool_call("c1", "delete_everything", {}))
    assert unknown["is_error"] and "Valid tools" in unknown["content"]
    missing = registry.dispatch(tool_call("c2", "read_file", {}))
    assert missing["is_error"] and "missing required field 'path'" in missing["content"]
    outside = registry.dispatch(tool_call("c3", "read_file", {"path": "../../etc/passwd"}))
    assert outside["is_error"] and "outside the workspace" in outside["content"]


def test_validate_checks_types_and_unknown_fields():
    schema = {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"],
              "additionalProperties": False}
    assert validate({"n": 3}, schema) == []
    assert validate({"n": True}, schema) == ["field 'n' must be of type integer"]
    assert validate({"n": 1, "extra": 2}, schema) == ["unknown field 'extra'"]
    assert validate([], schema)                   # not an object at all


def test_the_project_copy_never_touches_the_original(tmp_path):
    original = (PROJECT / "shop" / "refunds.py").read_text(encoding="utf-8")
    work = copy_project(str(tmp_path / "w"))
    (Path(work) / "shop" / "refunds.py").write_text("changed\n", encoding="utf-8")
    assert (PROJECT / "shop" / "refunds.py").read_text(encoding="utf-8") == original
    shutil.rmtree(work)
