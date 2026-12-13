"""The conversation history: the harness's main data structure."""

ROLES = ["system", "user", "assistant", "tool"]


def make_message(role, content):
    """One entry in the history: a plain dict with a role and some text."""
    if role not in ROLES:
        raise ValueError("unknown role: " + role)
    return {"role": role, "content": content}


class Conversation:
    def __init__(self, system=""):
        self.system = system    # standing instructions, sent first every time
        self.messages = []      # every message so far, oldest first

    def add(self, role, content):
        message = make_message(role, content)
        self.messages.append(message)
        return message

    def to_request(self):
        """Everything the model will see in the next call, in order."""
        request = []
        if self.system:
            request.append(make_message("system", self.system))
        for message in self.messages:
            request.append(dict(message))   # a copy, so the history stays safe
        return request
