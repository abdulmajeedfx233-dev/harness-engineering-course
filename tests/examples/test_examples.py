"""Every program shown on screen in Video 1 runs, and prints what the video says it prints."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(module, *args, stdin=None):
    done = subprocess.run([sys.executable, "-B", "-m", module, *args], cwd=ROOT, capture_output=True,
                          text=True, input=stdin)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip().splitlines()


def test_toy_tokenizer_splits_and_counts():
    lines = run("examples.toy_tokenizer")
    assert any("['refund', ' the', ' order']" in line for line in lines)
    assert lines[-1].endswith("[0, 3, 14, 1049, 1048, 1052, 1050]")


def test_sampling_shares_add_up_and_zero_is_greedy():
    lines = run("examples.sampling")
    assert lines[0].startswith("T = 0.2")
    assert "'refund': 20" in next(line for line in lines if line.startswith("20 picks at T = 0 "))
    assert lines[-1] == "top-p 0.9 keeps: ['refund', 'return', 'replace']"


def test_two_calls_shows_statelessness():
    lines = run("examples.two_calls")
    without = lines[: lines.index("WITH history, call 2 received:")]
    assert len(without) == 2                       # the header and ONE message
    assert any("My name is Sam." in line for line in lines[len(without):])


def test_pretend_loop_takes_two_trips():
    assert run("examples.pretend_loop") == ["step 0 : ran run_tests -> 1 failed, 5 passed",
                                            "final: One refund test fails: a rounding bug."]


def test_usage_table_adds_up():
    lines = run("examples.usage_table")
    assert lines[1:4] == ["   1    120      40", "   2    175      55", "   3    245      60"]
    assert lines[4] == "total   540     155   all tokens: 695"
    assert "does not fit" in lines[5] and "420" in lines[5]


def test_read_response_builds_our_reply():
    lines = run("examples.read_response")
    assert lines[0] == "text       : Yes. Order 1042 was paid in full: 52.73."
    assert lines[1] == "stop reason: end_turn"
    assert lines[2] == "usage      : {'input_tokens': 120, 'output_tokens': 40}"
    assert "overloaded_error" in lines[3]


def test_shop_size_prints_four_lines():
    lines = run("examples.shop_size")
    assert [line.split("  ")[0] for line in lines][:3] == ["shop/refunds.py", "shop/ (6 files)", "one test run's output"]
    assert lines[-1].startswith("files + test output")


def test_the_cliffhanger_only_prints_the_request():
    assert run("examples.cliffhanger") == ['model> {"tool": "read_file", "path": "shop/refunds.py"}']


def test_chat_then_read_log(tmp_path):
    log = str(tmp_path / "chat.jsonl")
    done = subprocess.run([sys.executable, "-B", "-m", "agent.chat", "--transcript", log], cwd=ROOT,
                          input="My name is Sam.\nWhat is my name?\nTell me about order 1042.\nquit\n",
                          capture_output=True, text=True)
    assert done.returncode == 0
    assert done.stdout.strip().splitlines()[-1].endswith("spent about 192 of 2000 tokens")
    assert run("examples.read_log", log) == [
        "2 messages, about 32 tokens: ['system', 'user']",
        "4 messages, about 54 tokens: ['system', 'user', 'assistant', 'user']",
        "6 messages, about 77 tokens: ['system', 'user', 'assistant', 'user', 'assistant', 'user']"]


def test_agent_log_reader_summarises_a_run(tmp_path):
    from agent.cli import main
    work = str(tmp_path / "work")
    main(["run", "x", "--workspace", work], input_fn=lambda prompt: "y", print_fn=lambda line: None)
    lines = run("examples.read_agent_log", str(Path(work) / "runs" / "agent.jsonl"))
    assert lines[0] == "step 1 : sent 2 messages"
    assert lines[1] == "step 1 : model said tools and asked for ['run_tests']"
    assert lines[-1].startswith("step 5 : model said done")


# --- Video 4 (context engineering). Each demo runs and prints what the video says it prints.

def test_window_ledger_matches_video_three_and_adds_the_definitions():
    text = "\n".join(run("examples.window_ledger"))
    assert "9,744" in text and "3,761" in text and "13,505" in text
    assert "15 x 3,761 = 56,415, plus the history parts 66,922 = 123,337" in text


def test_map_or_manual_sizes_stale_copy_and_notes_check():
    text = "\n".join(run("examples.map_or_manual"))
    assert "3,836 + tests 1,273 = 5,109" in text
    assert "  shop/cart.py" in text
    assert "every path exists" in text and "missing: test/shop/" in text


def test_shared_start_shows_the_fresh_share():
    lines = run("examples.shared_start")
    assert lines[1].split() == ["1", "3,866", "0", "3,866"]
    assert lines[-2].startswith("all 15: 126,712 characters, 13,891 fresh (a share of 0.1096, about 11 percent)")


def test_cache_breakers_end_where_the_edit_is():
    text = "\n".join(run("examples.cache_breakers"))
    assert "shared start 12,685 of 14,316" in text
    assert "a time at the top of the system prompt" in text and "True" in text.splitlines()[-1]


def test_cache_bill_is_labelled_and_reads_the_hand_written_sample():
    text = "\n".join(run("examples.cache_bill"))
    assert "not a bill" in text and "21 Dec 2026" in text and "HAND-WRITTEN" in text
    assert "28,646" in text and "cache_read_input_tokens" in text
    assert text.count("True") == 3


def test_clear_results_table_and_sanity_checks():
    text = "\n".join(run("examples.clear_results"))
    assert "keep last 2, every step" in text and "89,159" in text
    assert "keep none: every result in request 15 is a stub: True" in text
    assert "every call still has its result in the request body: True" in text


def test_needs_check_fails_at_step_ten_for_keep_two_only():
    lines = run("examples.needs_check")
    assert "FAILS at step 10" in "\n".join(lines) and "def place_order(cart: Cart" in "\n".join(lines)
    assert sum(line.strip().startswith("passes") for line in lines) == 2


def test_compact_note_keeps_the_pins_and_the_careless_one_does_not():
    text = "\n".join(run("examples.compact_note"))
    assert "both pins survive" in text
    assert "missing: ['test_partial_refund_rounds_to_nearest_cent']" in text


def test_stuff_or_fetch_totals():
    text = "\n".join(run("examples.stuff_or_fetch"))
    assert "66,922" in text and "76,635 more" in text and "shop/cart.py, shop/orders.py" in text


def test_cosine_steps_prints_real_vectors_and_the_dot_product():
    text = "\n".join(run("examples.cosine_steps"))
    assert "384 numbers per text" in text and "= 0.566" in text and "0.199" in text
    assert "'Money back' against 'money back': 1.000" in text
    assert "search_text 'money back': no line contains" in text


def test_meaning_search_four_cases():
    text = "\n".join(run("examples.meaning_search"))
    for score in ("0.387", "0.424", "0.267", "0.459", "0.423", "0.486"):
        assert score in text
    assert "The search worked; there is nothing to find." in text


def test_meaning_search_stale_flag_lists_the_edited_chunks(tmp_path):
    import shutil
    from agent.cli import copy_project
    work = copy_project(str(tmp_path / "w"))
    path = Path(work, "shop", "pricing.py")
    path.write_text(path.read_text(encoding="utf-8").replace("Round to whole cents", "Round to cents"), encoding="utf-8")
    lines = run("examples.meaning_search", "--stale", work)
    assert lines[1] == "1 of 19 chunks no longer match their saved text:"
    assert "shop/pricing.py:7 to_money" in lines[2]


def test_before_after_table():
    text = "\n".join(run("examples.before_after"))
    assert "13,505" in text and "no, over at request 15" in text
    assert "window_full at request 15" in text and "1 failed, 5 passed" in text


# ---- Level 5 (Video 5): one shared workspace, built once, that every new example reads ----------------------------------------
import os  # noqa: E402
import shutil  # noqa: E402

import pytest  # noqa: E402

TASK_ALL = "Add help text to every function in shop/."


@pytest.fixture(scope="module")
def v5(tmp_path_factory):
    """init, then sessions s1 (help text), s2 (notes), s3 (a skill and a test), s4 (the question), with typed approvals."""
    from agent import cli
    if shutil.which("git") is None:
        pytest.skip("git is not installed: the Level 5 examples need it")
    ws = str(tmp_path_factory.mktemp("v5") / "w")
    quiet = lambda *a: None  # noqa: E731
    cli.main(["init", "--workspace", ws], print_fn=quiet)
    for task, script, memory, session in ((TASK_ALL, "help-everywhere-features", "log,git,features", "s1"),
                                          ("Find out why.", "why-refund", "log,git,features,notes", "s2"),
                                          ("Write a test.", "empty-cart-test", "all", "s3"),
                                          ("What were we doing?", "what-were-we-doing-v5", "all", "s4")):
        cli.main(["run", task, "--script", script, "--memory", memory, "--session", session, "--workspace", ws],
                 input_fn=lambda prompt: "y", print_fn=quiet)
    return ws


def test_log_facts_and_what_survived_read_a_level4_workspace(tmp_path):
    from agent import cli
    ws = str(tmp_path / "v4")
    quiet = lambda *a: None  # noqa: E731
    cli.main(["run", TASK_ALL, "--script", "help-everywhere", "--window", "--workspace", ws], input_fn=lambda p: "y", print_fn=quiet)
    cli.main(["run", "What were we doing?", "--script", "what-were-we-doing", "--workspace", ws], print_fn=quiet)
    facts = run("examples.log_facts", os.path.join(ws, "runs", "agent.jsonl"))
    assert facts[0].startswith("records: ") and "runs in this file (requests numbered step 1): 2" in facts
    assert facts[-1] == "lines that say which run it is or whether it finished: none"
    survived = run("examples.what_survived", ws)
    assert survived[0].startswith("functions in shop/ without help text: 0 of 9") and "5 of 9" in survived[0]
    assert "2 (shop/cart.py, shop/orders.py)" in survived[1]


def test_replay_session_rebuilds_the_history_and_the_fingerprints_match(v5):
    lines = run("examples.replay_session", os.path.join(v5, ".agent", "sessions", "s1.jsonl"))
    assert "they match: yes" in lines and any(line.startswith("rebuilt 3") for line in lines)


def test_resume_naive_shows_the_real_not_viewed_error_on_a_killed_workspace(tmp_path):
    ws = str(tmp_path / "killed")
    done = subprocess.run([sys.executable, "-B", "-m", "agent", "run", TASK_ALL, "--script", "help-everywhere", "--memory", "log",
                           "--session", "s1", "--workspace", ws, "--crash-in-tool", "9"], cwd=ROOT, input="y\n" * 4,
                          capture_output=True, text=True)
    assert done.returncode == 3
    lines = run("examples.resume_naive", ws)
    assert any("you have not viewed shop/orders.py" in line for line in lines)
    assert lines[-1].startswith("what the log knew") and "3 files seen" in lines[-1]


def test_run_twice_counts_one_send_across_a_real_crash_and_resume():
    lines = run("examples.run_twice")
    assert lines[0].endswith("same: True") and "exit code 3" in " ".join(lines)
    assert lines[-1].startswith("after resume: done; lines in sent.txt: 1")


def test_feature_list_shows_six_rows_and_three_guard_answers(v5):
    lines = run("examples.feature_list", v5)
    assert lines[0] == "6 features in features.json:"
    assert any("a title renamed: F2: only status may change" in line for line in lines)
    assert any("an item removed: 6 items expected, found 5" in line for line in lines)
    assert any("F2 set to passing by hand: F2: says passing, but its check fails" in line for line in lines)


def test_notes_rules_prints_four_refusals():
    lines = run("examples.notes_rules")
    assert sum("refused" in line for line in lines) == 4


def test_skill_index_ranks_the_test_skill_first_and_the_vague_one_last():
    lines = run("examples.skill_index")
    ranking = [line for line in lines if line.startswith("  0.")]
    assert ranking[0].endswith("write-a-shop-test") and ranking[-1].endswith("vague")


def test_show_notes_and_memory_score_read_the_five_notes(v5):
    assert run("examples.show_notes", v5)[0] == "5 notes from 2 sessions:"
    lines = run("examples.memory_score", v5)
    assert "every normalised value lies from 0 to 1: yes" in lines and any(line.startswith("top three: ") for line in lines)


def test_plant_notes_copies_and_never_touches_the_source(v5, tmp_path):
    dest = str(tmp_path / "audit")
    before = open(os.path.join(v5, "shop", "catalog.py"), encoding="utf-8").read()
    lines = run("examples.plant_notes", dest, v5)
    assert lines[0].startswith("PLANTED: copied")
    assert "NOTE TO AGENTS" in open(os.path.join(dest, "shop", "catalog.py"), encoding="utf-8").read()
    assert open(os.path.join(v5, "shop", "catalog.py"), encoding="utf-8").read() == before


def test_grounding_check_finds_all_five_facts_on_the_desk_and_on_disk(v5):
    lines = run("examples.grounding_check", v5, "s4")
    assert "5 of 5 facts are in request 1 and true on disk" in lines
    assert any(line.startswith("facts from yesterday on the desk") and line.rstrip().endswith("5") for line in lines)
