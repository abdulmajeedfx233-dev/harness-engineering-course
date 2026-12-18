"""A long result is cut, and the cut is announced."""
from agent.schema import tool_call
from agent.tools.coding import coding_tools

call = tool_call("call_1", "read_file", {"path": "agent/cli.py"})
content = coding_tools(".").dispatch(call)["content"]
print(len(content), "characters sent back; the end looks like this:")
print(content.splitlines()[-1])
