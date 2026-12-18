"""Two short tests of the loop, shown on screen in Video 2."""
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.tools.coding import coding_tools


def test_an_unknown_tool_does_not_stop_the_run():
    script = [ask("call_1", "open_file", {"path": "shop"}),
              answer("Sorry, I used a wrong name.")]
    model = ScriptedToolModel(script)
    result = run_agent("Look.", model, coding_tools("."))
    assert result.stop == "done"
    last_message = model.calls[1][-1]       # the end of request two
    assert last_message["is_error"]
    assert "Valid tools" in last_message["content"]


def test_the_step_limit_ends_a_run_that_never_finishes():
    script = []
    for number in range(5):
        script.append(ask("call_" + str(number), "list_dir", {"path": "shop"}))
    model = ScriptedToolModel(script)
    result = run_agent("Loop.", model, coding_tools("."), max_steps=3)
    assert result.stop == "step_limit"
    assert result.steps == 3
