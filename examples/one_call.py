"""One good request, from a dictionary to a running function."""
from agent.schema import tool_call
from agent.tools.coding import coding_tools

registry = coding_tools(".")
call = tool_call("call_1", "list_dir", {"path": "tests"})
print(call)
print(registry.dispatch(call))
