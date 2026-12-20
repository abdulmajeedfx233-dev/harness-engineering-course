"""A perfect copy of a cut file: no slip at all, and the file still loses its end."""
import tempfile
from pathlib import Path

from agent.schema import tool_call
from agent.tools.coding import coding_tools

folder = Path(tempfile.mkdtemp())
file = folder / "cli.py"
file.write_text(Path("agent/cli.py").read_text(encoding="utf-8"), encoding="utf-8")
print("before:", len(file.read_text(encoding="utf-8").splitlines()), "lines")

tools = coding_tools(folder)                       # the Level 2 tools
seen = tools.dispatch(tool_call("call_1", "read_file", {"path": "cli.py"}))["content"]
copy = {"path": "cli.py", "content": seen}         # every character, exactly as received
tools.dispatch(tool_call("call_2", "write_file", copy), approve=lambda call: True)

after = file.read_text(encoding="utf-8").splitlines()
print("after: ", len(after), "lines")
print("the last line is now:", after[-1])
