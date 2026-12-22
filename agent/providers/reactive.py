"""A stand-in model that follows prepared rules on exact text. No language understanding."""


class RuleModel:
    """It looks only at what arrived since its own last reply, and keeps no place in a list.

    rules: (where, text, make). where: "harness" or "result"; make(call_id, messages) replies.
    The first rule whose text appears in the new messages wins; no rule: `otherwise`."""

    def __init__(self, rules, otherwise):
        self.rules = rules
        self.otherwise = otherwise
        self.calls = []        # every request received, in order

    def complete(self, messages, tools):
        self.calls.append([dict(message) for message in messages])
        last = max((i for i, m in enumerate(messages) if m["role"] == "assistant"), default=-1)
        new = messages[last + 1:]                # what arrived since our own last reply
        heard = {"harness": [m["content"] for m in new
                             if m["role"] == "user" and m["content"].startswith("[harness]")],
                 "result": [m["content"] for m in new if m["role"] == "tool"]}
        number = sum(1 for m in messages if m["role"] == "assistant") + 1
        for where, text, make in self.rules:
            if any(text in heard_text for heard_text in heard[where]):
                return make(f"call_{number}", messages)
        return self.otherwise(f"call_{number}", messages)
