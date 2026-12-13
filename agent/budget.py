"""A rough token estimate and a guard that runs BEFORE each model call."""
import math

CHARS_PER_TOKEN = 3     # a rough guess; tune it against real usage numbers
MESSAGE_OVERHEAD = 4    # a guess for the extra tokens each message costs


def estimate_tokens(text):
    """Characters divided by 3, rounded up."""
    return math.ceil(len(text) / CHARS_PER_TOKEN)


def estimate_request(messages):
    total = 0
    for message in messages:
        total = total + MESSAGE_OVERHEAD + estimate_tokens(message["content"])
    return total


class BudgetExceeded(Exception):
    """Our own error: the next call would go over the run's token limit."""


class TokenBudget:
    """A hard limit on tokens for one run."""

    def __init__(self, limit, reserve_for_reply=200):
        self.limit = limit                          # most tokens this run may use
        self.reserve_for_reply = reserve_for_reply  # room kept for the answer
        self.spent = 0                              # tokens used so far

    def check(self, messages):
        """Run this BEFORE sending. Raises BudgetExceeded if we can't afford it."""
        estimate = estimate_request(messages)
        needed = estimate + self.reserve_for_reply
        left = self.limit - self.spent
        if needed > left:
            raise BudgetExceeded(f"next call needs about {needed} tokens, {left} left")
        return estimate

    def record(self, input_tokens, output_tokens):
        self.spent = self.spent + input_tokens + output_tokens
