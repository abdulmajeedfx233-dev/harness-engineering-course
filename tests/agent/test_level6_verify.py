"""Level 6, who says done: a check that is not the model, and the five ways the check can let us down."""
import os

import pytest

from agent.control import verify
from agent.control.stop import Say, Stop
from agent.control.verify import CANNOT_TELL, FAIL, PASS, Verifier
from agent.memory import tasks
from level6_helpers import FakeClock

NODE = "tests/shop/test_refunds.py::test_it"
FAILING = "E       assert Decimal('17.57') == Decimal('17.58')\nE        +  where ..."
FEATURE = {"id": "F2", "title": "A partial refund rounds", "check": NODE}


class FakeRun:
    """A check runner that returns prepared (code, output) pairs and counts its calls."""

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, ws, node, timeout):
        self.calls.append((node, timeout))
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


def fake_state(*failing_sets):
    """A fake test_state: the first call is the start; later calls answer in order, the last one repeats."""
    sets = list(failing_sets)
    return lambda ws: ("fake", set(sets.pop(0) if len(sets) > 1 else sets[0]))


@pytest.fixture
def ws(tmp_path):
    test_file = tmp_path / "tests" / "shop" / "test_refunds.py"
    test_file.parent.mkdir(parents=True)
    test_file.write_text("def test_it():\n    assert True\n")
    (tmp_path / "features.json").write_text("[]")
    return str(tmp_path)


@pytest.fixture
def marked(monkeypatch):
    done = []
    monkeypatch.setattr(tasks, "mark", lambda ws, fid: done.append(fid) or ("passing", "ok"))
    return done


def make(ws, run, tests=None, **kwargs):
    return Verifier(ws, FEATURE, run=run, tests=tests or fake_state({"X"}), **kwargs)


def test_a_pass_lets_the_run_finish_and_marks_the_feature(ws, marked):
    v = make(ws, FakeRun((1, FAILING), (0, "1 passed")))
    assert v.start() is None
    assert v.on_done("Done.") is None and marked == ["F2"]
    assert v.last.state == PASS


def test_a_fail_goes_back_with_the_first_failing_line(ws, marked):
    v = make(ws, FakeRun((1, FAILING)))
    v.start()
    move = v.on_done("Done.")
    assert isinstance(move, Say) and marked == []
    assert move.text == ("[harness] Not done yet. The check for F2 failed: assert Decimal('17.57') == "
                         "Decimal('17.58'). Fix that, then say done again. (refusal 1 of 2)")


def test_the_third_false_done_stops_the_run(ws):
    v = make(ws, FakeRun((1, FAILING)))
    v.start()
    first, second, third = v.on_done("Done."), v.on_done("Done."), v.on_done("Done.")
    assert first.text.endswith("(refusal 1 of 2)") and second.text.endswith("(refusal 2 of 2)")
    assert isinstance(third, Stop) and third.reason == "not_verified"


def test_a_new_failure_elsewhere_fails_but_an_old_one_does_not(ws, marked):
    old = make(ws, FakeRun((1, FAILING), (0, "ok")), fake_state({"A"}, {"A"}))
    old.start()
    assert old.verdict().state == PASS                           # A failed at the start too
    new = make(ws, FakeRun((1, FAILING), (0, "ok")), fake_state({"A"}, {"A", "B::broken"}))
    new.start()
    verdict = new.verdict()
    assert verdict.state == FAIL and "1 tests that passed at the start fail now: broken" in verdict.evidence


def test_a_check_broken_at_the_start_stops_before_any_model_call(ws):
    v = make(ws, FakeRun((4, "ERROR: usage")))
    move = v.start()
    assert isinstance(move, Stop) and move.reason == "check_broken" and "cannot run" in move.text


def test_a_check_that_ran_at_the_start_and_cannot_run_now_is_a_fail(ws):
    v = make(ws, FakeRun((1, FAILING), (4, "ERROR: broken line in shop/refunds.py")))
    v.start()
    verdict = v.verdict()
    assert verdict.state == FAIL and verdict.evidence.startswith("the check ran at the start and cannot run now")


def test_a_timeout_is_tried_twice_then_the_run_stops(ws):
    run = FakeRun((1, FAILING), ("timeout", ""))
    v = make(ws, run)
    v.start()
    move = v.on_done("Done.")
    assert len(run.calls) == 3                                   # the start, then two tries
    assert isinstance(move, Stop) and move.reason == "check_broken"


def test_one_timeout_and_then_an_answer_is_not_a_problem(ws):
    v = make(ws, FakeRun((1, FAILING), ("timeout", ""), (0, "ok")))
    v.start()
    assert v.verdict().state == PASS


def test_the_time_limit_is_ten_times_the_first_run_and_never_under_30_seconds(ws):
    clock = FakeClock()

    def slow(ws_, node, timeout):
        clock.tick(5)
        return 1, FAILING
    v = Verifier(ws, FEATURE, run=slow, tests=fake_state(set()), clock=clock)
    v.start()
    assert v.limit == 50
    clock2 = FakeClock()
    v2 = Verifier(ws, FEATURE, run=lambda w, n, t: (1, FAILING), tests=fake_state(set()), clock=clock2)
    v2.start()
    assert v2.limit == 30


def test_an_edited_check_asks_a_person(ws, marked):
    v = make(ws, FakeRun((1, FAILING), (0, "7 passed")))
    v.start()
    path = os.path.join(ws, "tests", "shop", "test_refunds.py")
    with open(path, "a", encoding="utf-8") as f:
        f.write("# expected value changed\n")
    move = v.on_done("Done.")
    assert isinstance(move, Stop) and move.reason == "needs_person" and "changed since the start" in move.text
    assert marked == []                                          # "7 passed" counted for nothing


def test_no_check_at_all_asks_a_person_and_does_not_block_the_start(ws):
    feature = {"id": "F6", "title": "clear error", "check": "tests/shop/test_catalog.py::test_x"}
    v = Verifier(ws, feature, run=FakeRun((0, "")), tests=fake_state(set()))
    assert v.start() is None and "no check exists for F6" in v.note
    move = v.on_done("Done.")
    assert isinstance(move, Stop) and move.reason == "needs_person"


def test_without_a_feature_the_goal_is_no_new_failing_test(ws):
    v = Verifier(ws, None, tests=fake_state({"A"}, {"A", "B"}))
    assert v.start() is None
    verdict = v.verdict()
    assert verdict.state == FAIL and "tests that passed at the start fail now" in verdict.evidence


def test_run_node_reads_the_help_text_check_in_code(tmp_path):
    (tmp_path / "shop").mkdir()
    (tmp_path / "shop" / "a.py").write_text("def f():\n    return 1\n")
    code, output = verify.run_node(str(tmp_path), "help-text", 5)
    assert code == 1 and "E  shop/a.py:f has no help text" in output
