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
