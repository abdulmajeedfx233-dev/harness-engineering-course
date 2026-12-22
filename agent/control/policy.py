"""Four meters (steps, tokens, seconds, money) and one rule: two steps must fit."""
import json
import math
import time

from agent.budget import CHARS_PER_TOKEN, TokenBudget, estimate_tokens
from agent.context.ledger import ledger, total


class Limits:
    """What one run may use. None means: no limit on that meter."""

    def __init__(self, steps=None, tokens=None, seconds=None, money=None, price=None):
        if money is not None and price is None:
            raise ValueError("no dated price: give --price IN,OUT or leave --budget out")
        self.steps, self.tokens, self.seconds = steps, tokens, seconds
        self.money, self.price = money, price   # price: dollars per million tokens (in, out)


def request_tokens(request, definitions):
    """Video 4's ledger total (tool definitions included), divided by Video 1's three."""
    return math.ceil(total(ledger(request, definitions)) / CHARS_PER_TOKEN)


class Meter:
    """Counts what the run has used, and answers one question: go, land or stop?"""

    def __init__(self, limits, clock=time.monotonic):
        self.limits, self.clock = limits, clock
        self.budget = TokenBudget(limits.tokens)   # Video 1's counter: limit, spent, reserve
        self.money = 0.0                           # dollars spent, from the price
        self.longest = 0.0                         # the longest step so far, in seconds
        self.carried = 0.0                         # seconds a crashed run had already used
        self.started = clock()
        self.step_began = None
        self.real = False                          # True once a provider sent real counts

    def elapsed(self):
        return self.carried + self.clock() - self.started

    def gauges(self, step, request, definitions):
        """(name, left, cost of one more step) for each meter that has a limit."""
        lim, used = self.limits, self.budget
        one = request_tokens(request, definitions) + used.reserve_for_reply
        rows = []
        if lim.steps is not None:
            rows.append(("steps", lim.steps - (step - 1), 1))
        if lim.tokens is not None:
            rows.append(("tokens", lim.tokens - used.spent, one))
        if lim.seconds is not None:
            rows.append(("seconds", lim.seconds - self.elapsed(), self.longest))
        if lim.money is not None:
            sent, written = one - used.reserve_for_reply, used.reserve_for_reply
            cost = (sent * lim.price[0] + written * lim.price[1]) / 1_000_000
            rows.append(("money", lim.money - self.money, cost))
        return rows

    def room(self, step, request, definitions):
        """("go" | "land" | "stop", the meter that decided). One rule: two steps must fit."""
        verdict, name = "go", ""
        for gauge, left, each in self.gauges(step, request, definitions):
            if left < each:                       # not even one step: stop, no call
                return "stop", gauge
            if left < 2 * each and verdict == "go":   # one step fits: this is the goodbye
                verdict, name = "land", gauge
        return verdict, name

    def begin(self):
        self.step_began = self.clock()

    def step_done(self):
        """Keep the longest step: it is the price of one more step in seconds."""
        if self.step_began is not None:
            self.longest = max(self.longest, self.clock() - self.step_began)
            self.step_began = None

    def record(self, tokens_sent, reply):
        """Count one reply. Real usage numbers beat our estimate when a provider sends them."""
        if reply.usage:
            sent, written = reply.usage["input_tokens"], reply.usage["output_tokens"]
            self.real = True
        else:
            written = estimate_tokens(reply.text + json.dumps(reply.tool_calls))
            sent = tokens_sent
        self.budget.record(sent, written)
        if self.limits.price:
            price = self.limits.price
            self.money += (sent * price[0] + written * price[1]) / 1_000_000

    def spent_text(self, steps):
        """Each meter against its limit; tokens say whether they are an estimate."""
        lim = self.limits
        of = f" of {lim.steps}" if lim.steps is not None else ""
        parts = [f"steps {steps}{of}"]
        label = "tokens" if self.real else "tokens (estimate)"
        of = f" of {lim.tokens:,}" if lim.tokens else ""
        parts.append(f"{label} {self.budget.spent:,}{of}")
        if lim.seconds is not None:
            parts.append(f"seconds {self.elapsed():.1f} of {lim.seconds:g}")
        if lim.money is not None:
            parts.append(f"money ${self.money:.4f} of ${lim.money:g}")
        return "; ".join(parts)
