"""Replay recorded provider responses through an adapter. Offline: no key, no network."""
from agent.model import ScriptExhausted


class ReplayModel:
    """Looks like a real provider to the loop, but answers from a list of bodies."""

    def __init__(self, style, responses):
        self.style = style                 # an adapter, e.g. MessagesStyle()
        self.responses = list(responses)   # response bodies in that adapter's shape
        self.requests = []                 # every request body we would have sent

    def complete(self, messages, tools):
        body = self.style.to_request(messages, tools)
        self.requests.append(body)
        number = len(self.requests)
        if number > len(self.responses):
            raise ScriptExhausted("no response recorded for call " + str(number))
        return self.style.from_response(self.responses[number - 1])
