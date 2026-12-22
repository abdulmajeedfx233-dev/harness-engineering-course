"""Adapter for one API shape: Anthropic's Messages API (as documented, Dec 2026).

It only builds request bodies and reads response bodies. Nothing here touches
the network, so it needs no key; the tests feed it hand-written responses.
"""
from agent.schema import CUT_OFF, DONE, WANTS_TOOLS, ToolReply, tool_call

STOP_REASONS = {"end_turn": DONE, "tool_use": WANTS_TOOLS, "max_tokens": CUT_OFF}


class MessagesStyle:
    def __init__(self, model_name="<a model name>", max_tokens=1024):
        self.model_name = model_name
        self.max_tokens = max_tokens

    def from_response(self, data):
        """A response body in this shape -> our ToolReply."""
        texts = []
        calls = []
        for block in data["content"]:            # content is a list of blocks
            if block["type"] == "text":
                texts.append(block["text"])
            elif block["type"] == "tool_use":
                calls.append(tool_call(block["id"], block["name"], block["input"]))
        stop = STOP_REASONS.get(data["stop_reason"], data["stop_reason"])
        kept = [b for b in data["content"] if b["type"] in ("thinking", "redacted_thinking")]
        raw = list(data["content"]) if kept else None     # Level 6: keep the blocks, send them back
        return ToolReply("".join(texts), calls, stop, data.get("usage"), raw)

    def to_request(self, messages, tools):
        """Our history and tool list -> a request body in this shape."""
        body = {"model": self.model_name, "max_tokens": self.max_tokens,
                "messages": [], "tools": []}
        for tool in tools:
            body["tools"].append({"name": tool["name"], "description": tool["description"],
                                  "input_schema": tool["schema"]})
        last_was_tool = False
        for m in messages:
            if m["role"] == "system":
                body["system"] = m["content"]    # a separate top-level field here
            elif m["role"] == "tool":
                block = {"type": "tool_result", "tool_use_id": m["tool_call_id"],
                         "content": m["content"], "is_error": m["is_error"]}
                if last_was_tool:                # results of one reply share ONE message
                    body["messages"][-1]["content"].append(block)
                else:
                    body["messages"].append({"role": "user", "content": [block]})
            elif m["role"] == "assistant" and m.get("raw"):
                body["messages"].append({"role": "assistant", "content": m["raw"]})   # untouched
            elif m["role"] == "assistant":
                blocks = []
                if m["content"]:
                    blocks.append({"type": "text", "text": m["content"]})
                for call in m.get("tool_calls", []):
                    blocks.append({"type": "tool_use", "id": call["id"],
                                   "name": call["name"], "input": call["args"]})
                body["messages"].append({"role": "assistant", "content": blocks})
            else:
                body["messages"].append({"role": m["role"], "content": m["content"]})
            last_was_tool = m["role"] == "tool"
        return body
