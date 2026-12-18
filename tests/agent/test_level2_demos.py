"""Level 2: both provider shapes drive the same loop, and the Video 2 demos behave as shown."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from agent.cli import copy_project, main
from agent.demo import REFUND_FIX
from agent.loop import run_agent
from agent.providers.messages_style import MessagesStyle
from agent.providers.replay import ReplayModel
from agent.providers.responses_style import ResponsesStyle
from agent.schema import tool_call
from agent.tools.coding import coding_tools

PROJECT = Path(__file__).resolve().parents[2]


def as_messages_body(reply):
    blocks = [{"type": "text", "text": reply.text}] if reply.text else []
    for call in reply.tool_calls:
        blocks.append({"type": "tool_use", "id": call["id"], "name": call["name"], "input": call["args"]})
    return {"content": blocks, "stop_reason": "tool_use" if reply.tool_calls else "end_turn"}


def as_responses_body(reply):
    items = []
    if reply.text:
        items.append({"type": "message", "content": [{"type": "output_text", "text": reply.text}]})
    for call in reply.tool_calls:
        items.append({"type": "function_call", "call_id": call["id"], "name": call["name"],
                      "arguments": json.dumps(call["args"])})
    return {"output": items}


@pytest.mark.parametrize("style, to_body", [(MessagesStyle(), as_messages_body),
                                            (ResponsesStyle(), as_responses_body)])
def test_the_same_loop_fixes_the_bug_through_both_provider_shapes(tmp_path, style, to_body):
    root = copy_project(str(tmp_path / "work"))
    model = ReplayModel(style, [to_body(reply) for reply in REFUND_FIX])
    result = run_agent("Fix it.", model, coding_tools(root), approve=lambda call: True)
    assert (result.stop, result.steps) == ("done", 5)
    assert "to_money(share)" in (Path(root) / "shop" / "refunds.py").read_text(encoding="utf-8")
    # every request after the first carries the result of the call before it, with its id
    assert "call_1" in json.dumps(model.requests[1])


def test_results_for_one_reply_share_one_message_in_the_messages_shape():
    history = [{"role": "user", "content": "go"},
               {"role": "assistant", "content": "", "tool_calls": [tool_call("a", "x", {}), tool_call("b", "y", {})]},
               {"role": "tool", "tool_call_id": "a", "content": "1", "is_error": False},
               {"role": "tool", "tool_call_id": "b", "content": "2", "is_error": False}]
    messages = MessagesStyle().to_request(history, [])["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    assert [block["tool_use_id"] for block in messages[2]["content"]] == ["a", "b"]


def test_an_error_never_shows_the_real_folder(tmp_path):
    root = copy_project(str(tmp_path / "work"))
    registry = coding_tools(root)
    for name, path in [("read_file", "shop/refund.py"), ("list_dir", "shoes"), ("read_file", "../../secrets.txt")]:
        result = registry.dispatch(tool_call("c", name, {"path": path}))
        assert result["is_error"]
        assert str(tmp_path) not in result["content"] and "work" not in result["content"].replace("workspace", "")


def receipt(root):
    done = subprocess.run([sys.executable, "-B", str(PROJECT / "examples" / "receipt.py"), str(root)],
                          cwd=PROJECT, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def test_green_tests_broken_shop(tmp_path):
    """The cliffhanger: the docstring run deletes Order.total, and the shop's tests don't notice."""
    work, lines = tmp_path / "work", []
    main(["run", "Fix the refund bug.", "--workspace", str(work)], input_fn=lambda p: "y", print_fn=lines.append)
    assert receipt(work) == (0, "2 x TEE-02 37.00\ntotal 37.00\n")
    lines.clear()
    code = main(["run", "Add a docstring.", "--script", "docstring", "--workspace", str(work)],
                input_fn=lambda p: "y", print_fn=lines.append)
    assert code == 0 and any(line.endswith("run_tests  -> 6 passed") for line in lines)   # still green
    assert "-    def total(self) -> Decimal:" in lines                                     # the diff shows it
    assert not any("refunds.py" in line for line in lines if line.startswith("---"))      # only this run's changes
    code, output = receipt(work)
    assert code == 1 and "'Order' object has no attribute 'total'" in output
