"""Level 7: one step, a chain, a gate, a router with a way out. No model, no network."""
import shutil
import subprocess
from pathlib import Path

import pytest

from agent.demo_workflows import ROUTE
from agent.providers.scripted import ScriptedToolModel, answer
from agent.schema import CUT_OFF, ToolReply
from agent.workflows.router import route
from agent.workflows.step import Stage, StepFailed, ask_once, no_new_numbers, run_chain
from agent.workflows.structured import ask_for
from agent.workflows.triage import FORM, LABELS, attach, triage

ROOT = Path(__file__).resolve().parents[2]


def test_no_file_that_existed_at_video_06_has_changed():
    """One git command shows Level 7 only adds files (README apart). Needs the tag."""
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    words = ["git", "rev-parse", "-q", "--verify", "refs/tags/video-06"]
    tag = subprocess.run(words, cwd=ROOT, capture_output=True, text=True)
    if tag.returncode != 0:
        pytest.skip("the tag video-06 does not exist yet")
    words = ["git", "diff", "--name-only", "--diff-filter=MD", "video-06"]
    done = subprocess.run(words, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    changed = [name for name in done.stdout.split() if name.split("/")[0] in
               ("agent", "shop", "examples", "tests")]
    assert changed == []


def test_ask_once_sends_one_user_message_and_no_tools():
    model = ScriptedToolModel([answer("hello")])
    assert ask_once(model, "Say hello.") == "hello"
    assert model.calls == [[{"role": "user", "content": "Say hello."}]]
    assert model.tools_seen == [[]]


def test_a_reply_that_was_cut_off_raises():
    model = ScriptedToolModel([ToolReply('{"label": "ref', [], CUT_OFF)])
    with pytest.raises(StepFailed):
        ask_once(model, "Pick.")


def test_each_stage_works_on_the_last_stage_answer():
    model = ScriptedToolModel([answer("facts"), answer("reply")])
    stages = [Stage("facts", "Facts of: {start}", None),
              Stage("reply", "Reply to: {previous}", None)]
    chain = run_chain(stages, "the ticket", model)
    assert (chain.state, chain.text, chain.texts) == ("done", "reply", ["facts", "reply"])
    sent = [call[0]["content"] for call in model.calls]
    assert sent == ["Facts of: the ticket", "Reply to: facts"]


def test_a_gate_that_finds_a_problem_stops_the_chain_before_the_next_call():
    model = ScriptedToolModel([answer("order 1024"), answer("never asked")])
    stages = [Stage("facts", "{start}", no_new_numbers), Stage("reply", "{previous}", None)]
    chain = run_chain(stages, "order 1042", model)
    assert chain.state == "stopped" and chain.why == "facts: 1024 is not in the ticket"
    assert len(model.calls) == 1


def test_a_new_number_is_caught_and_an_old_one_is_not():
    assert no_new_numbers("order 1024", "order 1042") == "1024 is not in the ticket"
    assert no_new_numbers("order 1042, one shirt", "I sent back order 1042") == ""


def test_way_out_runs_for_a_made_up_label_and_no_other_path_runs():
    ran = []
    paths = {label: (lambda text, label=label: ran.append(label)) for label in LABELS}
    model = ScriptedToolModel([answer('{"label": "gift cards"}')] * 2)
    got = ask_for(model, ROUTE + "Do you sell gift cards?", FORM)
    name, path = route(got, paths, lambda text: ran.append("fallback"))
    path("Do you sell gift cards?")
    assert name == "fallback" and ran == ["fallback"]


def test_an_answer_that_never_fitted_takes_the_fallback_too():
    model = ScriptedToolModel([answer("I think refunds, probably.")] * 2)
    got = ask_for(model, ROUTE + "anything", FORM)
    assert not got.ok
    assert route(got, {"refunds": "path"}, "fallback") == ("fallback", "fallback")


def test_triage_keeps_a_label_only_if_it_is_one_of_the_five():
    assert triage("a ticket", ScriptedToolModel([answer(" Refunds\n")])) == "refunds"
    assert triage("a ticket", ScriptedToolModel([answer("gift cards")])) == "unsure"
    assert attach("cart") == "shop/cart.py"
