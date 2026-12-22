"""Level 6, the four meters and the one rule: a step may start only if two would fit."""
import pytest

from agent.control.control import Control
from agent.control.policy import Limits, Meter, request_tokens
from agent.loop import run_agent
from agent.messages import Conversation
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import ToolReply, tool_call
from level6_helpers import FakeClock, toolset

TASK = [{"role": "user", "content": "x" * 300}]      # 100 tokens by the divide-by-three rule
yes = lambda call: True  # noqa: E731


def test_money_without_a_price_is_refused():
    with pytest.raises(ValueError, match="no dated price: give --price IN,OUT"):
        Limits(money=1.0)
    assert Limits(money=1.0, price=(1.0, 5.0)).money == 1.0


def test_a_request_costs_the_ledger_total_over_three():
    assert request_tokens(TASK, []) == 100
    assert request_tokens(TASK, [{"name": "t"}]) == request_tokens(TASK, []) + 5   # the definition counts too


def test_twenty_steps_give_nineteen_working_steps():
    meter = Meter(Limits(steps=20))
    verdicts = [meter.room(step, TASK, [])[0] for step in range(1, 22)]
    assert verdicts[:19] == ["go"] * 19          # steps 1 to 19 do the work
    assert verdicts[19] == "land"               # step 20 is the goodbye
    assert verdicts[20] == "stop"               # a 21st would not even fit one


def test_tokens_go_land_and_stop_at_the_exact_edge():
    meter = Meter(Limits(tokens=1000))
    each = request_tokens(TASK, []) + 200       # this request, plus the reply we keep room for
    for left, want in ((2 * each, "go"), (2 * each - 1, "land"), (each, "land"), (each - 1, "stop")):
        meter.budget.spent = 1000 - left
        assert meter.room(1, TASK, [])[0] == want, left


def test_seconds_use_the_longest_step_and_a_fake_clock():
    clock = FakeClock()
    meter = Meter(Limits(seconds=10), clock)
    meter.begin()
    clock.tick(3)
    meter.step_done()                           # the longest step so far: 3 seconds
    assert meter.longest == 3
    clock.tick(1)                               # 4 seconds used, 6 left = two steps: go
    assert meter.room(2, TASK, [])[0] == "go"
    clock.tick(1)                               # 5 used, 5 left: one step fits, two do not
    assert meter.room(2, TASK, [])[0] == "land"
    clock.tick(3)                               # 8 used, 2 left: not even one
    assert meter.room(2, TASK, []) == ("stop", "seconds")


def test_money_is_tokens_times_a_typed_price():
    meter = Meter(Limits(money=0.01, price=(10.0, 20.0)))
    row = {g[0]: g for g in meter.gauges(1, TASK, [])}["money"]
    assert row[2] == pytest.approx((100 * 10.0 + 200 * 20.0) / 1_000_000)   # one step: request in, reserve out
    meter.record(100, ToolReply("", [], usage={"input_tokens": 100, "output_tokens": 10}))
    assert meter.money == pytest.approx((100 * 10.0 + 10 * 20.0) / 1_000_000)


def test_real_usage_beats_the_estimate():
    meter = Meter(Limits(tokens=1000))
    meter.record(999, ToolReply("hello", [], usage={"input_tokens": 120, "output_tokens": 30}))
    assert meter.budget.spent == 150 and meter.real
    meter.record(90, ToolReply("x" * 28, []))   # no usage: the estimate, 90 + 10 ("[]" counts too)
    assert meter.budget.spent == 250 and "estimate" in Meter(Limits()).spent_text(1)


def test_a_limit_too_small_for_one_step_makes_no_call():
    conv = Conversation()
    conv.add("user", "x" * 300)
    control = Control(Meter(Limits(tokens=50)))
    move = control.before_step(1, conv, [])
    assert move.reason == "out_of_budget" and move.text.startswith("limit too small: one step needs about 300")
    model = ScriptedToolModel([answer("never asked")])
    result = run_agent("x" * 300, model, toolset(), control=Control(Meter(Limits(tokens=50))))
    assert model.calls == [] and result.stop == "out_of_budget" and result.steps == 0


def test_the_fake_clock_ends_a_run_with_a_goodbye():
    clock = FakeClock()
    registry = toolset(clock, wait=4)
    replies = [ask(f"call_{i}", "work", {}) for i in range(1, 8)] + [answer("bye")]
    control = Control(Meter(Limits(seconds=10), clock))
    result = run_agent("do the work", ScriptedToolModel(replies), registry, max_steps=20, control=control)
    assert result.stop == "out_of_budget" and result.steps == 2      # one step of work (4 s), then the goodbye
    assert any("Time to wrap up" in m["content"] for m in result.conv.messages if m["role"] == "user")
    assert result.report.spent.startswith("steps 2")


def test_the_wrap_up_call_runs_no_tool():
    ran = []
    registry = toolset()
    registry.tools["look"].func = lambda what: ran.append(what) or "looked"
    replies = [ask(f"call_{i}", "look", {"what": f"w{i}"}) for i in range(1, 6)]
    result = run_agent("go", ScriptedToolModel(replies), registry, max_steps=3, control=Control(Meter(Limits(steps=3))))
    assert ran == ["w1", "w2"] and result.steps == 3 and result.stop == "out_of_budget"
    assert result.conv.messages[-1]["tool_calls"][0]["name"] == "look"   # asked for, never run
