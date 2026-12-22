"""The loop guard: count the steps that brought nothing new."""
import json
import re

from agent.control.stop import Say, Stop
from agent.tools.edit import digest

NOISE = [re.compile(r"\b\d+(?:\.\d+)?s\b"),                 # a duration: 1.17s
         re.compile(r"\d{4}-\d{2}-\d{2}"),                  # a date
         re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b"),       # a clock time
         re.compile(r"0x[0-9a-fA-F]+")]                     # a memory address


def plain(text):
    """The text without what changes on every run. Counts and percentages stay."""
    for pattern in NOISE:
        text = pattern.sub("<x>", text)
    return text


class Guard:
    """Tells the model at `tell_at` quiet steps in a row, stops the run at `stop_at`."""

    def __init__(self, changes, waits=(), tell_at=2, stop_at=5, mask=True):
        self.changes, self.waits = set(changes), set(waits)   # tool names
        self.tell_at, self.stop_at, self.mask = tell_at, stop_at, mask
        self.seen = {}      # key -> the step that first brought it
        self.quiet = 0      # steps in a row with nothing new

    def key(self, call, result):
        """A step is new if its call, its inputs and its result together are new."""
        text = plain(result["content"]) if self.mask else result["content"]
        return (call["name"], json.dumps(call["args"], sort_keys=True), digest(text))

    def look(self, step, calls, results):
        """One step is done. Returns Say, Stop or None."""
        if all(call["name"] in self.waits for call in calls):
            return None                              # waiting is not looping
        keys = [self.key(c, r) for c, r in zip(calls, results)]
        old = [k for k in keys if k in self.seen]
        if len(old) < len(keys):                     # at least one new: progress
            self.quiet = 0
            self.remember(step, calls, results, keys)
            return None
        self.quiet += 1
        if self.quiet >= self.stop_at:
            return Stop("no_progress", f"nothing new in the last {self.quiet} steps")
        if self.quiet == self.tell_at:
            return Say(f"[harness] Nothing new in the last {self.quiet} steps: {old[0][0]} "
                       f"gave the same result as in step {self.seen[old[0]]}. Running it "
                       "again cannot change it. Do something different, or say what "
                       "blocks you.")
        return None

    def remember(self, step, calls, results, keys):
        """Keep the new keys. A new, successful edit makes looking again a new question."""
        fresh = [(c, r, k) for c, r, k in zip(calls, results, keys) if k not in self.seen]
        if any(c["name"] in self.changes and not r["is_error"] for c, r, _ in fresh):
            self.seen = {k: n for k, n in self.seen.items() if k[0] in self.changes}
        for _, _, key in fresh:
            self.seen[key] = step
