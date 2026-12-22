"""Our own shapes for tool calls and replies. Adapters translate providers into these."""

# Why the model stopped, in our own words.
DONE = "done"              # a final answer: the run can end
WANTS_TOOLS = "tools"      # it asked us to run one or more tools
CUT_OFF = "cut_off"        # it hit the reply cap: trust neither the text nor the calls


def tool_call(call_id, name, args):
    """The model asks the harness to run one tool. args is a dict of inputs."""
    return {"id": call_id, "name": name, "args": args}


def tool_result(call_id, content, is_error=False):
    """The harness's answer to one tool call, as a message for the history."""
    return {"role": "tool", "tool_call_id": call_id,
            "content": content, "is_error": is_error}


class ToolReply:
    """One model reply in our format: Level 1's three things, plus tool calls."""

    def __init__(self, text="", tool_calls=None, stop_reason=DONE, usage=None, raw=None):
        if tool_calls is None:
            tool_calls = []                # a fresh empty list for each reply
        self.text = text                   # what the model wrote (may be empty)
        self.tool_calls = tool_calls       # what it asked us to run
        self.stop_reason = stop_reason     # DONE, WANTS_TOOLS or CUT_OFF
        self.usage = usage                 # token counts, if a provider sent them
        self.raw = raw                     # Level 6: the provider's own blocks (thinking), kept untouched


def assistant_message(reply):
    """The model's reply as a message for the history, tool calls included."""
    message = {"role": "assistant", "content": reply.text, "tool_calls": reply.tool_calls}
    if reply.raw is not None:              # Level 6: thinking blocks must go back unchanged
        message["raw"] = reply.raw
    return message
