"""Level 7: a graph that saves after every node, and one budget shared by threads."""
import os
import threading

import pytest

from agent.control.control import Control
from agent.control.policy import Limits
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import ToolReply
from agent.workflows.graph import END, Graph, TooManyNodes
from agent.workflows.shared import OutOfBudget, SharedMeter
from agent.workflows.step import ask_once
from level6_helpers import toolset


class Crash(Exception):
    """Stands in for a process that dies inside a node."""


def pile_graph(path, events, crash_at=None):
    def label(state):
        name = state["pile"][0]
        events.append(("label", name))              # the call is paid for here
        if name == crash_at:
            raise Crash()
        return {"picked": name}

    def file(state):
        events.append(("file", state["pile"][0]))
        return {"pile": state["pile"][1:], "filed": state["filed"] + 1}

    edges = {"label": "file", "file": lambda state: "label" if state["pile"] else END}
    return Graph({"label": label, "file": file}, edges, "label", str(path))


START = {"pile": [f"T-{n:02d}" for n in range(1, 21)], "filed": 0}


def test_a_crash_inside_a_node_then_21_calls_in_all_for_20_tickets(tmp_path):
    events = []
    with pytest.raises(Crash):
        pile_graph(tmp_path / "state.json", events, crash_at="T-13").run(START)
    state = pile_graph(tmp_path / "state.json", events).run(START)
    assert state["filed"] == 20
    assert sum(1 for kind, _ in events if kind == "label") == 21


def test_no_finished_node_runs_again(tmp_path):
    events = []
    with pytest.raises(Crash):
        pile_graph(tmp_path / "state.json", events, crash_at="T-13").run(START)
    pile_graph(tmp_path / "state.json", events).run(START)
    assert events.count(("file", "T-12")) == 1 and events.count(("label", "T-12")) == 1
    assert events.count(("label", "T-13")) == 2           # the interrupted node starts again
    assert events.count(("file", "T-13")) == 1


def test_an_edge_that_never_ends_hits_max_nodes(tmp_path):
    ran = []
    nodes = {"a": lambda state: ran.append(1) or {}}
    graph = Graph(nodes, {"a": "a"}, "a", str(tmp_path / "s.json"))
    with pytest.raises(TooManyNodes):
        graph.run({}, max_nodes=5)
    assert len(ran) == 5


def test_half_a_file_beside_the_real_one_does_no_harm(tmp_path):
    path = tmp_path / "state.json"
    events = []
    with pytest.raises(Crash):
        pile_graph(path, events, crash_at="T-05").run(START)
    with open(str(path) + ".part", "w", encoding="utf-8") as f:
        f.write('{"next": "la')                           # a save that died half way
    state = pile_graph(path, events).run(START)
    assert state["filed"] == 20 and os.path.exists(path)


REQUEST = [{"role": "user", "content": "x" * 150}]       # 50 tokens, so room for 250 is held
REPLY = ToolReply("y" * 594)                              # 199 tokens: inside the 200 reserve


def test_eight_held_calls_never_pass_the_limit():
    meter, together = SharedMeter(Limits(tokens=1000)), threading.Barrier(8)
    went, refused = [], []

    def call():
        together.wait()
        try:
            need = meter.hold(REQUEST)
        except OutOfBudget:
            return refused.append(1)
        meter.settle(need, REPLY)
        went.append(1)
    threads = [threading.Thread(target=call) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert (len(went), len(refused), meter.budget.spent, meter.held) == (4, 4, 996, 0)


def test_a_refusal_makes_no_call():
    model = ScriptedToolModel([answer("ok")] * 9)
    meter = SharedMeter(Limits(tokens=300))
    ask_once(model, "x" * 150, meter)                     # holds 250, spends 52
    with pytest.raises(OutOfBudget):
        ask_once(model, "x" * 150, meter)                 # needs 250, 248 are left
    assert len(model.calls) == 1


def test_settle_gives_back_what_was_not_used():
    meter = SharedMeter(Limits(tokens=1000))
    need = meter.hold(REQUEST)
    assert (need, meter.held) == (250, 250)
    meter.settle(need, ToolReply("ok"))
    assert (meter.held, meter.budget.spent) == (0, 52)    # 50 sent + 2 written
    need = meter.hold(REQUEST)
    meter.settle(need, None)                              # a call that failed: nothing used
    assert (meter.held, meter.budget.spent) == (0, 52)


def run_looking(meter):
    replies = [ask(f"c{n}", "look", {"what": f"thing {n}"}) for n in range(1, 60)]
    control = Control(meter, say=lambda line: None)
    return run_agent("Look around.", ScriptedToolModel(replies), toolset(), max_steps=50,
                     control=control)


def test_an_agent_on_the_same_meter_lands_earlier_when_others_have_spent():
    alone = run_looking(SharedMeter(Limits(tokens=3000)))
    meter = SharedMeter(Limits(tokens=3000))
    meter.record(1500, ToolReply(""))                     # the labels and drafts came first
    after_others = run_looking(meter)
    assert alone.stop == after_others.stop == "out_of_budget"
    assert after_others.steps < alone.steps
