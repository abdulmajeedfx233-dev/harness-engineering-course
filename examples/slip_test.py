"""Six slips, two toolsets. After each slip, look at the file: was anything harmed?"""
import ast
import tempfile
from pathlib import Path

from agent.cli import copy_project
from agent.demo import NEW_ORDERS
from agent.schema import tool_call
from agent.tools.coding import coding_tools
from agent.tools.precise import precise_tools

PATH = "shop/orders.py"
OLD = "    def line_for(self, sku: str) -> OrderLine:"
HELP = '        """The line for one product."""'
TEST, WRONG = "if line.sku == sku:", "if line.sku != sku:"


def harmed(before, after):
    """True if a line got lost that nobody asked to change, or Python can't read it."""
    lost = [line for line in before.splitlines() if line not in after.splitlines()]
    try:
        ast.parse(after)
    except SyntaxError:
        return True
    return bool(lost)


def edit(old, new):
    return "replace_text", {"path": PATH, "old_text": old, "new_text": new}


def whole(text):
    return "write_file", {"path": PATH, "content": text}


def try_slip(toolset, look, make_call, meanwhile=None):
    """Look at the file, make the slip, and report what happened to the file."""
    root = Path(copy_project(tempfile.mkdtemp()))
    tools, file = toolset(root), root / PATH
    original = file.read_text(encoding="utf-8")
    tools.dispatch(tool_call("look", look, {"path": PATH}))
    if meanwhile:                                  # a person saves a change in between
        file.write_text(original + meanwhile, encoding="utf-8")
    before = file.read_text(encoding="utf-8")
    name, args = make_call(original)
    result = tools.dispatch(tool_call("slip", name, args), approve=lambda call: True)
    if harmed(before, file.read_text(encoding="utf-8")):
        return "HARMED, no error" if not result["is_error"] else "HARMED"
    return "refused, file safe" if result["is_error"] else "fine"


def with_help(text):
    return text.replace(OLD, OLD + "\n" + HELP)


# slip: (what the model sends to write_file, what it sends to replace_text, meanwhile)
SLIPS = {
    "leaves a function out": (lambda text: whole(NEW_ORDERS),
                              lambda text: ("create_file", whole(NEW_ORDERS)[1]), None),
    "copies a line wrongly": (lambda text: whole(with_help(text).replace("sku: str) -> OrderLine", "sku)")),
                              lambda text: edit("    def line_for(self, sku):", "x"), None),
    "forgets the spaces": (lambda text: whole(with_help(text).replace(HELP, HELP.strip())),
                           lambda text: edit(OLD, OLD + "\n" + HELP.strip()), None),
    "means one of two equal lines": (lambda text: whole(text.replace("@dataclass(frozen=True)", "@dataclass")),
                                         lambda text: edit("@dataclass(frozen=True)", "@dataclass"), None),
    "works from an old copy": (lambda text: whole(with_help(text)),
                               lambda text: edit(OLD, OLD + "\n" + HELP), "# checked by Ada\n"),
    "has the wrong idea": (lambda text: whole(text.replace(TEST, WRONG)),
                           lambda text: edit(TEST, WRONG), None),
}

print(f"{'the slip':30}{'write_file':20}replace_text, create_file")
for slip, (old_call, new_call, meanwhile) in SLIPS.items():
    old = try_slip(coding_tools, "read_file", old_call, meanwhile)
    new = try_slip(precise_tools, "view_file", new_call, meanwhile)
    print(f"{slip:30}{old:20}{new}")
