"""replace_text, three times: no match, two matches, and exactly one."""
import tempfile

from agent.cli import copy_project
from agent.schema import tool_call
from agent.tools.precise import precise_tools

tools = precise_tools(copy_project(tempfile.mkdtemp()))
tools.dispatch(tool_call("call_1", "view_file", {"path": "shop/orders.py"}))
edits = [
    ("    order_number: int", "    order_number: str"),
    ("@dataclass(frozen=True)", "@dataclass"),
    ("    order_id: int\n", "    order_id: int  # printed on the receipt\n"),
]
for old, new in edits:
    call = tool_call("call_2", "replace_text",
                     {"path": "shop/orders.py", "old_text": old, "new_text": new})
    result = tools.dispatch(call, approve=lambda call: True)
    print("looking for:", old.strip())
    print(result["content"])
    print()
