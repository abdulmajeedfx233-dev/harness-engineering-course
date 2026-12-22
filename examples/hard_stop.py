"""Video 1's rule alone: a call may start if THIS call fits. Same estimate, same job, no last words."""
import os

from agent import cli
from agent.budget import BudgetExceeded
from agent.control.policy import Limits, Meter, request_tokens
from examples._scratch import copy

LIMIT = 15_000
meter = Meter(Limits(tokens=LIMIT))


class OneCallMustFit:
    """Wraps the stand-in model with Video 1's check: refuse only if this one call cannot be afforded."""

    def __init__(self, model):
        self.model, self.step = model, 0

    def complete(self, messages, tools):
        self.step += 1
        each = request_tokens(messages, tools) + meter.budget.reserve_for_reply
        left = LIMIT - meter.budget.spent
        verdict = "go" if each <= left else "stop"
        print(f"step {self.step}: this call needs {each:,}, {left:,} left: {verdict}")
        if verdict == "stop":
            raise BudgetExceeded(f"next call needs about {each:,} tokens, {left:,} left")
        reply = self.model.complete(messages, tools)
        meter.record(request_tokens(messages, tools), reply)
        return reply


real = cli.make_model
cli.make_model = lambda replies, start=0: OneCallMustFit(real(replies, start))
print(f"limit {LIMIT:,} tokens; the rule: one call must fit (this request, plus 200 for the reply)")
workspace = copy()
try:
    cli.main(["run", "Work on the next failing feature.", "--script", "stuck-on-refund", "--memory", "all",
              "--session", "s5", "--workspace", workspace], input_fn=lambda prompt="": "y", print_fn=lambda line: None)
except BudgetExceeded as err:
    print(f"BudgetExceeded: {err}")
    print("The run ended in the middle of a thought. The model never got to say what it did,")
    print("what is left, or what to try next.")
print(f"spent {meter.budget.spent:,} of {LIMIT:,} tokens (estimate)")
