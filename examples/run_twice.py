"""Doing it twice: harmless for a reading tool, an error for an edit, and what resume does for a send."""
import os
import subprocess
import sys
import tempfile

from agent.cli import copy_project
from agent.loop import run_agent
from agent.memory.resume import prepare
from agent.memory.session import SessionLog
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import tool_call
from agent.tools.precise import box, form, precise_tools
from agent.tools.registry import Tool, Registry

ORDERS = "shop/orders.py"


def sending_tools(folder):
    """A tool that 'sends a message' by adding a line to sent.txt. Not safe to run twice."""
    path = os.path.join(folder, "sent.txt")

    def send(message_id):
        with open(path, "a", encoding="utf-8") as f:
            f.write(message_id + "\n")
        return "sent " + message_id

    def sent(args):
        return os.path.exists(path) and args["message_id"] in open(path, encoding="utf-8").read().split()

    registry = Registry()
    registry.add(Tool("send", "Send one message.", form({"message_id": box("The message id")}, ["message_id"]), send, already_done=sent))
    return registry, path


SCRIPT = [ask("call_1", "send", {"message_id": "m1"}), answer("sent")]

if len(sys.argv) > 2 and sys.argv[1] == "--child":          # the run that crashes
    folder = sys.argv[2]
    registry, _ = sending_tools(folder)
    log = SessionLog(os.path.join(folder, "log.jsonl"), "c1")
    run_agent("send m1", ScriptedToolModel(SCRIPT), registry, log=log, crash_in_tool=1, approve=lambda c: True)
    raise SystemExit(0)

yes = lambda call: True          # a person says yes to each edit
ws = copy_project(tempfile.mkdtemp())
tools = precise_tools(ws)
first = tools.dispatch(tool_call("c1", "run_tests", {}))["content"]
second = tools.dispatch(tool_call("c2", "run_tests", {}))["content"]
print("run_tests twice:", first.splitlines()[0], "|", second.splitlines()[0], "| same:", first == second)
tools.dispatch(tool_call("v", "view_file", {"path": ORDERS}))
edit = {"path": ORDERS, "old_text": "    def total(self) -> Decimal:", "new_text": '    def total(self) -> Decimal:\n        """What was paid."""'}
print("replace_text, first time: ", tools.dispatch(tool_call("e1", "replace_text", edit), yes)["content"].splitlines()[0])
print("replace_text, second time:", tools.dispatch(tool_call("e2", "replace_text", edit), yes)["content"].splitlines()[0])

folder = tempfile.mkdtemp()
child = subprocess.run([sys.executable, "-m", "examples.run_twice", "--child", folder], capture_output=True, text=True)
print(f"\nthe sending run crashed after the tool ran, before its result was logged: exit code {child.returncode}")
registry, path = sending_tools(folder)
rep, resume, lines, _ = prepare(folder, os.path.join(folder, "log.jsonl"), registry)
for line in lines[1:]:
    print(" ", line)
log = SessionLog(os.path.join(folder, "log.jsonl"), "c1")
result = run_agent("send m1", ScriptedToolModel(SCRIPT, start=len(rep.replies)), registry, log=log, resume=resume)
sent = open(path, encoding="utf-8").read().split()
print(f"after resume: {result.stop}; lines in sent.txt: {len(sent)} ({', '.join(sent)}): the message went out once")
