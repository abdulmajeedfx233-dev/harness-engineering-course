"""Level 9: the messages (wire.py), and the promise that no earlier file changed."""
import json
import os
import shutil
import subprocess

import pytest

from agent.mcp.wire import KEY, VERSION, error, request, result, to_line

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def git(*words):
    return subprocess.run(["git", *words], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8")


def test_no_earlier_file_changed():
    """Only new files may appear since video-08 (README apart). Compared by file name."""
    tag = git("rev-parse", "--verify", "video-08^{commit}") if shutil.which("git") else None
    if tag is None or tag.returncode:
        pytest.skip("git or the tag video-08 is not there")
    # M modified, D deleted, R renamed, T type change: not A (added), so new files are fine
    done = git("diff", "--name-only", "--diff-filter=MDRT", "video-08")
    changed = [name for name in done.stdout.split() if name != "README.md"]
    assert changed == []


def test_a_text_with_a_line_break_stays_one_line():
    answer = result(7, content=[{"type": "text", "text": "Très joli.\nSecond line, £5."}])
    line = to_line(answer)
    assert "\n" not in line and "\r" not in line
    assert "\\n" in line                          # the break is written as backslash n
    assert json.loads(line)["result"]["content"][0]["text"] == "Très joli.\nSecond line, £5."


def test_every_request_carries_the_version_and_the_capabilities():
    for method in ("tools/list", "tools/call", "server/discover"):
        meta = request(3, method)["params"]["_meta"]
        assert meta[KEY + "protocolVersion"] == VERSION == "2026-07-28"
        assert meta[KEY + "clientCapabilities"] == {}      # "no extras"
        assert KEY + "clientInfo" in meta


def test_an_answer_repeats_the_id_of_its_question():
    assert request(41, "tools/list")["id"] == 41
    assert result(41, tools=[])["id"] == 41
    assert error(41, -32601, "Method not found: x")["id"] == 41
    assert "result" not in error(41, -32601, "no") and "error" not in result(41)
