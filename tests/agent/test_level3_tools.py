"""Level 3: the precise tools, one test for each way to go wrong, and the Video 3 demos."""
import subprocess
import sys
import time
from pathlib import Path

import pytest

from agent.cli import copy_project, main
from agent.schema import tool_call
from agent.tools.command import Command
from agent.tools.limits import head_and_tail
from agent.tools.precise import precise_tools
from agent.tools.search import MAX_MATCHES

PROJECT = Path(__file__).resolve().parents[2]
ORDERS = "shop/orders.py"
REAL_LINE = "    def line_for(self, sku: str) -> OrderLine:"


@pytest.fixture
def root(tmp_path):
    return Path(copy_project(str(tmp_path / "work")))


@pytest.fixture
def ask(root):
    tools = precise_tools(root)

    def run(name, /, **args):
        return tools.dispatch(tool_call("c", name, args), approve=lambda call: True)
    return run


def read(root, path=ORDERS):
    return (root / path).read_bytes().decode("utf-8")


def refused(result, root, before, words):
    """An error with these words, and a file that nobody touched."""
    assert result["is_error"] and words in result["content"], result["content"]
    assert read(root) == before


def test_an_edit_changes_one_place_and_nothing_else(root, ask):
    before = read(root)
    ask("view_file", path=ORDERS)
    result = ask("replace_text", path=ORDERS, old_text=REAL_LINE, new_text=REAL_LINE + '\n        """Help."""')
    assert not result["is_error"] and '"""Help."""' in result["content"]
    assert read(root) == before.replace(REAL_LINE, REAL_LINE + '\n        """Help."""')


def test_no_match_is_refused_with_a_hint(root, ask):
    before = read(root)
    ask("view_file", path=ORDERS)
    refused(ask("replace_text", path=ORDERS, old_text="def line_for(self, sku):", new_text="x"),
            root, before, "old_text is not in shop/orders.py")
    refused(ask("replace_text", path=ORDERS, old_text="def total(self) -> Decimal:\n    return", new_text="x"),
            root, before, "Line 29 has the same words")


def test_two_matches_are_refused_with_both_lines(root, ask):
    before = read(root)
    ask("view_file", path=ORDERS)
    refused(ask("replace_text", path=ORDERS, old_text="@dataclass(frozen=True)", new_text="@dataclass"),
            root, before, "2 times, on lines [10, 17]")


def test_an_unseen_or_changed_file_must_be_viewed_first(root, ask):
    before = read(root)
    refused(ask("replace_text", path=ORDERS, old_text="order_id", new_text="x"), root, before, "you have not viewed")
    ask("view_file", path=ORDERS)
    (root / ORDERS).write_text(before + "# a person was here\n", encoding="utf-8", newline="")
    refused(ask("replace_text", path=ORDERS, old_text="    order_id: int", new_text="    order_id: str"),
            root, before + "# a person was here\n", "has changed since you viewed it")


def test_an_edit_that_breaks_python_is_refused_but_a_repair_is_not(root, ask):
    before = read(root)
    ask("view_file", path=ORDERS)
    refused(ask("replace_text", path=ORDERS, old_text="    def line_for(", new_text="    def line_for(("),
            root, before, "this edit would break shop/orders.py")
    (root / ORDERS).write_text("def broken(:\n    return 1\n\ndef also(:\n    return 2\n", encoding="utf-8")
    ask("view_file", path=ORDERS)
    half = ask("replace_text", path=ORDERS, old_text="def broken(:", new_text="def broken():")
    assert not half["is_error"]                   # still broken, but not by this edit


def test_windows_line_endings_survive_an_edit(root, ask):
    (root / ORDERS).write_bytes(b"a = 1\r\nb = 2\r\nc = 3\r\n")
    ask("view_file", path=ORDERS)
    assert not ask("replace_text", path=ORDERS, old_text="a = 1\nb = 2", new_text="a = 1\nb = 20")["is_error"]
    assert (root / ORDERS).read_bytes() == b"a = 1\r\nb = 20\r\nc = 3\r\n"


def test_create_file_never_replaces(root, ask):
    before = read(root)
    refused(ask("create_file", path=ORDERS, content="x = 1\n"), root, before, "already exists")
    assert not ask("create_file", path="shop/notes/new.py", content="x = 1\n")["is_error"]
    assert read(root, "shop/notes/new.py") == "x = 1\n"
    assert ask("create_file", path="shop/bad.py", content="def (:\n")["is_error"]
    assert not (root / "shop" / "bad.py").exists()


def test_view_shows_one_part_and_says_which(root, ask):
    (root / "long.txt").write_text("\n".join(f"row {n}" for n in range(1, 251)), encoding="utf-8")
    first = ask("view_file", path="long.txt")["content"].splitlines()
    assert first[0] == "long.txt, lines 1 to 100 of 250. To see more, use start=101"
    assert first[1] == "1 | row 1" and len(first) == 101
    assert ask("view_file", path="long.txt", start=201)["content"].startswith("long.txt, lines 201 to 250 of 250\n")
    assert "between 1 and 250" in ask("view_file", path="long.txt", start=900)["content"]
    wrong = ask("view_file", path="shop/refund.py")
    assert wrong["is_error"] and "Did you mean shop/refunds.py?" in wrong["content"]


def test_search_is_short_and_says_the_total(root, ask):
    (root / "many.txt").write_text("the same words\n" * 50, encoding="utf-8")
    found = ask("search_text", text="the same words")["content"].splitlines()
    assert found[0].startswith("50 found, showing the first 20") and len(found) == MAX_MATCHES + 1
    assert ask("search_text", text="def line_for", folder="shop")["content"].splitlines() == [
        "1 found", "shop/orders.py:22: def line_for(self, sku: str) -> OrderLine:"]
    nothing = ask("search_text", text="no such words")
    assert not nothing["is_error"] and "The search worked" in nothing["content"]
    assert ask("find_files", name="refund")["content"].splitlines() == [
        "2 found", "shop/refunds.py", "tests/shop/test_refunds.py"]


def test_head_and_tail_keeps_both_ends_and_counts_the_gap():
    text = "start" + "x" * 5000 + "end"
    short = head_and_tail(text, 1000)
    assert short.startswith("start") and short.endswith("end") and "4008 characters cut from the middle" in short
    assert head_and_tail("short") == "short"


def test_commands_report_their_exit_code_and_never_wait_for_typing(tmp_path):
    command = Command(tmp_path, timeout=60)
    assert command.run_command('python -c "print(6 * 7)"') == "exit code 0\n42"
    assert command.run_command('python -c "import sys; sys.exit(3)"').startswith("exit code 3")
    assert "EOFError" in command.run_command("python -c \"input('name? ')\"")
    with pytest.raises(ValueError, match="no program called"):
        command.run_command("no-such-program --help")


def test_a_timeout_stops_the_children_too(tmp_path):
    child = "import time; time.sleep(60)"
    parent = f"import subprocess, sys; subprocess.run([sys.executable, '-c', '{child}'])"
    began = time.time()
    with pytest.raises(ValueError, match="no end after 2 seconds"):
        Command(tmp_path, timeout=2).run_command(f'python -c "{parent}"')
    assert time.time() - began < 30               # not the child's whole minute


def test_errors_never_show_the_real_folder(root, ask, tmp_path):
    ask("view_file", path=ORDERS)
    for name, args in [("view_file", {"path": "shop/refund.py"}), ("view_file", {"path": "../../x"}),
                       ("search_text", {"text": "a", "folder": "shoes"}), ("create_file", {"path": ORDERS, "content": ""}),
                       ("replace_text", {"path": ORDERS, "old_text": "zzz", "new_text": ""})]:
        result = ask(name, **args)
        assert result["is_error"] and str(tmp_path) not in result["content"]


def run(*args, stdin=None):
    done = subprocess.run([sys.executable, "-B", *args], cwd=PROJECT, capture_output=True, text=True, input=stdin)
    return done.returncode, (done.stdout + done.stderr).strip().splitlines()


def test_the_same_small_job_no_longer_breaks_the_shop(tmp_path):
    """The Video 2 ending, with the new tools: a slip is refused, and the receipt still prints."""
    work, lines = tmp_path / "work", []
    for script in ("refund-edit", "docstring-edit"):
        lines.clear()
        assert main(["run", "x", "--script", script, "--workspace", str(work)],
                    input_fn=lambda prompt: "y", print_fn=lines.append) == 0
        assert any(line.endswith("run_tests  -> 6 passed") for line in lines)
    assert any("ERROR" in line and "old_text is not in shop/orders.py" in line for line in lines)
    changed = [line for line in lines if line[:1] in "+-" and not line.startswith(("+++", "---"))]
    assert changed == ['+        """The line for one product. KeyError if the order has none."""']
    assert run("examples/receipt.py", str(work)) == (0, ["2 x TEE-02 37.00", "total 37.00"])


def test_the_slip_test_table():
    code, lines = run("-m", "examples.slip_test")
    assert code == 0 and len(lines) == 7
    assert sum("HARMED, no error    refused, file safe" in line for line in lines) == 5
    assert lines[-1].startswith("has the wrong idea") and lines[-1].count("HARMED, no error") == 2


def test_the_wrong_idea_is_caught_by_the_shop_tests(root, ask):
    """No edit tool can judge an idea. The sensor can."""
    ask("view_file", path=ORDERS)
    assert not ask("replace_text", path=ORDERS, old_text="if line.sku == sku:", new_text="if line.sku != sku:")["is_error"]
    assert "failed" in ask("run_tests")["content"].splitlines()[0]


@pytest.mark.parametrize("demo, words", [
    ("new_python3", "one mug, one cap"), ("view_parts", "use start=101"), ("better_errors", "The folders are: shop/, tests/"),
    ("cut_read", "more characters not shown]"), ("edit_outcomes", "changed one place in shop/orders.py"),
    ("safe_edits", "the person's line is still there: True"), ("search_or_dump", "2 found"),
    ("head_or_tail", "50 of 100 customers got a cent too little"), ("what_it_wrote", "the refund fix"),
    ("one_program", "shop/orders.py total"), ("tool_sizes", "Level 3"), ("growing_bill", "done after 15 steps")])
def test_the_demos_run(demo, words):
    code, lines = run("-m", "examples." + demo)
    assert code == 0 and any(words in line for line in lines), lines
