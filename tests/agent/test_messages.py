import pytest

from agent.messages import Conversation, make_message


def test_request_puts_system_first_and_keeps_order():
    conv = Conversation(system="Be brief.")
    conv.add("user", "hi")
    conv.add("assistant", "hello")
    assert conv.to_request() == [
        {"role": "system", "content": "Be brief."},
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
    ]


def test_unknown_role_is_rejected():
    with pytest.raises(ValueError):
        make_message("robot", "beep")
