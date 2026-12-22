"""Level 6, the loop's hooks, the harness message, the report, resume, the stand-in and the adapter."""
import json
import os

import pytest

from agent import cli
from agent.control import stop as stop_report
from agent.control.control import Control, parse_control
from agent.control.loopguard import Guard
from agent.control.plan import Plan
from agent.control.policy import Limits, Meter
from agent.control.stop import REASONS, Say, Stop
from agent.control.verify import Verifier
from agent.loop import run_agent
from agent.memory.session import SessionLog, fingerprint, read_events, replay
from agent.messages import Conversation
from agent.providers.messages_style import MessagesStyle
from agent.providers.reactive import RuleModel
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import ToolReply, assistant_message, tool_call
from agent.tools.registry import Tool
from level6_helpers import FakeClock, steps_of, toolset

yes = lambda call: True  # noqa: E731


class Spy:
    """A control that only writes down which hook ran, and answers what it is told to."""

    def __init__(self, answers=None):
        self.events, self.answers = [], answers or {}

    def hook(self, name, *args):
        self.events.append(name)
        return self.answers.get(name)

    def start(self):
        return self.hook("start")

    def before_step(self, step, conv, definitions):
        return self.hook("before_step")

    def after_reply(self, step, request, definitions, reply):
        return self.hook("after_reply")

    def on_done(self, step, text):
        return self.hook("on_done")

    def after_tools(self, step, calls, results):
        return self.hook("after_tools")

    def report(self, reason, text, steps, conv):
        self.events.append("report")
        return None


def test_the_hooks_run_in_order_and_without_control_none_of_them_run():
    spy = Spy()
    replies = [ask("c1", "look", {"what": "a"}), answer("done")]
    run_agent("t", ScriptedToolModel(replies), toolset(), control=spy)
    assert spy.events == ["start", "before_step", "after_reply", "after_tools",
                          "before_step", "after_reply", "on_done", "report"]


def test_a_say_becomes_a_user_message_that_comes_after_every_result_of_the_step(tmp_path):
    two = ToolReply("", [tool_call("c1", "look", {"what": "a"}), tool_call("c2", "look", {"what": "b"})], "tools")
    log = SessionLog(str(tmp_path / "s.jsonl"), "s")
    spy = Spy({"after_tools": Say("[harness] hello")})
    result = run_agent("t", ScriptedToolModel([two, answer("ok")]), toolset(), log=log, control=spy, max_steps=2)
    assert steps_of(result.conv)[:5] == ["user", "assistant(2 calls)", "tool", "tool", "user"]
    assert result.conv.messages[4]["content"] == "[harness] hello"


def test_no_harness_message_ever_sits_between_a_call_and_its_result():
    class Chatty(Spy):
        def before_step(self, step, conv, definitions):
            return Say("[harness] before") if step == 2 else None

        def after_tools(self, step, calls, results):
            return Say("[harness] after")

    two = ToolReply("", [tool_call("c1", "look", {"what": "a"}), tool_call("c2", "look", {"what": "b"})], "tools")
    replies = [two, ToolReply("", [tool_call("c3", "look", {"what": "c"})], "tools"), answer("ok")]
    result = run_agent("t", ScriptedToolModel(replies), toolset(), control=Chatty(), max_steps=3)
    wanted = None
    for message in result.conv.messages:
        if wanted:                                   # an assistant message promised these results, in this order
            assert message["role"] == "tool" and message["tool_call_id"] == wanted.pop(0)
            wanted = wanted or None
        elif message["role"] == "assistant" and message.get("tool_calls"):
            wanted = [c["id"] for c in message["tool_calls"]]
    assert wanted is None


def test_the_messages_adapter_sends_the_harness_text_after_the_tool_results():
    history = [{"role": "user", "content": "t"},
               {"role": "assistant", "content": "", "tool_calls": [tool_call("c1", "look", {})]},
               {"role": "tool", "tool_call_id": "c1", "content": "r", "is_error": False},
               {"role": "user", "content": "[harness] hello"}]
    body = MessagesStyle().to_request(history, [])
    kinds = [(m["role"], m["content"][0]["type"] if isinstance(m["content"], list) else "text") for m in body["messages"]]
    assert kinds == [("user", "text"), ("assistant", "tool_use"), ("user", "tool_result"), ("user", "text")]


def test_a_harness_message_survives_log_replay_and_a_matching_fingerprint(tmp_path):
    path = str(tmp_path / "s.jsonl")
    spy = Spy({"after_tools": Say("[harness] keep me")})
    result = run_agent("t", ScriptedToolModel([ask("c1", "look", {"what": "a"}), answer("ok")]), toolset(),
                       log=SessionLog(path, "s"), control=spy, max_steps=2)
    events, _ = read_events(path)
    assert [e["text"] for e in events if e["kind"] == "harness_message"] == ["[harness] keep me"]
    rep = replay(events)
    assert rep.conv == result.conv.messages
    assert events[-1]["fingerprint"] == fingerprint(rep.conv)


def test_a_stop_beats_a_message_and_the_guard_goes_before_the_plan():
    control = Control(guard=Guard(["edit"], tell_at=1), plan=Plan())
    control.plan.update("[>] a\n[ ] b\n[ ] c")
    surprise = [{"role": "tool", "tool_call_id": "c1", "content": "x failed: ValueError: boom", "is_error": True}]
    calls = [tool_call("c1", "look", {"what": "a"}), tool_call("c2", "ask_person", {"question": "which paint?"})]
    first = control.after_tools(1, calls[:1], surprise)
    assert first is None or isinstance(first, Say)                  # a new call: the guard is quiet
    control.later = []
    stop = control.after_tools(2, calls, surprise * 2)
    assert isinstance(stop, Stop) and stop.reason == "needs_person" and stop.text == "which paint?"
    both = Control(guard=Guard(["edit"], tell_at=1), plan=Plan())
    both.plan.update("[>] a\n[ ] b\n[ ] c")
    both.after_tools(1, calls[:1], [{"role": "tool", "tool_call_id": "c1", "content": "same", "is_error": False}])
    said = both.after_tools(2, calls[:1], [{"role": "tool", "tool_call_id": "c1", "content": "same", "is_error": False}])
    assert "Nothing new" in said.text                                  # the guard spoke first


def test_every_reason_renders_eight_lines():
    conv = Conversation()
    conv.add("user", "Work on the next failing feature.")
    for reason in REASONS:
        report = Control().report(reason, "why", 3, conv)
        lines = stop_report.render(report).split("\n")
        assert len(lines) == 8, reason
        assert [line[:14].strip() for line in lines] == list(stop_report.FIELDS)


def test_the_report_names_what_was_tried_and_changed_and_quotes_the_agent_as_unchecked():
    registry = toolset()
    replies = [ask("c1", "look", {"what": "a"}), ask("c2", "look", {"what": "a"}), ask("c3", "edit", {"text": "f"}),
               answer("All finished.")]
    result = run_agent("t", ScriptedToolModel(replies), registry, approve=yes, control=Control())
    report = result.report
    assert report.tried.startswith("look x2 -> you looked at a")
    assert report.it_says == '"All finished." (its own words, not checked)'
    assert report.why.startswith("done: the model said done; no check ran")
    assert report.next == REASONS["done"][1] and report.spent == "steps 4 (no limit)"


def test_ask_person_ends_the_run_and_the_question_becomes_the_next_line():
    registry = toolset()
    control_registry = Control()
    from agent.control.stop import ask_person_tool
    registry.add(ask_person_tool())
    result = run_agent("t", ScriptedToolModel([ask("c1", "ask_person", {"question": "Is this clear enough?"})]),
                       registry, control=control_registry)
    assert result.stop == "needs_person" and result.report.next == "Is this clear enough?"


def test_landing_with_a_passing_check_is_done_and_without_one_is_out_of_budget(tmp_path):
    (tmp_path / "t.py").write_text("x = 1\n")
    feature = {"id": "F9", "title": "x", "check": "t.py"}
    for code, want in ((0, "done"), (1, "out_of_budget")):
        verifier = Verifier(str(tmp_path), feature, run=lambda w, n, t, code=code: (code, "E  boom"),
                            tests=lambda w: ("s", set()))
        control = Control(Meter(Limits(steps=2)), verifier=verifier)
        result = run_agent("t", ScriptedToolModel([ask("c1", "look", {"what": "a"}), answer("bye")]), toolset(),
                           max_steps=5, control=control)
        assert result.stop == want and result.steps == 2


def test_a_refused_done_goes_round_again_and_the_run_can_still_finish(tmp_path):
    (tmp_path / "t.py").write_text("x = 1\n")
    answers = [(1, "E  assert 1 == 2"), (1, "E  assert 1 == 2"), (0, "ok")]
    verifier = Verifier(str(tmp_path), {"id": "F9", "title": "x", "check": "t.py"},
                        run=lambda w, n, t: answers.pop(0), tests=lambda w: ("s", set()))
    replies = [answer("Done."), answer("Done again.")]
    result = run_agent("t", ScriptedToolModel(replies), toolset(), control=Control(verifier=verifier), max_steps=5)
    assert result.stop == "done" and result.steps == 2 and verifier.refusals == 1
    assert result.conv.messages[2]["content"].startswith("[harness] Not done yet. The check for F9 failed: assert 1 == 2")


def test_exit_code_is_zero_only_for_done(tmp_path, monkeypatch):
    views = [ask(f"call_{i}", "view_file", {"path": "shop/catalog.py"}) for i in range(1, 9)]
    monkeypatch.setitem(cli.SCRIPTS, "t-views", (views, cli.precise_tools))
    lines = []
    code = cli.main(["run", "x", "--script", "t-views", "--memory", "log", "--control", "guard",
                     "--workspace", str(tmp_path / "w")], input_fn=lambda p="": "y", print_fn=lines.append)
    assert code == 1 and any(line.startswith("  why it ended  no_progress") for line in lines)
    assert os.path.exists(tmp_path / "w" / ".agent" / "reports" / "s1.txt")
    done = [answer("ok")]
    monkeypatch.setitem(cli.SCRIPTS, "t-done", (done, cli.precise_tools))
    assert cli.main(["run", "x", "--script", "t-done", "--memory", "log", "--control", "ask",
                     "--workspace", str(tmp_path / "w2")], input_fn=lambda p="": "y", print_fn=lambda s: None) == 0


def test_control_flags_without_memory_are_refused_and_money_without_a_price_too(tmp_path):
    lines = []
    assert cli.main(["run", "x", "--control", "guard", "--workspace", str(tmp_path / "a")], print_fn=lines.append) == 2
    assert "need --memory" in lines[0]
    lines.clear()
    assert cli.main(["run", "x", "--memory", "log", "--budget", "1", "--workspace", str(tmp_path / "b")],
                    print_fn=lines.append) == 2
    assert lines == ["no dated price: give --price IN,OUT or leave --budget out"]
    with pytest.raises(ValueError, match="unknown control part"):
        parse_control("guard,speed")


def test_catch_up_matches_the_counters_of_the_run_that_was_killed(tmp_path):
    path = str(tmp_path / "s.jsonl")
    registry = toolset()
    replies = [ask(f"call_{i}", "look", {"what": "same"}) for i in range(1, 4)]
    first = Control(Meter(Limits(tokens=100_000)), guard=Guard(["edit"]))
    run_agent("t", ScriptedToolModel(replies), registry, log=SessionLog(path, "s"), control=first, max_steps=3)
    events, _ = read_events(path)
    again = Control(Meter(Limits(tokens=100_000)), guard=Guard(["edit"]))
    again.catch_up(events, registry.definitions(), "")
    assert again.meter.budget.spent == first.meter.budget.spent
    assert again.guard.quiet == first.guard.quiet == 2 and again.guard.seen == first.guard.seen
    assert again.meter.carried >= 0


def test_catch_up_counts_refusals_and_remembers_the_goodbye_was_asked_for():
    control = Control(verifier=Verifier("x", None))
    events = [{"kind": "harness_message", "text": "[harness] Not done yet. ... (refusal 1 of 2)", "time": 1},
              {"kind": "harness_message", "text": "[harness] Time to wrap up: ...", "time": 2}]
    control.catch_up(events)
    assert control.verifier.refusals == 1 and control.landing


def test_rule_model_looks_only_at_what_is_new_harness_first_then_results():
    rules = [("harness", "Nothing new", lambda cid, m: ask(cid, "view_file", {"path": "a"})),
             ("result", "7 passed", lambda cid, m: answer("Done")),
             ("result", "1 failed", lambda cid, m: ask(cid, "run_tests", {}))]
    model = RuleModel(rules, lambda cid, m: ask(cid, "run_tests", {}))
    task = {"role": "user", "content": "t"}
    old = {"role": "tool", "tool_call_id": "call_1", "content": "7 passed", "is_error": False}
    asked = {"role": "assistant", "content": "", "tool_calls": [tool_call("call_1", "run_tests", {})]}
    both = [task, asked, {"role": "tool", "tool_call_id": "call_1", "content": "1 failed", "is_error": False},
            {"role": "user", "content": "[harness] Nothing new in the last 2 steps"}]
    assert model.complete(both, []).tool_calls[0]["name"] == "view_file"       # harness beats results
    assert model.complete(both[:3], []).tool_calls[0]["id"] == "call_2"         # its second reply
    assert model.complete([task, asked, old, asked, both[2]], []).tool_calls[0]["id"] == "call_3"
    assert model.complete([task], []).tool_calls[0]["id"] == "call_1"           # no rule: otherwise


def test_thinking_blocks_are_kept_and_sent_back_untouched():
    style = MessagesStyle()
    body = {"content": [{"type": "thinking", "thinking": "hmm", "signature": "sig"},
                        {"type": "text", "text": "Looking."},
                        {"type": "tool_use", "id": "t1", "name": "look", "input": {"what": "a"}}],
            "stop_reason": "tool_use"}
    reply = style.from_response(body)
    message = assistant_message(reply)
    assert message["raw"] == body["content"] and reply.text == "Looking."
    sent = style.to_request([{"role": "user", "content": "t"}, message], [])
    assert sent["messages"][1]["content"] == body["content"]
    plain = style.from_response({"content": [{"type": "text", "text": "x"}], "stop_reason": "end_turn"})
    assert plain.raw is None and "raw" not in assistant_message(plain)


def test_the_waits_flag_is_not_part_of_what_the_model_is_sent():
    registry = toolset()
    registry.add(Tool("wait", "Wait.", {"type": "object", "properties": {}, "required": [],
                                        "additionalProperties": False}, lambda: "ok", waits=True))
    assert registry.tools["wait"].waits and "waits" not in json.dumps(registry.definitions())
