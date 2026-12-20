"""The same two slips, sent to the old tools and the new ones. Read only the answers."""
import tempfile

from agent.cli import copy_project
from agent.schema import tool_call
from agent.tools.coding import coding_tools
from agent.tools.precise import precise_tools

shop = copy_project(tempfile.mkdtemp())
slips = [
    ("a missing letter: shop/refund.py",
     tool_call("c", "read_file", {"path": "shop/refund.py"}),
     tool_call("c", "view_file", {"path": "shop/refund.py"})),
    ("a folder that isn't there: shoes",
     tool_call("c", "list_dir", {"path": "shoes"}),
     tool_call("c", "find_files", {"name": "refund", "folder": "shoes"})),
]
for slip, old_call, new_call in slips:
    print(slip)
    print("Level 2:", coding_tools(shop).dispatch(old_call)["content"])
    print("Level 3:", precise_tools(shop).dispatch(new_call)["content"])
    print()
