"""Level 8: teams of helpers. Stand-in models; the audited repository is the frozen copy."""
import os
import shutil
import subprocess

import pytest

from agent.control.policy import Limits
from agent.demo_team import GOAL, audit_worker, worker
from agent.loop import run_agent
from agent.providers.reactive import RuleModel
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.team.brief import Brief, brief_text, pack, problems_with
from agent.team.handoff import Desk, take_over, transfer_tool
from agent.team.merge import check
from agent.team.spawn import ROLE, Team, sent, short, spawn_many_tool, spawn_tool
from agent.team.share import Slice
from agent.tools.registry import Registry
from agent.workflows.shared import SharedMeter
from examples import lost_edit, manager_or_handoff, needs_order, one_cent_apart
from examples._frozen import TAG, frozen, python_files, read
from examples.answer_key import places

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="module")
def root():
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    return frozen()


def team_for(root, model_for=None, limit=200_000, **more):
    models = []

    def make(brief):
        models.append(RuleModel([], audit_worker))
        return models[-1]
    team = Team(root, model_for or make, SharedMeter(Limits(tokens=limit)), **more)
    team.models = models
    return team


def test_no_file_that_existed_at_video_07_has_changed():
    """One git command shows Level 8 only adds files (README apart). Needs the tag."""
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    tag = subprocess.run(["git", "rev-parse", "-q", "--verify", "refs/tags/" + TAG],
                         cwd=ROOT, capture_output=True, text=True)
    if tag.returncode != 0:
        pytest.skip("the tag " + TAG + " does not exist")
    done = subprocess.run(["git", "diff", "--name-only", "--diff-filter=MD", TAG], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8")
    changed = [n for n in done.stdout.split() if n.split("/")[0] in
               ("agent", "shop", "examples", "tests")]
    assert changed == []


def test_the_frozen_copy_counts_205_files_and_523633_characters(root):
    files = python_files(root)
    assert len(files) == 205
    assert sum(len(read(root, p)) for p in files) == 523_633


def test_the_answer_key_finds_29_places_in_23_files(root):
    found = places(root)
    assert len(found) == 29 and len({p for p, _, _ in found}) == 23
    assert ("shop/refunds.py", 18, "quantize") in found


def test_a_brief_has_four_lines_and_a_refusal_when_files_are_missing():
    text = brief_text(Brief("find it", ["shop/refunds.py"]), 10)
    assert text.split("\n")[0] == "GOAL: find it"
    assert text.split("\n")[1].startswith("FILES (these and no others")
    assert "ANSWER:" in text and "LIMITS: at most 10 steps" in text
    assert "FILES" in problems_with(Brief("find it", []))
    assert "goal" in problems_with(Brief(" ", ["a.py"]))


def test_pack_puts_whole_files_in_groups_that_fit():
    assert pack([("a", 5), ("b", 4), ("c", 6), ("d", 1)], 10) == [["a", "b"], ["c", "d"]]
    assert pack([("big", 50)], 10) == [["big"]]


def test_a_workers_first_request_holds_only_its_role_tools_and_brief(root):
    team = team_for(root)
    brief = Brief(GOAL, ["shop/refunds.py"])
    team.hire(brief)
    first = team.models[0].calls[0]
    assert [m["role"] for m in first] == ["system", "user"]
    assert first[0]["content"] == ROLE and first[1]["content"] == brief_text(brief, 10)


def test_the_lead_never_holds_the_text_of_a_file(root):
    from agent.context.window import Window
    team = team_for(root)
    tools = Registry(10_000)
    tools.add(spawn_tool(team, 0))

    def lead(call_id, messages):
        if not any(m["role"] == "tool" for m in messages):
            return ask(call_id, "spawn_agent", {"goal": GOAL, "files": ["shop/refunds.py"]})
        return answer("ok")
    window = Window("lead", 12_000)
    run_agent("job", RuleModel([], lead), tools, window=window, max_steps=4)
    assert "ROUND_DOWN" not in str(window.requests)
    assert "rounds down" in str(window.requests[-1])         # the short report is there
    assert len(team.reports) == 1


def test_a_helper_has_no_spawn_agent_but_the_lead_has_it(root):
    team = team_for(root)
    assert "spawn_agent" not in team.registry(1).tools
    assert sorted(team.registry(1).tools) == ["search_text", "view_file"]
    assert "spawn_agent" in team.registry(0).tools


def test_a_greedy_helper_gets_unknown_tool_and_the_valid_ones(root):
    seen = []

    def greedy(call_id, messages):
        n = sum(1 for m in messages if m["role"] == "tool")
        names = ["spawn_agent", "replace_text"]
        if n < 2:
            return ask(call_id, names[n], {})
        return answer('{"places": [], "not_done": []}')

    def model_for(brief):
        seen.append(RuleModel([], greedy))
        return seen[-1]
    team_for(root, model_for).hire(Brief(GOAL, ["shop/refunds.py"]))
    texts = [m["content"] for m in seen[0].calls[-1] if m["role"] == "tool"]
    assert texts == ["Unknown tool 'spawn_agent'. Valid tools: search_text, view_file.",
                     "Unknown tool 'replace_text'. Valid tools: search_text, view_file."]


def test_one_helper_too_many_is_refused_before_any_call(root):
    team = team_for(root, most=2)
    briefs = [Brief(GOAL, ["shop/refunds.py"])] * 3
    with pytest.raises(ValueError, match="limit of 2"):
        team.hire_all(briefs)
    assert team.meter.calls == 0 and team.reports == []


def test_spent_stays_under_the_limit_and_nothing_is_held_after_deaths(root):
    team = team_for(root, limit=12_000, most=16)
    files = [["shop/pricing.py"], ["agent/memory/notes.py"], ["agent/context/meaning.py"],
             ["tests/agent/test_level4_context.py"]] * 2
    team.hire_all([Brief(GOAL, f) for f in files])
    assert team.meter.budget.spent <= 12_000
    assert team.meter.held == 0
    assert {r.stop for r in team.reports} - {"done"}          # somebody was stopped


def test_a_worker_that_ends_without_a_reply_gives_back_what_it_held(root):
    team = Team(root, lambda b: ScriptedToolModel([]), SharedMeter(Limits(tokens=100_000)))
    report = team.hire(Brief(GOAL, ["shop/refunds.py"]))
    assert report.stop == "error" and team.meter.held == 0


def test_a_crash_in_one_helper_is_a_gap_and_the_others_go_on(root):
    def model_for(brief):
        if brief.files == ["boom"]:
            raise RuntimeError("no model today")
        return RuleModel([], audit_worker)
    team = team_for(root, model_for)
    done = team.hire_all([Brief(GOAL, ["boom"]), Brief(GOAL, ["shop/refunds.py"])])
    assert [d.ok for d in done] == [False, True]
    assert "RuntimeError" in done[0].value and len(team.reports) == 2
    checked = check(team.reports, {"boom:1", "shop/refunds.py:18"})
    assert checked.dead == ["worker 1: crashed (RuntimeError: no model today); files: boom"]
    assert checked.missing == ["boom:1"] and checked.never_opened == ["boom"]


def test_spawn_agents_refuses_a_brief_with_no_files_and_names_the_brief(root):
    tool = spawn_many_tool(team_for(root))
    registry = Registry(10_000)
    registry.add(tool)
    good = {"goal": GOAL, "files": ["shop/refunds.py"]}
    bad = {"goal": GOAL, "files": []}
    call = {"id": "c1", "name": "spawn_agents", "args": {"briefs": [good, bad]}}
    result = registry.dispatch(call)
    assert result["is_error"] and "brief 2" in result["content"]
    assert "FILES" in result["content"]


def test_a_dead_helper_is_never_read_as_nothing_found(root):
    team = team_for(root)
    team.hire_all([Brief(GOAL, ["agent/memory/notes.py"]), Brief(GOAL, ["shop/refunds.py"])])
    key = {"agent/memory/notes.py:84", "shop/refunds.py:18"}
    checked = check(team.reports, key)
    assert team.reports[0].stop == "window_full"
    assert checked.missing == ["agent/memory/notes.py:84"]
    assert len(checked.dead) == 1 and "window_full" in checked.dead[0]


def test_an_invented_line_is_caught_and_a_missing_file_is_named(root):
    team = team_for(root)
    team.hire(Brief(GOAL, ["agent/context/prefix.py"]))
    key = {"agent/context/prefix.py:99"}
    checked = check(team.reports, key)
    assert checked.invented == ["agent/context/prefix.py:18", "agent/context/prefix.py:8"]
    assert checked.confirmed == ["agent/context/prefix.py:99"]
    unopened = check([team.reports[0]._replace(brief=Brief(GOAL, ["shop/cart.py"]))], key)
    assert unopened.never_opened == ["shop/cart.py"]


def test_sent_leaves_out_the_request_that_did_not_fit(root):
    team = team_for(root)
    report = team.hire(Brief(GOAL, ["agent/memory/notes.py"]))
    assert report.stop == "window_full"
    assert sent(report) == sum(report.sizes) - report.sizes[-1]


def test_short_gives_one_line_then_places_and_gaps(root):
    report = team_for(root).hire(Brief(GOAL, ["shop/refunds.py"]))
    assert short(report).split("\n")[0] == "done after 3 steps, 2 views"
    assert len(short(report)) < 200


def test_two_slices_cannot_take_the_same_last_room():
    from agent.control.policy import request_tokens
    request = [{"role": "user", "content": "x" * 900}]
    probe = SharedMeter(Limits(tokens=10_000))
    need = request_tokens(request, []) + probe.budget.reserve_for_reply
    shared = SharedMeter(Limits(tokens=int(need * 1.5)))
    one, two = Slice(shared, Limits(steps=5)), Slice(shared, Limits(steps=5))
    assert one.room(2, request, [])[0] == "land" and shared.held == need
    assert two.room(2, request, [])[0] == "stop" and shared.held == need
    one.give_back()
    assert shared.held == 0


def test_the_audit_with_a_lead_finishes_in_two_rounds():
    from examples.audit_team import audit
    team, run, window, meter, found = audit(frozen())
    assert run.stop == "done" and len(team.rounds) == 2
    assert [r.stop for r in team.rounds[0]].count("window_full") == 3
    assert all(r.stop == "done" for r in team.rounds[1])
    key = {f"{p}:{n}" for p, n, _ in found}
    final = check(team.reports, key)
    assert final.missing == [] and len(final.confirmed) == 29 and len(final.invented) == 2
    assert meter.held == 0 and meter.budget.spent <= 150_000
    assert max(window.sizes()) < 12_000                   # the lead never nears its window


def test_the_lone_agent_sends_far_more_than_the_team():
    from examples.audit_team import audit
    from examples.the_bill import alone
    root = frozen()
    short_list = list(dict.fromkeys(p for p, _, _ in places(root)))
    run, sizes = alone(root, short_list)
    team, _, window, _, _ = audit(root)
    team_total = sum(sent(r) for r in team.reports) + sum(window.sizes())
    assert run.stop == "done" and sum(sizes) > 4 * team_total


def test_cents_two_correct_helpers_fail_the_joint_test_and_pass_when_decided():
    from examples._scratch_shop import fresh, pytest as run_tests
    results = {}
    for name, decided in (("test-apart", ""), ("test-decided", one_cent_apart.DECIDED)):
        folder = fresh(name)
        cents = one_cent_apart
        cents.work(folder, Brief(cents.GOAL_A, ["shop/pricing.py"]), cents.helper_a)
        cents.work(folder, Brief(cents.GOAL_B, ["shop/refunds.py"], decided), cents.helper_b)
        assert "7 passed" in run_tests(folder)[0]         # every old check is green
        with open(folder + "/tests/shop/test_same_cent.py", "w", encoding="utf-8") as f:
            f.write(one_cent_apart.JOINT)
        results[name] = run_tests(folder)[0]
    assert results["test-apart"].startswith("1 failed")
    assert results["test-decided"].startswith("8 passed")


def test_a_plain_write_loses_a_line_and_the_editor_refuses_the_stale_one():
    from examples._scratch_shop import fresh
    folder = fresh("test-plain")
    done = lost_edit.two_helpers(folder, plain=True)
    assert [d.value.text for d in done] == ["Done.", "Done."]
    assert sorted(lost_edit.state(folder).values()) == [False, True]
    folder = fresh("test-editor")
    done = lost_edit.two_helpers(folder, plain=False)
    errors = [m["content"] for d in done for m in d.value.conv.messages
              if m["role"] == "tool" and m["is_error"]]
    assert len(errors) == 1 and "has changed since you viewed it" in errors[0]
    assert all(lost_edit.state(folder).values())


def test_the_gap_between_check_and_write_can_still_lose_a_line():
    from examples._scratch_shop import fresh
    folder = fresh("test-gap")
    lost_edit.gap(folder)
    assert sorted(lost_edit.state(folder).values()) == [False, True]


def test_a_handoff_keeps_the_customers_words_and_ends_with_its_own_reason(root):
    from agent.context.window import Window
    tools = Registry(10_000)
    tools.add(transfer_tool("refunds", "hand over"))
    first = run_agent(manager_or_handoff.CHAT, RuleModel([], manager_or_handoff.front_hand),
                      tools, window=Window("desk", 12_000), control=Desk(say=lambda t: None))
    assert first.stop == "handed_over" and first.text == "transfer_to_refunds"
    window = Window("specialist", 12_000)
    second = take_over(first, RuleModel([], manager_or_handoff.specialist),
                       manager_or_handoff.readers(root), window)
    assert manager_or_handoff.holds(window) and second.stop == "done"


def test_a_manager_helper_never_sees_the_customers_words(root):
    from agent.context.window import Window
    window = Window("specialist", 12_000)
    run_agent(manager_or_handoff.QUESTION, RuleModel([], manager_or_handoff.specialist),
              manager_or_handoff.readers(root), window=window)
    assert not manager_or_handoff.holds(window)


def test_needs_order_says_not_done_without_the_tool_and_finishes_with_it(root):
    report, calls = needs_order.run()
    assert calls[1][0]["args"] == {"order": 1042}
    assert calls[1][1] == "Unknown tool 'get_order'. Valid tools: search_text, view_file."
    assert report.not_done and "no tool here can read orders" in report.not_done[0]
    team = Team(root, worker, SharedMeter(Limits(tokens=10_000)))
    plugged = team.registry(1)
    from agent.tools.registry import Tool
    from agent.tools.precise import box, form
    shape = form({"order": box("Order", "integer")}, ["order"])
    plugged.add(Tool("get_order", "Read one order.", shape,
                     lambda order: f"order {order}: 3 x TEE-02, 52.73 paid"))
    report, calls = needs_order.run(plugged)
    assert report.not_done == [] and "order 1042 read" in report.places[0]


def test_new_files_hold_no_rounding_call_and_no_double_slash():
    folders = ("agent/team", "examples", "tests/agent")
    new = ["agent/demo_team.py", "examples/_frozen.py"]
    for folder in folders:
        for name in os.listdir(os.path.join(ROOT, folder)):
            if name.endswith(".py") and (folder == "agent/team" or name in (
                    "test_level8_team.py", "answer_key.py", "one_helper.py", "two_briefs.py",
                    "audit_team.py", "fences.py", "team_clock.py", "the_bill.py",
                    "one_cent_apart.py", "lost_edit.py", "manager_or_handoff.py",
                    "needs_order.py", "_scratch_shop.py")):
                new.append(f"{folder}/{name}")
    bad = "round" + "("
    slashes = "/" + "/"
    for path in new:
        text = read(ROOT, path)
        assert bad not in text and slashes not in text, path
        assert max(len(line) for line in text.split("\n")) <= 95, path
