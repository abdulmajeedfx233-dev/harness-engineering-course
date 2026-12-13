import pytest

from agent.model import ScriptExhausted, ScriptedModel


def test_scripted_model_replays_answers_and_records_calls():
    model = ScriptedModel(["one", "two"])
    assert model.complete([{"role": "user", "content": "a"}]).text == "one"
    assert model.complete([{"role": "user", "content": "b"}]).text == "two"
    assert model.calls[0][-1]["content"] == "a"
    assert model.calls[1][-1]["content"] == "b"
    with pytest.raises(ScriptExhausted):
        model.complete([])
