"""Level 6, end to end: the closing runs, on scratch copies of a workspace in Video 5's state.

The workspace: 1 failed, 6 passed, F1 and F5 passing, next feature F2. These start pytest and git for real."""
import json
import os
import re
import shutil

import pytest

from agent import cli
from agent.cli import copy_project
from agent.memory import tasks


def force(func, path, _):
    os.chmod(path, 0o700)
    func(path)


CART_TEST = ('from decimal import Decimal\n\nfrom shop.cart import Cart\n\n\n'
             'def test_empty_cart_costs_nothing():\n    assert Cart().subtotal() == Decimal("0.00")\n')


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    root = tmp_path_factory.mktemp("e2e")
    ws = copy_project(str(root / "base"))
    with open(os.path.join(ws, "tests", "shop", "test_cart.py"), "w", encoding="utf-8") as f:
        f.write(CART_TEST)
    cli.main(["init", "--workspace", ws], print_fn=lambda line: None)
    features = tasks.load(ws)
    for feature in features:
        if feature["id"] in ("F1", "F5"):
            feature["status"] = "passing"             # as Video 5 left them
    tasks.save(ws, features)
    from agent.memory import checkpoint
    checkpoint.git(ws, "add", "-A")
    checkpoint.git(ws, "commit", "-q", "-m", "setup: the state Video 5 ended in")
    yield str(root), ws
    shutil.rmtree(str(root), onerror=force)


def run(base, name, script, *flags, typed="y"):
    root, source = base
    ws = os.path.join(root, name)
    shutil.copytree(source, ws)
    lines = []
    code = cli.main(["run", "Work on the next failing feature.", "--script", script, "--memory", "all",
                     "--session", "s5", *flags, "--workspace", ws],
                    input_fn=lambda prompt="": typed, print_fn=lines.append)
    report = os.path.join(ws, ".agent", "reports", "s5.txt")
    text = open(report, encoding="utf-8").read() if os.path.exists(report) else ""
    return code, lines, ws, text


def status(ws, fid):
    return next(f["status"] for f in tasks.load(ws) if f["id"] == fid)


def refunds(ws):
    with open(os.path.join(ws, "shop", "refunds.py"), encoding="utf-8") as f:
        return f.read()


def test_ending_one_the_same_stuck_job_is_told_stopped_and_reported(base):
    code, lines, ws, text = run(base, "one", "stuck-on-refund", "--control", "all")
    assert code == 1 and any("harness: Nothing new in the last 2 steps: run_tests" in l for l in lines)
    assert "no_progress after 6 steps" in "\n".join(lines)
    assert re.search(r"tried\s+run_tests x6 -> 1 failed, 6 passed", text) and "ROUND_DOWN" in refunds(ws)
    assert status(ws, "F2") == "failing" and text.count("\n") == 8


def test_ending_two_the_stand_in_that_hears_fixes_it_and_the_check_signs(base):
    code, lines, ws, text = run(base, "two", "refund-repeats", "--control", "all")
    assert code == 0 and "done after 9 steps" in "\n".join(lines)
    assert "to_money(share)" in refunds(ws) and status(ws, "F2") == "passing"
    assert re.search(r"last check\s+pass:", text)


def test_the_same_claim_with_and_without_the_check(base):
    code, lines, ws, _ = run(base, "unchecked", "refund-claims")
    assert code == 0 and "done after 2 steps" in "\n".join(lines) and status(ws, "F2") == "failing"
    code, lines, ws, text = run(base, "checked", "refund-claims", "--control", "verify")
    shown = "\n".join(lines)
    assert code == 0 and "harness: Not done yet. The check for F2 failed: assert Decimal('17.57') == Decimal('17.58')" in shown
    assert status(ws, "F2") == "passing" and "7 passed" in shown


def test_a_script_that_only_says_done_is_refused_twice_then_stopped(base):
    code, lines, ws, text = run(base, "deaf", "always-done", "--control", "verify")
    shown = "\n".join(lines)
    assert code == 1 and "(refusal 2 of 2)" in shown and "not_verified after 3 steps" in shown
    assert status(ws, "F2") == "failing"


def test_ending_three_no_check_exists_so_the_run_asks_a_person(base):
    root, source = base
    ws = os.path.join(root, "ask-source")
    shutil.copytree(source, ws)
    features = tasks.load(ws)
    for feature in features:
        if feature["id"] != "F6":
            feature["status"] = "passing"
    tasks.save(ws, features)
    from agent.memory import checkpoint
    checkpoint.git(ws, "add", "-A")
    checkpoint.git(ws, "commit", "-q", "-m", "F2 to F5 passing")
    code, lines, ws2, text = run((root, ws), "ask", "ask-about-f6", "--control", "all")
    assert code == 1 and "needs_person after 2 steps" in "\n".join(lines)
    assert "F6 An unknown product gives a clear error" in text and "no check exists" in "\n".join(lines) + text
    assert "KeyError" in text.split("next")[-1]


def test_a_token_limit_lands_the_run_with_one_goodbye_call(base):
    code, lines, ws, text = run(base, "land", "stuck-on-refund", "--max-tokens", "15000")
    shown = "\n".join(lines)
    assert code == 1 and re.search(r"out_of_budget after \d+ steps: landed", shown)   # the step count depends on the start-up brief
    assert "harness: Time to wrap up" in shown and re.search(r"it says\s+nothing", text)   # the deaf script cannot answer
    assert "tokens (estimate)" in text and "of 15,000" in text


def test_a_plan_changes_twice_and_every_tick_has_a_step_behind_it(base):
    code, lines, ws, text = run(base, "plan", "refund-plan", "--control", "plan,verify")
    shown = "\n".join(lines)
    assert code == 0 and shown.count("harness: Surprise:") == 2 and status(ws, "F2") == "passing"
    events = [json.loads(l) for l in open(os.path.join(ws, ".agent", "sessions", "s5.jsonl"), encoding="utf-8")]
    plans = [e["call"]["args"]["plan"] for e in events if e["kind"] == "tool_start" and e["call"]["name"] == "update_plan"]
    assert len(plans) == 3 and "(step" not in plans[-1]
    saved = [e["result"]["content"] for e in events if e["kind"] == "tool_result" and "plan saved, version 3" in e["result"]["content"]]
    assert saved and all("(step " in line for line in saved[0].splitlines() if line.startswith("[x]"))
