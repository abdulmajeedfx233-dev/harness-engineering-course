"""Two more checks: the file changed behind our back, and an edit that breaks Python."""
import tempfile
from pathlib import Path

from agent.cli import copy_project
from agent.schema import tool_call
from agent.tools.precise import precise_tools

root = copy_project(tempfile.mkdtemp())
tools = precise_tools(root)
file = Path(root) / "shop" / "refunds.py"


def edit(old, new):
    call = tool_call("call_1", "replace_text",
                     {"path": "shop/refunds.py", "old_text": old, "new_text": new})
    print(tools.dispatch(call, approve=lambda call: True)["content"])


print("1. the model views the file, then a person changes it")
tools.dispatch(tool_call("call_0", "view_file", {"path": "shop/refunds.py"}))
file.write_text(file.read_text(encoding="utf-8") + "# checked by Ada\n", encoding="utf-8")
edit("Refunds for returned items.", "Refunds for items that come back.")

print("2. the model views it again, then forgets the spaces at the start of a line")
tools.dispatch(tool_call("call_0", "view_file", {"path": "shop/refunds.py"}))
edit("    line = order.line_for(sku)", "line = order.line_for(sku)")
print("the person's line is still there:", "checked by Ada" in file.read_text(encoding="utf-8"))
