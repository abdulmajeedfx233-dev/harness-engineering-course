"""Level 6, the loop guard: count the steps that brought nothing new."""
from agent.control.loopguard import Guard, plain
from agent.control.stop import Say, Stop
from level6_helpers import call, result

CHANGING = {"edit"}


def feed(guard, rows):
    """rows: (name, args, content) per step. Returns the guard's answer after each step."""
    answers = []
    for step, (name, args, content) in enumerate(rows, start=1):
        answers.append(guard.look(step, [call(name, args)], [result(content)]))
    return answers


def first(answers, kind):
    """The step number (from 1) where the guard first told (Say) or stopped (Stop)."""
    return next(i for i, a in enumerate(answers, start=1) if isinstance(a, kind))


def test_the_same_call_is_told_after_step_3_and_stopped_after_step_6():
    answers = feed(Guard(CHANGING), [("look", {"what": "a"}, "same")] * 6)
    assert first(answers, Say) == 3 and first(answers, Stop) == 6
    assert "Nothing new in the last 2 steps: look gave the same result as in step 1" in answers[2].text
    assert answers[5].reason == "no_progress"


def test_view_a_view_b_view_a_view_b_is_told_after_4_and_stopped_after_7():
    a, b = ("look", {"what": "a"}, "A text"), ("look", {"what": "b"}, "B text")
    answers = feed(Guard(CHANGING), [a, b] * 4)
    assert first(answers, Say) == 4 and first(answers, Stop) == 7


def test_edit_test_undo_test_is_told_after_8_and_stopped_after_11():
    cycle = [("edit", {"text": "x"}, "changed x"), ("look", {"what": "tests"}, "1 failed"),
             ("edit", {"text": "undo x"}, "changed back"), ("look", {"what": "tests"}, "2 failed")]
    answers = feed(Guard(CHANGING), cycle * 3)
    assert first(answers, Say) == 8 and first(answers, Stop) == 11


def test_edit_then_test_then_edit_then_test_with_new_edits_is_left_alone():
    rows = []
    for n in range(1, 8):
        rows += [("edit", {"text": f"try {n}"}, f"changed try {n}"), ("look", {"what": "tests"}, "1 failed")]
    assert all(a is None for a in feed(Guard(CHANGING), rows))


def test_the_same_answer_after_an_edit_is_new():
    guard = Guard(CHANGING)
    rows = [("look", {"what": "a"}, "same"), ("edit", {"text": "e"}, "changed e"), ("look", {"what": "a"}, "same")]
    feed(guard, rows)
    assert guard.quiet == 0                       # the third step asked a new question


def test_a_failed_edit_does_not_clear_what_was_seen():
    guard = Guard(CHANGING)
    guard.look(1, [call("look", {"what": "a"})], [result("same")])
    guard.look(2, [call("edit", {"text": "e"})], [result("edit failed", is_error=True)])
    guard.look(3, [call("look", {"what": "a"})], [result("same")])
    assert guard.quiet == 1                        # still a repeat: the edit never happened


def test_a_duration_a_date_or_an_address_is_not_news():
    one = "1 failed, 6 passed in 1.17s (0:00:01) on 2026-12-21 at 0x7f3a10"
    two = "1 failed, 6 passed in 2.28s (0:00:02) on 2026-12-22 at 0x9b2c44"
    assert plain(one) == plain(two)
    guard = Guard(CHANGING)
    answers = feed(guard, [("look", {"what": "t"}, one), ("look", {"what": "t"}, two)])
    assert guard.quiet == 1 and answers == [None, None]


def test_a_changed_count_is_news():
    assert plain("1 failed, 6 passed") != plain("2 failed, 5 passed")
    assert plain("coverage 80%") != plain("coverage 85%")
    guard = Guard(CHANGING)
    feed(guard, [("look", {"what": "t"}, "1 failed in 1.0s"), ("look", {"what": "t"}, "2 failed in 1.0s")])
    assert guard.quiet == 0


def test_with_the_mask_off_a_changing_duration_is_news():
    guard = Guard(CHANGING, mask=False)
    feed(guard, [("look", {"what": "t"}, "1 failed in 1.0s"), ("look", {"what": "t"}, "1 failed in 1.1s")])
    assert guard.quiet == 0


def test_a_waits_tool_never_trips_the_guard():
    guard = Guard(CHANGING, waits={"look"})
    assert all(a is None for a in feed(guard, [("look", {"what": "job"}, "still running")] * 12))
    assert guard.quiet == 0


def test_one_new_call_of_two_makes_the_step_new():
    guard = Guard(CHANGING)
    guard.look(1, [call("look", {"what": "a"}, "c1")], [result("A", call_id="c1")])
    both = guard.look(2, [call("look", {"what": "a"}, "c1"), call("look", {"what": "b"}, "c2")],
                      [result("A", call_id="c1"), result("B", call_id="c2")])
    assert both is None and guard.quiet == 0
    assert guard.look(3, [call("look", {"what": "b"})], [result("B")]) is None and guard.quiet == 1


def test_tell_and_stop_points_are_settings():
    answers = feed(Guard(CHANGING, tell_at=1, stop_at=2), [("look", {"what": "a"}, "same")] * 3)
    assert first(answers, Say) == 2 and first(answers, Stop) == 3
