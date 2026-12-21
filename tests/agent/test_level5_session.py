"""Level 5: the session log, replay, the loop's events, and resume."""
import json
import os

import pytest

import agent.loop as loop_module
from agent.cli import copy_project
from agent.demo_edit import HELP_EVERYWHERE, ORDERS, REAL_LINE, add_help
from agent.loop import run_agent
from agent.memory.resume import prepare, settle
from agent.memory.session import LogCorrupt, SessionLog, fingerprint, read_events, replay, summary
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import tool_call
from agent.tools.precise import box, form, precise_tools
from agent.tools.registry import Registry, Tool

yes = lambda call: True  # noqa: E731


class Crash(Exception):
    """Stands in for os._exit in tests."""


@pytest.fixture
def crash(monkeypatch):
    def fake_exit(code):
        raise Crash(code)
    monkeypatch.setattr(loop_module.os, "_exit", fake_exit)


def simple_registry(counter=None, idempotent=False, already=None):
    """One tool, `bump`, that adds 1 to a counter dict. Optionally idempotent or with an effect check."""
    counter = counter if counter is not None else {"n": 0}

    def bump(tag="x"):
        counter["n"] += 1
        counter.setdefault("tags", []).append(tag)
        return "bumped " + tag

    registry = Registry()
    registry.add(Tool("bump", "Add one.", form({"tag": box("a tag")}, []), bump, idempotent=idempotent,
                      already_done=already))
    return registry, counter


def kinds(events):
    return [e["kind"] for e in events]


def test_lines_are_only_ever_appended_and_n_goes_up_by_one(tmp_path):
    path = str(tmp_path / "s" / "a.jsonl")
    log = SessionLog(path, "a")
    log.append("start", task="t")
    first = open(path, "rb").read()
    log.append("reply", step=1)
    assert open(path, "rb").read().startswith(first)          # earlier bytes unchanged
    events, torn = read_events(path)
    assert [e["n"] for e in events] == [1, 2] and not torn


def test_n_continues_after_the_log_is_reopened(tmp_path):
    path = str(tmp_path / "a.jsonl")
    SessionLog(path, "a").append("start", task="t")
    log = SessionLog(path, "a")
    assert log.append("reply", step=1)["n"] == 2


def test_a_broken_last_line_is_dropped_and_reported_and_a_middle_one_raises(tmp_path):
    path = str(tmp_path / "a.jsonl")
    log = SessionLog(path, "a")
    log.append("start", task="t")
    log.append("reply", step=1)
    with open(path, "a", encoding="utf-8") as f:
        f.write('{"n": 3, "kind": "tool_sta')                  # cut in half by a crash
    events, torn = read_events(path)
    assert len(events) == 2 and torn
    SessionLog(path, "a").append("end", stop="done")           # reopening cuts the half line away first
    assert kinds(read_events(path)[0]) == ["start", "reply", "end"]
    lines = open(path, encoding="utf-8").read().splitlines()
    lines[1] = lines[1][:20]                                   # now damage a MIDDLE line
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    with pytest.raises(LogCorrupt):
        read_events(path)


def test_one_reply_with_two_calls_rebuilds_three_messages_and_only_the_last_reply_can_be_open():
    c1, c2 = tool_call("c1", "a", {}), tool_call("c2", "b", {})
    events = [
        {"n": 1, "session": "s", "kind": "start", "task": "t", "system": ""},
        {"n": 2, "session": "s", "kind": "reply", "step": 1, "text": "", "tool_calls": [c1, c2]},
        {"n": 3, "session": "s", "kind": "tool_start", "call": c1},
        {"n": 4, "session": "s", "kind": "tool_result", "result": {"role": "tool", "tool_call_id": "c1", "content": "ok", "is_error": False}},
        {"n": 5, "session": "s", "kind": "tool_result", "result": {"role": "tool", "tool_call_id": "c2", "content": "ok", "is_error": False}},
        {"n": 6, "session": "s", "kind": "reply", "step": 2, "text": "", "tool_calls": [tool_call("c3", "a", {}), tool_call("c4", "b", {})]},
        {"n": 7, "session": "s", "kind": "tool_start", "call": tool_call("c3", "a", {})},
    ]
    rep = replay(events[:5])
    assert len(rep.conv) == 4 and rep.open_calls == []        # task + 1 reply + 2 results
    rep = replay(events)
    assert [(c["id"], started) for c, started in rep.open_calls] == [("c3", True), ("c4", False)]


def test_a_finished_run_replays_to_the_end_fingerprint(tmp_path):
    ws = copy_project(str(tmp_path / "w"))
    log = SessionLog(os.path.join(ws, ".agent", "sessions", "d.jsonl"), "d")
    replies = [ask("call_1", "view_file", {"path": ORDERS}),
               ask("call_2", "replace_text", add_help(ORDERS, REAL_LINE, "Help.")), ask("call_3", "run_tests", {}),
               answer("done")]
    result = run_agent("t", ScriptedToolModel(replies), precise_tools(ws), approve=yes, log=log)
    events, _ = read_events(log.path)
    rep = replay(events)
    assert result.stop == "done" and rep.finished
    assert fingerprint(rep.conv) == rep.end["fingerprint"] == fingerprint(result.conv.messages)
    assert len(rep.conv) == 8                                  # 1 task + 4 replies + 3 results


def test_the_events_come_in_order_and_a_declined_call_logs_a_result_but_no_tool_start(tmp_path):
    registry, counter = simple_registry()
    registry.tools["bump"].needs_ok = True
    log = SessionLog(str(tmp_path / "a.jsonl"), "a")
    run_agent("t", ScriptedToolModel([ask("c1", "bump", {}), answer("ok")]), registry, approve=lambda c: False, log=log)
    events, _ = read_events(log.path)
    assert kinds(events) == ["start", "reply", "tool_result", "reply", "end"] and counter["n"] == 0
    assert events[2]["result"]["is_error"]
    registry, counter = simple_registry()
    log = SessionLog(str(tmp_path / "b.jsonl"), "b")
    run_agent("t", ScriptedToolModel([ask("c1", "bump", {}), answer("ok")]), registry, log=log)
    assert kinds(read_events(log.path)[0]) == ["start", "reply", "tool_start", "tool_result", "reply", "end"]


def test_without_a_log_nothing_is_written_and_the_run_is_the_old_run(tmp_path):
    registry, counter = simple_registry()
    result = run_agent("t", ScriptedToolModel([ask("c1", "bump", {}), answer("ok")]), registry)
    assert result.stop == "done" and counter["n"] == 1 and list(tmp_path.iterdir()) == []


def test_scripted_model_with_start_k_returns_reply_k_plus_one_first():
    model = ScriptedToolModel([answer("one"), answer("two"), answer("three")], start=1)
    assert model.complete([], []).text == "two" and model.complete([], []).text == "three"


def test_summary_counts_open_calls_checkpoints_and_the_longest_repeat(tmp_path):
    log = SessionLog(str(tmp_path / "a.jsonl"), "a")
    log.append("start", task="t")
    call = tool_call("c0", "run_tests", {})
    for i in range(3):
        call = tool_call(f"c{i}", "run_tests", {})
        log.append("reply", step=i + 1, text="", tool_calls=[call])
        log.append("tool_start", step=i + 1, call=call)
        log.append("tool_result", step=i + 1, result={"role": "tool", "tool_call_id": f"c{i}", "content": "1 failed", "is_error": False})
    log.append("checkpoint", step=3)
    log.append("reply", step=4, text="", tool_calls=[tool_call("c9", "view_file", {"path": "x"})])
    s = summary(read_events(log.path)[0])
    assert (s["status"], s["replies"], s["results"], s["checkpoints"], s["longest_repeat"]) == ("interrupted", 4, 3, 1, 3)
    assert s["open"] == [("view_file", {"path": "x"}, False)]


def crash_and_resume(tmp_path, registry_factory, crash_step=1, script=None):
    """Run, crash in the tool at crash_step, then prepare a resume. Returns (registry, rep, resume, log path)."""
    script = script or [ask("c1", "bump", {"tag": "m1"}), answer("done")]
    path = str(tmp_path / "log.jsonl")
    registry, counter = registry_factory()
    with pytest.raises(Crash):
        run_agent("t", ScriptedToolModel(script), registry, log=SessionLog(path, "c"), crash_in_tool=crash_step, approve=yes)
    registry, counter2 = registry_factory(counter)
    rep, resume, lines, _ = prepare(str(tmp_path), path, registry)
    return registry, rep, resume, path, counter, script


def test_a_counting_tool_runs_once_across_run_crash_and_resume(tmp_path, crash):
    def factory(counter=None):
        def already(args):
            return args["tag"] in (counter["tags"] if counter and "tags" in counter else [])
        return simple_registry(counter, already=already)

    registry, rep, resume, path, counter, script = crash_and_resume(tmp_path, factory)
    assert counter["n"] == 1 and resume.open_calls[0][1] == "already_done"
    result = run_agent("t", ScriptedToolModel(script, start=len(rep.replies)), registry, log=SessionLog(path, "c"), resume=resume)
    assert result.stop == "done" and counter["n"] == 1         # the tool never ran a second time
    done = replay(read_events(path)[0])
    assert done.results["c1"]["content"] == "already applied (checked on resume)"


def test_a_call_that_never_started_runs_once_on_resume(tmp_path):
    path = str(tmp_path / "log.jsonl")
    log = SessionLog(path, "c")
    registry, counter = simple_registry()
    call = tool_call("c1", "bump", {"tag": "t"})
    log.append("start", task="t", system="")
    log.append("reply", step=1, text="", tool_calls=[call], stop_reason="tools")      # killed before tool_start
    rep, resume, _, _ = prepare(str(tmp_path), path, registry)
    assert resume.open_calls == [(call, "run")]
    run_agent("t", ScriptedToolModel([ask("c1", "bump", {"tag": "t"}), answer("ok")], start=1), registry,
              log=SessionLog(path, "c"), resume=resume)
    assert counter["n"] == 1


def test_an_in_doubt_idempotent_call_is_run_again(tmp_path, crash):
    registry, rep, resume, path, counter, script = crash_and_resume(tmp_path, lambda c=None: simple_registry(c, idempotent=True))
    assert resume.open_calls[0][1] == "rerun"
    run_agent("t", ScriptedToolModel(script, start=1), registry, log=SessionLog(path, "c"), resume=resume)
    assert counter["n"] == 2                                   # safe to repeat, so it was repeated


def test_an_in_doubt_call_with_no_check_stops_to_ask_a_person(tmp_path, crash):
    registry, rep, resume, path, counter, script = crash_and_resume(tmp_path, lambda c=None: simple_registry(c))
    assert resume.open_calls[0][1] == "ask"
    result = run_agent("t", ScriptedToolModel(script, start=1), registry, log=SessionLog(path, "c"), resume=resume)
    assert result.stop == "ask_a_person" and counter["n"] == 1
    assert "end" not in kinds(read_events(path)[0])


def test_settle_rules():
    done = Tool("t", "d", form({}, []), lambda: "x", already_done=lambda a: True)
    assert settle({"args": {}}, False, done) == "run"
    assert settle({"args": {}}, True, done) == "already_done"
    assert settle({"args": {}}, True, None) == "ask"
    assert settle({"args": {}}, True, Tool("r", "d", form({}, []), lambda: "x", idempotent=True)) == "rerun"
    assert settle({"args": {}}, True, Tool("n", "d", form({}, []), lambda: "x", already_done=lambda a: False)) == "run"


def edit_replies():
    return [ask("call_1", "view_file", {"path": ORDERS}),
            ask("call_2", "replace_text", add_help(ORDERS, REAL_LINE, "Help.")), ask("call_3", "run_tests", {}), answer("done")]


def hand_built_log(ws, path, applied, crash_fn=None):
    """A log whose last reply asks for the edit and whose tool_start is written; the edit is or is not on disk."""
    log = SessionLog(path, "e")
    registry = precise_tools(ws)
    registry.editor.on_seen = lambda p, d: log.append("seen", path=p, digest=d)
    view = tool_call("call_1", "view_file", {"path": ORDERS})
    edit = tool_call("call_2", "replace_text", edit_replies()[1].tool_calls[0]["args"])
    log.append("start", task="t", system="")
    log.append("reply", step=1, text="", tool_calls=[view], stop_reason="tools")
    log.append("tool_start", step=1, call=view)
    log.append("tool_result", step=1, result=registry.dispatch(view))
    log.append("reply", step=2, text="", tool_calls=[edit], stop_reason="tools")
    log.append("tool_start", step=2, call=edit)
    if applied:
        registry.dispatch(edit, yes)                           # the edit reached the disk; the result was never logged


def test_in_doubt_replace_text_already_applied_is_not_run_and_not_applied_is_run(tmp_path):
    for applied in (True, False):
        ws = copy_project(str(tmp_path / f"w{applied}"))
        path = os.path.join(ws, "log.jsonl")
        hand_built_log(ws, path, applied)
        registry = precise_tools(ws)
        rep, resume, _, _ = prepare(ws, path, registry)
        assert resume.open_calls[0][1] == ("already_done" if applied else "run")
        result = run_agent("t", ScriptedToolModel(edit_replies(), start=2), registry, log=SessionLog(path, "e"),
                           resume=resume, approve=yes, max_steps=20)
        with open(os.path.join(ws, ORDERS), encoding="utf-8") as f:
            assert f.read().count('"""Help."""') == 1          # applied exactly once either way
        assert result.stop == "done"
        assert replay(read_events(path)[0]).results["call_2"]["content"].startswith(
            "already applied" if applied else "changed one place")


def test_a_resume_that_forgets_the_seen_list_gets_you_have_not_viewed(tmp_path, crash):
    ws = copy_project(str(tmp_path / "w"))
    path = os.path.join(ws, "log.jsonl")
    log = SessionLog(path, "e")
    first = precise_tools(ws)
    first.editor.on_seen = lambda p, d: log.append("seen", path=p, digest=d)
    with pytest.raises(Crash):
        run_agent("t", ScriptedToolModel(edit_replies()), first, log=log, crash_in_tool=1, approve=yes)
    events, _ = read_events(path)
    rep = replay(events)
    naive = precise_tools(ws)                                  # the mistake: a new editor, nothing restored
    call = tool_call("x", "replace_text", edit_replies()[1].tool_calls[0]["args"])
    assert "you have not viewed shop/orders.py" in naive.dispatch(call, yes)["content"]
    fixed = precise_tools(ws)
    for p, d in rep.seen.items():
        fixed.editor.restore_seen(p, d)
    assert fixed.dispatch(call, yes)["content"].startswith("changed one place")


def run_help_everywhere(ws, log=None, crash_step=None):
    return run_agent("t", ScriptedToolModel(HELP_EVERYWHERE), precise_tools(ws), approve=yes, log=log, crash_in_tool=crash_step, max_steps=20)


def shop_texts(ws):
    return {n: open(os.path.join(ws, "shop", n), encoding="utf-8", newline="").read() for n in sorted(os.listdir(os.path.join(ws, "shop"))) if n.endswith(".py")}


def test_resume_with_the_seen_list_finishes_and_the_files_equal_an_uninterrupted_run(tmp_path, crash):
    clean = copy_project(str(tmp_path / "clean"))
    run_help_everywhere(clean)
    ws = copy_project(str(tmp_path / "killed"))
    path = os.path.join(ws, "log.jsonl")
    log = SessionLog(path, "k")
    registry = precise_tools(ws)
    registry.editor.on_seen = lambda p, d: log.append("seen", path=p, digest=d)
    with pytest.raises(Crash):
        run_agent("t", ScriptedToolModel(HELP_EVERYWHERE), registry, approve=yes, log=log, crash_in_tool=9)
    registry = precise_tools(ws)
    rep, resume, _, _ = prepare(ws, path, registry)
    log = SessionLog(path, "k")
    registry.editor.on_seen = lambda p, d: log.append("seen", path=p, digest=d)
    result = run_agent("t", ScriptedToolModel(HELP_EVERYWHERE, start=len(rep.replies)), registry, approve=yes, log=log, resume=resume, max_steps=20)
    assert result.stop == "done" and result.steps == 15
    assert shop_texts(ws) == shop_texts(clean)


def test_a_file_edited_while_the_agent_was_down_is_refused_after_resume(tmp_path, crash):
    ws = copy_project(str(tmp_path / "w"))
    path = os.path.join(ws, "log.jsonl")
    log = SessionLog(path, "e")
    registry = precise_tools(ws)
    registry.editor.on_seen = lambda p, d: log.append("seen", path=p, digest=d)
    with pytest.raises(Crash):
        run_agent("t", ScriptedToolModel(edit_replies()), registry, log=log, crash_in_tool=1, approve=yes)
    with open(os.path.join(ws, ORDERS), "a", encoding="utf-8") as f:
        f.write("\n# a person edited this while the agent was down\n")
    registry = precise_tools(ws)
    prepare(ws, path, registry)
    call = tool_call("x", "replace_text", edit_replies()[1].tool_calls[0]["args"])
    assert "has changed since you viewed it" in registry.dispatch(call, yes)["content"]
