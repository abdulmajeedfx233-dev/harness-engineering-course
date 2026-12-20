"""python -m agent run "task": the coding agent, on a throwaway copy of the shop."""
import argparse
import difflib
import os
import shutil
import tempfile

from agent.demo import ORDERS_DOCSTRING, REFUND_FIX
from agent.demo_edit import DOCSTRING_EDIT, REFUND_EDIT
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel
from agent.tools.coding import coding_tools
from agent.tools.precise import precise_tools
from agent.transcript import Transcript

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYSTEM_PROMPT = ("You maintain the example-shop code for example.com. Look before "
                 "you change anything, and run the tests after every change.")


def copy_project(dest):
    """The agent works on a copy: the shop code, its tests and the pytest settings."""
    skip = shutil.ignore_patterns("__pycache__")
    shutil.copytree(os.path.join(PROJECT, "shop"), os.path.join(dest, "shop"),
                    ignore=skip)
    shutil.copytree(os.path.join(PROJECT, "tests", "shop"),
                    os.path.join(dest, "tests", "shop"), ignore=skip)
    shutil.copy(os.path.join(PROJECT, "pyproject.toml"), dest)
    return dest


def snapshot(workspace):
    """The text of every file in the workspace's shop/ folder, by path."""
    texts = {}
    for name in sorted(os.listdir(os.path.join(workspace, "shop"))):
        if name.endswith(".py"):
            with open(os.path.join(workspace, "shop", name), encoding="utf-8") as f:
                texts["shop/" + name] = f.read()
    return texts


def show_changes(before, after):
    """A unified diff of every file that this run changed or added."""
    lines = []
    for path in after:
        old = before.get(path, "")
        if old != after[path]:
            lines.extend(difflib.unified_diff(old.splitlines(), after[path].splitlines(),
                                              "before/" + path, "after/" + path, lineterm=""))
    return lines


# The prepared answers the stand-in model can replay, and the tools they were written for.
SCRIPTS = {"refund": (REFUND_FIX, coding_tools),
           "docstring": (ORDERS_DOCSTRING, coding_tools),
           "refund-edit": (REFUND_EDIT, precise_tools),
           "docstring-edit": (DOCSTRING_EDIT, precise_tools)}


def question(call):
    """What a person reads before they say yes: the change itself, if it's small."""
    name, args = call["name"], call["args"]
    if name == "replace_text":
        changes = difflib.ndiff(args["old_text"].splitlines(), args["new_text"].splitlines())
        shown = [line for line in changes if not line.startswith("?")]
        return "\n".join(shown) + f"\nallow this change in {args['path']}? [y/N] "
    if name == "run_command":
        return f"allow run_command: {args['command']} ? [y/N] "
    lines = len(args["content"].splitlines())
    kind = "new file" if name == "create_file" else "whole file"
    return f"allow {name} {args['path']} ({lines} lines, {kind})? [y/N] "


def target(args):
    """The one input worth showing in the report."""
    for box in ("path", "text", "name", "command"):
        if box in args:
            return args[box]
    return ""


def make_parser():
    parser = argparse.ArgumentParser(description="The coding agent (scripted model).")
    parser.add_argument("command", choices=["run"])
    parser.add_argument("task", help="what you want done (the scripted model ignores it)")
    parser.add_argument("--max-steps", type=int, default=20)
    parser.add_argument("--script", choices=sorted(SCRIPTS), default="refund",
                        help="which prepared answers the stand-in model replays")
    parser.add_argument("--workspace", help="a folder to work in (default: a new temp folder)")
    return parser


def main(argv=None, input_fn=input, print_fn=print):
    args = make_parser().parse_args(argv)
    workspace = args.workspace or tempfile.mkdtemp(prefix="example-shop-")
    if not os.path.exists(os.path.join(workspace, "shop")):
        copy_project(workspace)
    print_fn(f"workspace: {workspace} (a copy; your real shop/ is never touched)")
    before = snapshot(workspace)

    def approve(call):                       # Level 2 stub: NOT real safety (Level 10)
        return input_fn(question(call)).strip().lower() == "y"

    def report(step, call, result):
        first_line = result["content"].splitlines()[0] if result["content"] else ""
        flag = "ERROR " if result["is_error"] else ""
        print_fn(f"step {step}  {call['name']} {target(call['args'])} -> {flag}{first_line}")

    replies, toolset = SCRIPTS[args.script]
    result = run_agent(args.task, ScriptedToolModel(replies),
                       toolset(workspace), system=SYSTEM_PROMPT,
                       max_steps=args.max_steps, approve=approve,
                       transcript=Transcript(os.path.join(workspace, "runs", "agent.jsonl")),
                       report=report)
    print_fn(f"{result.stop} after {result.steps} steps: {result.text}")
    for line in show_changes(before, snapshot(workspace)):
        print_fn(line)
    return 0 if result.stop == "done" else 1
