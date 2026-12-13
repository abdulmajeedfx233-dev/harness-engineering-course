"""What a model looks like to the harness, plus a free stand-in for tests.

To our harness, a model is any object with a complete(messages) method
that returns a Reply. ScriptedModel is one; a real provider will be another.
"""


class Reply:
    """What comes back from one model call."""

    def __init__(self, text, stop_reason="end_turn", usage=None):
        self.text = text                  # what the model wrote
        self.stop_reason = stop_reason    # why it stopped
        self.usage = usage                # real token counts, if a provider sends them


class ScriptExhausted(Exception):
    """Our own error: the scripted model has no answer left."""


class ScriptedModel:
    """A stand-in model that replays prepared answers, in order."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = []                   # every request received, in order

    def complete(self, messages):
        record = []
        for message in messages:
            record.append(dict(message))  # a copy, so our record can't change later
        self.calls.append(record)
        number = len(self.calls)          # 1 for the first call, 2 for the second...
        if number > len(self.answers):
            raise ScriptExhausted("no answer prepared for call " + str(number))
        return Reply(self.answers[number - 1])


class ProviderModel:
    """Placeholder for a real provider. Level 2 fills this in."""

    def __init__(self, name):
        self.name = name

    def complete(self, messages):
        raise NotImplementedError("real providers arrive in Level 2; use ScriptedModel")
