"""Level 4: the context modules, one test for each way to go wrong."""
import json
import os
from pathlib import Path

import pytest

from agent.cli import PROJECT, copy_project, make_window, read_prompt
from agent.context.checks import needs_check, notes_check, pins_missing, stale_copies
from agent.context.clearing import ClearRule, clear_old_results, labels_for, stub
from agent.context.compact import careless_compact, compact
from agent.context.ledger import bar, definitions_size, ledger, size, total
from agent.context.prefix import PRICES, cache_units, layout, shared_start
from agent.context.window import Window, WindowFull
from agent.demo_edit import HELP_EVERYWHERE
from agent.providers.messages_style import MessagesStyle
from agent.providers.responses_style import ResponsesStyle
from examples._run4 import every_step, run_job, v4_policy

TEST_NAME = "test_partial_refund_rounds_to_nearest_cent"


@pytest.fixture(scope="module")
def v3():
    return run_job()


@pytest.fixture(scope="module")
def keep2():
    return run_job(clear=every_step(2))


@pytest.fixture(scope="module")
def keep3():
    return run_job(clear=every_step(3))


@pytest.fixture(scope="module")
def v4():
    return run_job(policy=v4_policy)


# --- the ledger

def test_ledger_categories_add_up_and_match_video_three(v3):
    window = v3["window"]
    request = window.requests[-1]
    rows = ledger(request, window.tools)
    assert total(rows) == sum(size(m) for m in request) + definitions_size(window.tools)
    assert sum(size(m) for m in request) == 9_744          # Video 3's number
    assert definitions_size(window.tools) == 3_761
    assert total(rows) == 13_505
    assert "13,505" in bar(rows)


def test_ledger_splits_results_by_tool(v3):
    rows = dict(ledger(v3["window"].requests[-1], v3["window"].tools))
    assert rows["results of view_file"] == 6_016
    assert rows["results of search_text"] == 636
    assert rows["the task"] == 41


def test_ledger_has_no_system_row_without_a_system_prompt(v3):
    names = [name for name, _ in ledger(v3["window"].requests[-1], v3["window"].tools)]
    assert "system prompt" not in names
    withsystem = ledger([{"role": "system", "content": "Be brief."}], [])
    assert withsystem == [("system prompt", 9)]


# --- the shared start and the cache arithmetic

def test_identical_layouts_share_everything_and_a_new_first_character_shares_nothing():
    assert shared_start("abcdef", "abcdef") == 6
    assert shared_start("abcdef", "xbcdef") == 0
    assert shared_start("abc", "abcdef") == 3


def test_an_append_only_history_shares_the_whole_previous_request(v3):
    window = v3["window"]
    layouts = [layout(q, window.tools) for q in window.requests]
    for before, after in zip(layouts, layouts[1:]):
        assert shared_start(before, after) == len(before)


def test_layout_is_the_ledger_total_plus_its_labels(v3):
    from agent.context.prefix import label_count
    window = v3["window"]
    request = window.requests[-1]
    text = layout(request, window.tools)
    labels = len(text) - total(ledger(request, window.tools))
    assert label_count(request, window.tools) == len(window.tools) + len(request)
    assert labels > 0 and labels < 500


def test_a_timestamp_in_the_system_prompt_breaks_right_after_the_tools():
    tools = [{"name": "a", "description": "x"}, {"name": "b", "description": "y"}]
    first = [{"role": "system", "content": "Be brief."}, {"role": "user", "content": "hi"}]
    second = [{"role": "system", "content": "Time 14:03\nBe brief."}, {"role": "user", "content": "hi"}]
    tools_part = layout([], tools)
    assert shared_start(layout(first, tools), layout(second, tools)) == len(tools_part) + len("[system] ")


def test_reordered_tools_break_inside_the_tools():
    tools = [{"name": "a", "description": "x"}, {"name": "b", "description": "y"}]
    request = [{"role": "user", "content": "hi"}]
    assert shared_start(layout(request, tools), layout(request, tools[::-1])) < len(layout([], tools)) // 2


def test_a_prefix_under_the_minimum_is_not_counted_as_cached():
    rows = [(1000, 0), (1000, 900)]
    assert cache_units(rows, 2, 0.5, 5000) == (2000, 2000)          # too short: 1 per character
    assert cache_units(rows, 2, 0.5, 950) == (2000, 2000 + 2000)    # 900 shared is under 950: all written
    assert cache_units(rows, 2, 0.5, 500) == (2000, 2000 + 100 * 2 + 900 * 0.5)


def test_multipliers_of_one_give_the_plain_total(v3):
    from examples._run4 import fresh_total
    rows, _ = fresh_total(v3)
    plain = sum(length for length, _ in rows)
    assert cache_units(rows, 1, 1, 100) == (plain, plain)


def test_an_unread_price_gives_no_number():
    assert cache_units([(100, 0)], None, 0.1, 10) is None
    assert PRICES["write_5m"] == 1.25 and PRICES["read"] == 0.1 and PRICES["date_read"] == "21 Dec 2026"


# --- clearing

def small_history():
    calls = [{"id": f"c{i}", "name": "view_file", "args": {"path": f"shop/f{i}.py"}} for i in range(4)]
    messages = [{"role": "user", "content": "task"}]
    for call in calls:
        messages.append({"role": "assistant", "content": "", "tool_calls": [call]})
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": "x" * 500, "is_error": False})
    return messages


def test_the_newest_results_are_untouched_and_the_oldest_are_cleared_first():
    messages = small_history()
    cleared = clear_old_results(messages, 2, labels_for(messages))
    results = [m["content"] for m in messages if m["role"] == "tool"]
    assert cleared == 2
    assert results[0].startswith("[cleared") and results[1].startswith("[cleared")
    assert results[2] == "x" * 500 and results[3] == "x" * 500


def test_a_stub_names_the_tool_the_input_the_size_and_how_to_get_it_back():
    messages = small_history()
    clear_old_results(messages, 3, labels_for(messages))
    text = [m["content"] for m in messages if m["role"] == "tool"][0]
    assert text == stub("view_file", "shop/f0.py", 500)
    assert "view_file" in text and "shop/f0.py" in text and "500" in text and "Call it again" in text


def test_clearing_keeps_every_call_paired_with_its_result(keep2):
    window = keep2["window"]
    for body in (MessagesStyle().to_request(window.requests[-1], window.tools),
                 ResponsesStyle().to_request(window.requests[-1], window.tools)):
        text = json.dumps(body)
        for number in range(1, 15):
            assert f"call_{number}" in text


def test_nothing_happens_below_the_high_mark_and_one_batch_goes_under_the_low_mark():
    messages = small_history()
    rule = ClearRule(10_000, 1_000, 1)
    assert rule.apply(messages, lambda: sum(size(m) for m in messages)) is None
    rule = ClearRule(1_500, 1_200, 1)
    cleared, before, after = rule.apply(messages, lambda: sum(size(m) for m in messages))
    assert before > 1_500 and after <= 1_200 and cleared >= 1
    assert rule.apply(messages, lambda: sum(size(m) for m in messages)) is None   # leave it alone now


def test_pinned_results_are_never_cleared():
    messages = small_history()
    clear_old_results(messages, 0, labels_for(messages), pinned={"c0"})
    results = [m["content"] for m in messages if m["role"] == "tool"]
    assert results[0] == "x" * 500 and all(r.startswith("[cleared") for r in results[1:])


def test_batched_clearing_is_one_event_per_batch_not_one_per_step(v4):
    kinds = [e["kind"] for e in v4["window"].events]
    assert kinds.count("clear") <= 2 and len(v4["window"].events) <= 5


# --- the checks

def test_keep_two_fails_at_step_ten_and_keep_three_passes(keep2, keep3, v3):
    assert [(step, path) for step, path, _ in keep2["needs"]] == [(10, "shop/orders.py")]
    assert "def place_order(cart: Cart" in keep2["needs"][0][2]
    assert keep3["needs"] == [] and v3["needs"] == []


def test_a_pasted_copy_goes_stale_after_an_edit(tmp_path):
    work = copy_project(str(tmp_path / "w"))
    path = os.path.join(work, "shop", "cart.py")
    original = Path(path).read_text(encoding="utf-8")
    assert stale_copies({"shop/cart.py": original}, work) == []
    Path(path).write_text(original.replace("def add", "def add  # edited"), encoding="utf-8")
    assert stale_copies({"shop/cart.py": original}, work) == ["shop/cart.py"]


def test_the_notes_check_fails_on_test_and_passes_on_tests(tmp_path):
    work = copy_project(str(tmp_path / "w"))
    notes = read_prompt("shop_notes.md")
    assert notes_check(notes, work) == []
    assert notes_check(notes.replace("`tests/shop/`", "`test/shop/`"), work) == ["test/shop/"]


# --- compaction

def history_after(steps):
    return run_job(max_steps=steps)["result"].conv.messages


@pytest.fixture(scope="module")
def twelve():
    return history_after(12)


def test_compaction_keeps_the_goal_and_the_failing_test_name(twelve):
    new = compact(twelve, keep_tail=6)
    assert new[0]["content"].startswith(twelve[0]["content"])
    assert pins_missing(new, [twelve[0]["content"], TEST_NAME]) == []


def test_compacted_history_has_no_orphan_results_and_valid_roles(twelve):
    new = compact(twelve, keep_tail=6)
    assert new[1]["role"] == "assistant"
    ids = set()
    for message in new:
        for call in message.get("tool_calls", []):
            ids.add(call["id"])
        if message["role"] == "tool":
            assert message["tool_call_id"] in ids
    for body in (MessagesStyle().to_request(new, []), ResponsesStyle().to_request(new, [])):
        assert body
    assert [m["role"] for m in new[:2]] == ["user", "assistant"]


def test_compaction_makes_the_history_smaller(twelve):
    new = compact(twelve, keep_tail=6)
    assert sum(size(m) for m in new) < sum(size(m) for m in twelve) / 2


def test_a_second_compaction_keeps_the_goal_once_and_the_edit_count(twelve):
    once = compact(twelve, keep_tail=6)
    twice = compact(once + twelve[-2:], keep_tail=2)
    assert twice[0]["content"].count("[Notes so far") == 1
    assert twice[0]["content"].startswith(twelve[0]["content"])


def test_the_careless_summary_loses_the_failing_test_name(twelve):
    careless = careless_compact(twelve, keep_tail=6)
    assert "1 failed, 5 passed" in careless[0]["content"]
    assert TEST_NAME in pins_missing(careless, [TEST_NAME])        # the trap stays documented


# --- the window policy

def test_without_a_window_the_level_three_numbers_are_unchanged(v3):
    assert sum(size(m) for q in v3["window"].requests for m in q) == 66_922
    assert [size(m) for m in v3["window"].requests[0]] == [41]


def test_the_video_three_setup_stops_at_request_fifteen_in_a_12000_window():
    run = run_job(limit=12_000)
    assert run["result"].stop == "window_full" and run["result"].steps == 15
    with pytest.raises(WindowFull):
        window = run["window"]
        window.check(window.requests[-1], window.tools)


def test_the_policy_fits_and_finishes_with_the_same_answer(v4, v3):
    assert v4["result"].stop == "done" and v4["result"].steps == 15
    assert max(v4["sizes"]) <= 12_000 < max(v3["sizes"])
    assert v4["needs"] == []


def test_between_events_the_requests_only_grow_at_the_end(v4):
    window = v4["window"]
    event_steps = {e["step"] for e in window.events}
    layouts = [layout(q, window.tools) for q in window.requests]
    for number in range(2, len(layouts) + 1):
        if number not in event_steps:
            assert layouts[number - 1].startswith(layouts[number - 2])


def test_the_event_list_records_every_clear_and_compact(v4):
    events = v4["window"].events
    assert {e["kind"] for e in events} == {"clear", "compact"}
    assert all(e["after"] < e["before"] for e in events)


def test_the_map_is_short_true_and_copied_into_each_workspace_as_agents_md(tmp_path):
    system, notes = read_prompt("system.md"), read_prompt("shop_notes.md")
    assert len(system) + len(notes) < 1_500
    work = copy_project(str(tmp_path / "w"))
    assert Path(work, "AGENTS.md").read_text(encoding="utf-8").strip() == notes
    assert notes_check(notes, work) == []
    assert not (Path(PROJECT) / "AGENTS.md").exists()          # D2: none inside example-shop
    assert make_window(work).system_text == system + "\n\n" + notes
