"""Clearing old tool results: a stub instead of the result, in batches."""
MARK = "[cleared"


def stub(tool, tool_input, size):
    """The card that stays on the desk: which tool, which input, how big, how to get it back."""
    return f"{MARK}: {tool} {tool_input} gave {size:,} characters. Call it again to get them back.]"


def labels_for(messages):
    """tool call id -> (tool name, the one input worth showing)."""
    labels = {}
    for message in messages:
        for call in message.get("tool_calls", []):
            args = call["args"]
            shown = ""
            for box in ("path", "text", "name", "command"):
                if box in args:
                    shown = args[box]
                    break
            labels[call["id"]] = (call["name"], shown)
    return labels


def clear_old_results(messages, keep, labels, pinned=(), stop_when=None):
    """Replace old tool results with stubs, oldest first, keeping the newest `keep`.
    Results whose call id is in `pinned` are never cleared. stop_when() is checked
    after each stub: True ends the batch. Returns how many results were cleared."""
    results = [m for m in messages if m["role"] == "tool" and not m["content"].startswith(MARK)]
    candidates = results[:max(0, len(results) - keep)]
    cleared = 0
    for message in candidates:
        if message["tool_call_id"] in pinned:
            continue
        tool, shown = labels.get(message["tool_call_id"], ("?", ""))
        message["content"] = stub(tool, shown, len(message["content"]))
        cleared += 1
        if stop_when and stop_when():
            break
    return cleared


class ClearRule:
    """High and low marks, like a thermostat: start above `high`, stop at `low`, then leave alone."""

    def __init__(self, high, low, keep):
        self.high, self.low, self.keep = high, low, keep

    def apply(self, messages, measure, pinned=()):
        """measure() is the current request size. Returns (cleared, before, after) or None."""
        before = measure()
        if before <= self.high:
            return None
        cleared = clear_old_results(messages, self.keep, labels_for(messages), pinned,
                                    stop_when=lambda: measure() <= self.low)
        if cleared == 0:
            return None
        return cleared, before, measure()
