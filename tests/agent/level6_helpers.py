"""Small fakes shared by the Level 6 tests: a clock you wind by hand, calls, results, a tiny toolset."""
from agent.schema import tool_call, tool_result
from agent.tools.precise import box, form
from agent.tools.registry import Registry, Tool


class FakeClock:
    """time.monotonic that only moves when the test says so."""

    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now

    def tick(self, seconds):
        self.now += seconds


def call(name, args=None, call_id="c1"):
    return tool_call(call_id, name, args or {})


def result(content, is_error=False, call_id="c1"):
    return tool_result(call_id, content, is_error)


def toolset(clock=None, wait=0):
    """look(what) and edit(text) and a slow `work` that moves the fake clock by `wait` seconds."""
    registry = Registry()
    registry.add(Tool("look", "Look at something.", form({"what": box("what")}, ["what"]),
                      lambda what: f"you looked at {what}"))
    registry.add(Tool("edit", "Change something.", form({"text": box("text")}, ["text"]),
                      lambda text: f"changed {text}", needs_ok=True))

    def work():
        if clock:
            clock.tick(wait)
        return "worked"
    registry.add(Tool("work", "Do some work.", form({}, []), work))
    return registry


def steps_of(conv):
    """The history as short strings: 'user', 'assistant(2 calls)', 'tool'."""
    names = []
    for m in conv.messages:
        calls = len(m.get("tool_calls", []))
        names.append(m["role"] + (f"({calls} calls)" if calls else ""))
    return names
