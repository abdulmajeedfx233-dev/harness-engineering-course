"""A free stand-in model for the agent loop: it replays prepared ToolReplies."""
from agent.model import ScriptExhausted
from agent.schema import DONE, WANTS_TOOLS, ToolReply, tool_call


def ask(call_id, name, args, text=""):
    """A scripted reply that asks for one tool."""
    return ToolReply(text, [tool_call(call_id, name, args)], WANTS_TOOLS)


def answer(text):
    """A scripted final answer."""
    return ToolReply(text, [], DONE)


class ScriptedToolModel:
    """Like Level 1's ScriptedModel, but it also receives the tool list."""

    def __init__(self, replies, start=0):
        self.replies = list(replies)
        self.start = start     # Level 5: resume at reply start + 1
        self.calls = []        # every request received, in order
        self.tools_seen = []   # the tool names offered with each request

    def complete(self, messages, tools):
        record = []
        for message in messages:
            record.append(dict(message))    # a copy, so our record can't change later
        self.calls.append(record)
        names = []
        for tool in tools:
            names.append(tool["name"])
        self.tools_seen.append(names)
        number = len(self.calls) + self.start
        if number > len(self.replies):
            raise ScriptExhausted("no reply prepared for call " + str(number))
        return self.replies[number - 1]
