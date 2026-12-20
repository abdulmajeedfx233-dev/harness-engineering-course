"""Which shop functions have no help text? View every file, or run one small program."""
import tempfile
from pathlib import Path

from agent.cli import copy_project
from agent.schema import tool_call
from agent.tools.precise import precise_tools

tools = precise_tools(copy_project(tempfile.mkdtemp()))


def ask(name, args):
    return tools.dispatch(tool_call("call_1", name, args), approve=lambda call: True)["content"]


files = ask("find_files", {"name": ".py", "folder": "shop"}).splitlines()[1:]
views = [ask("view_file", {"path": path}) for path in files]
print("view every file:", 1 + len(views), "calls,", len("".join(views)), "characters to read")

program = Path("examples/count_help.py").read_text(encoding="utf-8")
ask("create_file", {"path": "count_help.py", "content": program})
answer = ask("run_command", {"command": "python count_help.py"})
print("one program:     2 calls,", len(answer), "characters to read,",
      len(program), "characters to write")
print(answer)
