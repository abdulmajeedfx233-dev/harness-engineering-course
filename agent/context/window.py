"""The context policy that ties it together: clear in batches, compact, and stay inside a limit."""
from agent.context.compact import compact
from agent.context.ledger import ledger, total


class WindowFull(Exception):
    """A request is bigger than the window we pretend to have."""


class Window:
    """system_text: the standing instructions, sent first every time.
    limit: the scale-model window in characters (None: no limit, only measuring).
    clear_rule: a ClearRule, or None.  compact_at: fold the history above this size, or None."""

    def __init__(self, system_text="", limit=None, clear_rule=None, compact_at=None, keep_tail=4):
        self.system_text = system_text
        self.limit = limit
        self.clear_rule = clear_rule
        self.compact_at = compact_at
        self.keep_tail = keep_tail
        self.events = []      # every clear and compact, in order
        self.requests = []    # every request checked, in order, as sent
        self.tools = []       # the tool definitions sent with them

    def prepare(self, conv, definitions):
        """Before each request: clear old results if above the high mark, compact if above the second."""
        step = len(self.requests) + 1

        def measure():
            return total(ledger(conv.to_request(), definitions))

        if self.clear_rule:
            done = self.clear_rule.apply(conv.messages, measure)
            if done:
                cleared, before, after = done
                self.events.append({"step": step, "kind": "clear", "cleared": cleared,
                                    "before": before, "after": after})
        if self.compact_at and measure() > self.compact_at and len(conv.messages) > self.keep_tail + 1:
            before = measure()
            conv.messages = compact(conv.messages, self.keep_tail)
            self.events.append({"step": step, "kind": "compact", "before": before, "after": measure()})

    def check(self, request, definitions):
        """After building the request: record it, and refuse it if it does not fit."""
        self.requests.append(request)
        self.tools = definitions
        size = total(ledger(request, definitions))
        if self.limit and size > self.limit:
            raise WindowFull(f"request {len(self.requests)} is {size:,} characters; "
                             f"the window holds {self.limit:,}")
        return size

    def sizes(self):
        return [total(ledger(request, self.tools)) for request in self.requests]
