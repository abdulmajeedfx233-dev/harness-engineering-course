"""One budget for every part of the night, safe to share between threads."""
import math
import threading
import time

from agent.control.policy import Meter, request_tokens


class OutOfBudget(Exception):
    """One call does not fit in what is left. No call was made."""


class SharedMeter(Meter):
    """Level 6's Meter with a lock, and room that is held while a call is on its way."""

    def __init__(self, limits, clock=time.monotonic):
        super().__init__(limits, clock)
        self.lock = threading.RLock()     # a room with one key
        self.held = 0                     # tokens promised to calls that have not finished
        self.calls = 0

    def hold(self, request, definitions=()):
        """Look and reserve in one move. One call must fit, or nothing is called."""
        with self.lock:
            need = request_tokens(request, definitions) + self.budget.reserve_for_reply
            left = (self.limits.tokens or math.inf) - self.budget.spent - self.held
            if need > left:
                raise OutOfBudget(f"a call needs about {need} tokens, {left} are left")
            self.held += need
            return need

    def settle(self, need, reply):
        """Give the room back and count what was really used. reply None: nothing was used."""
        with self.lock:
            self.held -= need
            if reply is not None:
                self.record(need - self.budget.reserve_for_reply, reply)

    def gauges(self, step, request, definitions):
        """Level 6's gauges, with the held room already taken off the tokens left."""
        with self.lock:
            rows = super().gauges(step, request, definitions)
            return [(name, left - self.held if name == "tokens" else left, each)
                    for name, left, each in rows]

    def record(self, tokens_sent, reply):
        with self.lock:
            super().record(tokens_sent, reply)
            self.calls += 1
