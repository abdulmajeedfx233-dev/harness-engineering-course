import pytest

from agent.budget import BudgetExceeded, TokenBudget, estimate_tokens
from agent.chat import chat_turn
from agent.messages import Conversation
from agent.model import ScriptedModel


def test_estimate_rounds_up():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 2  # 4 chars / 3 per token = 1.33, rounded up


def test_budget_is_checked_before_the_call():
    model = ScriptedModel(["never sent"])
    budget = TokenBudget(limit=50, reserve_for_reply=0)
    with pytest.raises(BudgetExceeded):      # the test passes only if this error happens
        chat_turn(Conversation(), model, "x" * 300, budget)
    assert model.calls == []   # nothing was sent, nothing was paid
