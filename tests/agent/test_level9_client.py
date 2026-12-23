"""Level 9: the client, with real second programs. One shared server; six start another."""
import json
import subprocess
import sys

import pytest

from agent.mcp.client import (ProtocolError, Server, ServerFailed, ToolSaidNo, open_server,
                              small_env)

SHOP = ["python", "-m", "agent.mcp.server_shop"]


def bad(fault, *more):
    return ["python", "-m", "examples._bad_server", fault, *more]


def order_of(text):
    return json.loads(text)["order"]


@pytest.fixture(scope="module")
def shared():
    with Server("orders", SHOP) as server:
        yield server


def test_one_question_and_two_kinds_of_no(shared):
    assert order_of(shared.call("get_order", {"order": 1042})) == 1042
    with pytest.raises(ToolSaidNo, match="There is no order 9999"):
        shared.call("get_order", {"order": 9999})
    with pytest.raises(ProtocolError, match="Unknown tool: refund_all"):
        shared.call("refund_all", {})
    assert order_of(shared.call("get_order", {"order": 1043})) == 1043   # still alive


def test_a_stray_print_is_a_failure_at_once():
    with Server("orders", bad("print"), seconds=4) as server:
        with pytest.raises(ServerFailed, match="not a message: 'looking up the order'"):
            server.call("get_order", {"order": 1042})
        assert server.process is None                       # it was closed


def test_silence_is_stopped():
    with Server("orders", bad("hang"), seconds=1) as server:
        with pytest.raises(ServerFailed, match="no answer from 'orders' in 1 seconds"):
            server.call("get_order", {"order": 1042})
        assert server.process is None
    assert not alive(server.started)                        # after close, none of ours is left


def test_death_in_the_middle_names_the_exit_code():
    with Server("orders", bad("die"), seconds=4) as server:
        with pytest.raises(ServerFailed, match=r"ended in the middle \(exit code 7\)"):
            server.call("get_order", {"order": 1042})


class Stuck:
    """A stand-in for a program that closed its output but is still running."""
    pid = 1

    def wait(self, timeout=None):
        if timeout:
            raise subprocess.TimeoutExpired("stuck", timeout)
        return -1


def test_a_program_that_closes_its_output_but_stays_is_stopped(monkeypatch):
    stopped = []
    monkeypatch.setattr("agent.mcp.client.stop_all", stopped.append)
    server = Server("orders", SHOP)
    server.process = Stuck()
    assert "closed its output but kept running" in server.ended()
    assert len(stopped) == 1


def test_dies_once_and_answers_on_the_second_start(tmp_path):
    marker = str(tmp_path / "died")
    with Server("orders", bad("once", marker), seconds=4) as server:
        with pytest.raises(ServerFailed):
            server.call("get_order", {"order": 1042})
        assert order_of(server.call("get_order", {"order": 1042})) == 1042
        assert len(server.started) == 2                     # two starts, one answer


class Keeps(Server):
    """Gives up on a slow question but keeps the line open (the real client closes instead)."""

    def wait_for(self, number, limit):
        try:
            return super().wait_for(number, limit)
        except ServerFailed:
            return {"id": number, "result": {"gave up": True}}


def test_a_late_answer_is_not_given_to_the_next_question():
    import time
    server = Keeps("orders", ["python", "-m", "examples._slow_server"], seconds=1)
    try:
        assert server.ask("tools/call", name="get_order", arguments={"order": 1041}) == {
            "gave up": True}
        end = time.monotonic() + 8
        while server.lines.qsize() == 0 and time.monotonic() < end:
            time.sleep(0.1)                                  # the late answer reaches the tray
        assert server.lines.qsize() == 1
        got = server.call("get_order", {"order": 1042})
        assert order_of(got) == 1042 and server.aside == 1
    finally:
        server.close()


def alive(pids):
    """Which of these process numbers still exist (by number, nothing else is read)."""
    out = subprocess.run(["tasklist", "/NH"], capture_output=True, text=True).stdout \
        if sys.platform == "win32" else subprocess.run(["ps", "-A"], capture_output=True,
                                                       text=True).stdout
    words = set(out.split())
    return [pid for pid in pids if str(pid) in words]


def test_the_small_environment_has_no_secret(monkeypatch):
    monkeypatch.setenv("DEMO_SHOP_PASSWORD", "made-up-for-this-test")
    assert "DEMO_SHOP_PASSWORD" not in small_env()
    with pytest.raises(ServerFailed, match="no server called 'weather'"):
        open_server("weather")
