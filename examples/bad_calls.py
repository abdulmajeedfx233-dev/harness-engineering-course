"""Five calls that go wrong. Each one comes back as a result, not a crash."""
from agent.schema import tool_call
from agent.tools.coding import coding_tools

registry = coding_tools(".")
calls = [
    tool_call("call_1", "open_file", {"path": "shop/refunds.py"}),
    tool_call("call_2", "read_file", {}),
    tool_call("call_3", "read_file", {"path": 7}),
    tool_call("call_4", "read_file", {"path": "shop/refund.py"}),
    tool_call("call_5", "read_file", {"path": "../../secrets.txt"}),
]
for call in calls:
    result = registry.dispatch(call)
    print(result["tool_call_id"], "error:", result["is_error"])
    print("   ", result["content"])
