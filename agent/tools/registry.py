"""The tool registry: which tools exist, and the one place where they run."""
from agent.schema import tool_result
from agent.tools.validate import validate

MAX_RESULT_CHARS = 3000    # longer results are cut; Level 3 does this properly


class Tool:
    """One tool: a name and description for the model, a schema, and a function."""

    def __init__(self, name, description, schema, func, needs_ok=False):
        self.name = name                   # what the model calls it
        self.description = description     # when and how to use it, for the model
        self.schema = schema               # JSON Schema for its inputs
        self.func = func                   # the Python function that does the work
        self.needs_ok = needs_ok           # True: a person must approve each call


def clip(text):
    """Cut a long result, and say how much was cut."""
    if len(text) <= MAX_RESULT_CHARS:
        return text
    hidden = len(text) - MAX_RESULT_CHARS
    return text[:MAX_RESULT_CHARS] + f"\n[cut: {hidden} more characters not shown]"


class Registry:
    def __init__(self):
        self.tools = {}                    # name -> Tool

    def add(self, tool):
        self.tools[tool.name] = tool

    def definitions(self):
        """What the model is shown: each tool's name, description and schema."""
        defs = []
        for tool in self.tools.values():
            defs.append({"name": tool.name, "description": tool.description,
                         "schema": tool.schema})
        return defs

    def dispatch(self, call, approve=None):
        """Run one tool call. Never raises: every problem becomes an error result."""
        name = call["name"]
        if name not in self.tools:
            valid = ", ".join(sorted(self.tools))
            return tool_result(call["id"], f"Unknown tool '{name}'. "
                               f"Valid tools: {valid}.", is_error=True)
        tool = self.tools[name]
        problems = validate(call["args"], tool.schema)
        if problems:
            return tool_result(call["id"], f"Bad arguments for {name}: "
                               + "; ".join(problems) + ". Fix them and call again.",
                               is_error=True)
        if tool.needs_ok and (approve is None or not approve(call)):
            return tool_result(call["id"], f"A person declined {name}. Do not retry "
                               "it; say what you wanted to do instead.", is_error=True)
        try:
            output = tool.func(**call["args"])   # {"path": "x"} becomes path="x"
        except Exception as err:                 # anything that goes wrong inside
            return tool_result(call["id"], f"{name} failed: "
                               f"{type(err).__name__}: {err}", is_error=True)
        return tool_result(call["id"], clip(str(output)))
