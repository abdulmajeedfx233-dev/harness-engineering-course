"""The tool registry: which tools exist, and the one place where they run."""
from agent.schema import tool_result
from agent.tools.validate import validate

MAX_RESULT_CHARS = 3000    # the safety net: no result is ever longer than this


class Tool:
    """One tool: a name and description for the model, a schema, and a function."""

    def __init__(self, name, description, schema, func, needs_ok=False,
                 idempotent=False, already_done=None, waits=False):
        self.name = name                   # what the model calls it
        self.description = description     # when and how to use it, for the model
        self.schema = schema               # JSON Schema for its inputs
        self.func = func                   # the Python function that does the work
        self.needs_ok = needs_ok           # True: a person must approve each call
        self.idempotent = idempotent       # Level 5: running it twice is the same as once
        self.already_done = already_done   # Level 5: already_done(args) -> was its effect made?
        self.waits = waits                 # Level 6: waiting for something outside; repeats are not a loop


def clip(text, limit=MAX_RESULT_CHARS):
    """Cut a long result, and say how much was cut."""
    if len(text) <= limit:
        return text
    hidden = len(text) - limit
    return text[:limit] + f"\n[cut: {hidden} more characters not shown]"


class Registry:
    def __init__(self, max_chars=MAX_RESULT_CHARS):
        self.tools = {}                    # name -> Tool
        self.max_chars = max_chars         # Level 3's tools keep their own, tighter limits

    def add(self, tool):
        self.tools[tool.name] = tool

    def definitions(self):
        """What the model is shown: each tool's name, description and schema."""
        defs = []
        for tool in self.tools.values():
            defs.append({"name": tool.name, "description": tool.description,
                         "schema": tool.schema})
        return defs

    def dispatch(self, call, approve=None, before_run=None):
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
        if before_run:
            before_run()                         # Level 5: the log says "about to run" first
        try:
            output = tool.func(**call["args"])   # {"path": "x"} becomes path="x"
        except Exception as err:                 # anything that goes wrong inside
            return tool_result(call["id"], f"{name} failed: "
                               f"{type(err).__name__}: {err}", is_error=True)
        return tool_result(call["id"], clip(str(output), self.max_chars))
