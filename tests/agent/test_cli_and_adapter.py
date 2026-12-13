"""python -m agent run (the Video 1 cold open) and the response adapter."""
from agent.cli import main
from agent.providers.messages_style import MessagesStyle
from agent.schema import DONE, WANTS_TOOLS


def test_agent_run_prints_the_steps_and_the_diff(tmp_path):
    lines = []
    code = main(["run", "Fix the failing refund test.", "--workspace", str(tmp_path / "work")],
                input_fn=lambda prompt: "y", print_fn=lines.append)
    assert code == 0
    steps = [line for line in lines if line.startswith("step")]
    assert [s.split()[2] for s in steps] == ["run_tests", "read_file", "write_file", "run_tests"]
    assert steps[0].endswith("1 failed, 5 passed")
    assert steps[-1].endswith("6 passed")
    assert any(line.startswith("done after 5 steps") for line in lines)
    assert "+    return to_money(share)" in lines
    assert "-    return share.quantize(CENT, rounding=ROUND_DOWN)" in lines


def test_declining_the_write_leaves_the_bug_in_place(tmp_path):
    lines = []
    main(["run", "x", "--workspace", str(tmp_path / "work")], input_fn=lambda prompt: "n", print_fn=lines.append)
    steps = [line for line in lines if line.startswith("step")]
    assert steps[-1].endswith("1 failed, 5 passed")


def test_adapter_reads_a_text_reply_and_a_tool_request():
    adapter = MessagesStyle()
    text = adapter.from_response({"content": [{"type": "text", "text": "Done."}], "stop_reason": "end_turn",
                                  "usage": {"input_tokens": 3, "output_tokens": 1}})
    assert (text.text, text.stop_reason, text.tool_calls) == ("Done.", DONE, [])
    wants = adapter.from_response({"content": [{"type": "tool_use", "id": "t1", "name": "read_file",
                                                "input": {"path": "shop/refunds.py"}}],
                                   "stop_reason": "tool_use"})
    assert wants.stop_reason == WANTS_TOOLS
    assert wants.tool_calls == [{"id": "t1", "name": "read_file", "args": {"path": "shop/refunds.py"}}]
