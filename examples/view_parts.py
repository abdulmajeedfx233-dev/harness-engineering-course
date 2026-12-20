"""view_file on a long file: one part at a time, and it says which part."""
from agent.schema import tool_call
from agent.tools.precise import precise_tools

tools = precise_tools(".")
for start in (1, 101):
    call = tool_call("call_1", "view_file", {"path": "agent/cli.py", "start": start})
    lines = tools.dispatch(call)["content"].splitlines()
    print(lines[0])
    print("\n".join(lines[1:4]))
    print("...", len(lines) - 4, "more lines")
    print()
