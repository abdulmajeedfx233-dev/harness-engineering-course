"""Level 5: save points (git, in the workspace's own repository only) and the definition of done."""
import copy
import os
import shutil
import subprocess

import pytest

from agent import cli
from agent.cli import copy_project
from agent.memory import checkpoint, tasks
from agent.memory.runner import session_file
from agent.memory.session import read_events, summary
from agent.tools.precise import precise_tools
from agent.schema import tool_call

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed: the checkpoint tests need it")
yes = lambda call: True  # noqa: E731


def git_out(folder, *args):
    return subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, encoding="utf-8").stdout.strip()


@pytest.fixture
def repo(tmp_path):
    ws = copy_project(str(tmp_path / "w"))
    base = checkpoint.init_repo(ws)
    return ws, base


@needs_git
def test_a_plain_folder_inside_another_repository_is_not_an_own_repo_and_no_git_command_runs_there(tmp_path):
    outer = tmp_path / "outer"
    outer.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=outer, check=True)
    inner = outer / "plain"
    inner.mkdir()
    (inner / "a.txt").write_text("x")
    assert not checkpoint.own_repo(str(inner))
    with pytest.raises(checkpoint.NotOwnRepo):
        checkpoint.git(str(inner), "add", "-A")
    assert git_out(outer, "status", "--porcelain") == "?? plain/"      # nothing was staged in the outer repository


@needs_git
def test_init_repo_makes_a_repository_a_branch_and_a_baseline_commit(repo):
    ws, base = repo
    assert checkpoint.own_repo(ws) and base[0] == "1 failed, 5 passed"
    assert git_out(ws, "branch", "--show-current") == "agent/work"
    assert checkpoint.last_commits(ws, 5)[0].endswith("baseline: 1 failed, 5 passed")
    assert ".agent/" in open(os.path.join(ws, ".gitignore")).read()


@needs_git
def test_a_verified_change_is_committed_with_the_message_format(repo):
    ws, base = repo
    with open(os.path.join(ws, "shop", "orders.py"), "a", encoding="utf-8") as f:
        f.write("\n# harmless\n")
    event = checkpoint.checkpoint(ws, "s9", 4, "replace_text shop/orders.py", base)
    assert event["kind"] == "checkpoint" and event["tests"] == "1 failed, 5 passed"
    message = git_out(ws, "log", "-1", "--format=%B")
    assert message.splitlines()[0] == "s9 step 4: replace_text shop/orders.py"
    assert "tests: 1 failed, 5 passed (baseline: 1 failed, 5 passed)" in message
    assert git_out(ws, "status", "--porcelain") == ""


@needs_git
def test_a_change_with_a_new_failing_test_is_refused_and_nothing_is_committed(repo):
    ws, base = repo
    before = git_out(ws, "rev-parse", "HEAD")
    path = os.path.join(ws, "shop", "pricing.py")
    text = open(path, encoding="utf-8").read().replace("return amount.quantize(CENT, rounding=ROUND_HALF_UP)", "return amount.quantize(CENT)")
    open(path, "w", encoding="utf-8", newline="").write(text)
    event = checkpoint.checkpoint(ws, "b1", 2, "replace_text shop/pricing.py", base)
    assert event["kind"] == "checkpoint_refused" and len(event["new_failures"]) == 3
    assert git_out(ws, "rev-parse", "HEAD") == before and git_out(ws, "status", "--porcelain") != ""


@needs_git
def test_a_read_only_step_commits_nothing(repo):
    ws, base = repo
    assert checkpoint.checkpoint(ws, "s", 1, "view_file", base) is None


@needs_git
def test_revert_restores_the_files_and_keeps_the_agent_folder(repo):
    ws, base = repo
    os.makedirs(os.path.join(ws, ".agent"))
    open(os.path.join(ws, ".agent", "notes.jsonl"), "w").write("{}\n")
    open(os.path.join(ws, "shop", "pricing.py"), "a").write("\nBROKEN = (\n")
    open(os.path.join(ws, "tests", "shop", "test_new.py"), "w").write("def test_x(): pass\n")
    checkpoint.revert(ws)
    assert "BROKEN" not in open(os.path.join(ws, "shop", "pricing.py")).read()
    assert not os.path.exists(os.path.join(ws, "tests", "shop", "test_new.py"))
    assert os.path.exists(os.path.join(ws, ".agent", "notes.jsonl"))
    assert checkpoint.test_state(ws)[0] == "1 failed, 5 passed"


@needs_git
def test_the_run_command_refuses_a_bad_step_and_the_log_says_so(tmp_path):
    ws = str(tmp_path / "bad")
    out = []
    code = cli.main(["run", "Make money rounding simpler.", "--script", "bad-edit", "--memory", "log,git", "--session", "b1",
                     "--workspace", ws], input_fn=lambda p: "y", print_fn=out.append)
    text = "\n".join(out)
    assert code == 0 and "checkpoint REFUSED after step 2" in text and "test_half_cent_rounds_up" in text
    events, _ = read_events(session_file(ws, "b1"))
    assert summary(events)["refused"] == 1 and summary(events)["checkpoints"] == 0
    out.clear()
    cli.main(["revert", "--workspace", ws], print_fn=out.append)
    assert "tests now: 1 failed, 5 passed" in out and "working folder clean: yes" in out


def test_the_six_default_features_and_their_checks():
    ids = [f["id"] for f in tasks.DEFAULT_FEATURES]
    assert ids == ["F1", "F2", "F3", "F4", "F5", "F6"]
    assert all(f["status"] == "failing" for f in tasks.DEFAULT_FEATURES)
    assert tasks.DEFAULT_FEATURES[1]["check"].endswith("::test_partial_refund_rounds_to_nearest_cent")


def test_the_guard_passes_a_status_flip_and_refuses_everything_else():
    old = copy.deepcopy(tasks.DEFAULT_FEATURES)
    flipped = copy.deepcopy(old)
    flipped[0]["status"] = "passing"
    assert tasks.only_status_changed(old, flipped) == []
    renamed = copy.deepcopy(old)
    renamed[1]["title"] = "other"
    assert "only status may change" in tasks.only_status_changed(old, renamed)[0]
    assert "6 items expected, found 5" in tasks.only_status_changed(old, old[:-1])[0]
    assert "6 items expected, found 7" in tasks.only_status_changed(old, old + [dict(old[0], id="F7")])[0]
    reid = copy.deepcopy(old)
    reid[2]["id"] = "F9"
    assert tasks.only_status_changed(old, reid)


@pytest.fixture
def features_ws(tmp_path):
    ws = copy_project(str(tmp_path / "f"))
    tasks.setup(ws, print_fn=lambda s: None)
    return ws


def test_mark_sets_passing_only_when_the_check_passes_and_a_missing_test_fails(features_ws):
    assert tasks.mark(features_ws, "F2")[0] == "failing"            # the seeded failure
    assert tasks.mark(features_ws, "F4")[0] == "passing"
    status, detail = tasks.mark(features_ws, "F5")                  # the test is not written yet
    assert status == "failing" and "does not exist" in detail
    with pytest.raises(ValueError):
        tasks.mark(features_ws, "F99")
    assert tasks.mark(features_ws, "F1")[0] == "failing"             # five functions have no help text
    assert tasks.next_feature(features_ws)["id"] == "F1"


def test_the_edit_tools_refuse_protected_paths(features_ws):
    registry = precise_tools(features_ws, protected=tasks.PROTECTED)
    for path in ("features.json", "PROGRESS.md", ".agent/notes.jsonl", "./features.json"):
        call = tool_call("c", "replace_text", {"path": path, "old_text": "a", "new_text": "b"})
        assert "is kept by the harness. Use mark_feature to ask for a check." in registry.dispatch(call, yes)["content"]
    call = tool_call("c", "create_file", {"path": ".agent/x.py", "content": "x = 1\n"})
    assert "kept by the harness" in registry.dispatch(call, yes)["content"]
    assert registry.dispatch(tool_call("c", "view_file", {"path": "features.json"}))["content"].startswith("features.json")


def test_next_feature_is_the_first_failing_in_list_order(features_ws):
    assert tasks.next_feature(features_ws)["id"] == "F1"
    items = tasks.load(features_ws)
    items[0]["status"] = "passing"
    tasks.save(features_ws, items)
    assert tasks.next_feature(features_ws)["id"] == "F2"             # F3 and F4 pass, F2 comes first


def test_the_progress_entry_names_session_steps_commits_changes_and_next():
    entry = tasks.progress_entry("s1", "Add help text.", 16, ["abc1234", "def5678"], ["F1 failing -> passing"], "1 failed, 5 passed",
                                 {"id": "F2", "title": "A partial refund rounds to the nearest cent"})
    for part in ("s1: Add help text.", "steps: 16", "abc1234, def5678", "F1 failing -> passing", "tests now: 1 failed, 5 passed",
                 "next: F2 A partial refund rounds to the nearest cent"):
        assert part in entry


@needs_git
def test_the_brief_has_its_sections_in_order_and_its_size_equals_its_length(tmp_path):
    ws = str(tmp_path / "b")
    cli.main(["init", "--workspace", ws], print_fn=lambda s: None)
    brief = tasks.startup_brief(ws, {"log", "git", "features", "notes", "skills"})
    assert [t for t, _ in brief.sections] == ["Where we are", "Last commits", "Diary (last two entries)", "Features", "Tests now",
                                              "Notes", "Skills (ask for one with load_skill)"]
    assert brief.size == len(brief.text) and "baseline: 1 failed, 5 passed" in brief.text
