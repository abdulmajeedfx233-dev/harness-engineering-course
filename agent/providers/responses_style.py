"""Adapter for another API shape: OpenAI's Responses API (as documented, Dec 2026).

Like messages_style.py, it only builds and reads bodies: no network, no key.
Simplified: real runs with reasoning models also pass back reasoning items.
"""
import json

from agent.schema import CUT_OFF, DONE, WANTS_TOOLS, ToolReply, tool_call


def parse_args(text):
    """Arguments arrive as a JSON string. Bad JSON is kept as text for the checker."""
    try:
        return json.loads(text)
    except ValueError:
        return text            # not a dict, so validate() will report it to the model


class ResponsesStyle:
    def __init__(self, model_name="<a model name>", max_output_tokens=1024):
        self.model_name = model_name
        self.max_output_tokens = max_output_tokens

    def from_response(self, data):
        """A response body in this shape -> our ToolReply."""
        texts = []
        calls = []
        for item in data["output"]:              # output is a list of items
            if item["type"] == "message":
                for part in item["content"]:
                    if part["type"] == "output_text":
                        texts.append(part["text"])
            elif item["type"] == "function_call":
                calls.append(tool_call(item["call_id"], item["name"],
                                       parse_args(item["arguments"])))
        if data.get("incomplete_details"):       # e.g. it hit max_output_tokens
            stop = CUT_OFF
        elif calls:                              # no stop reason here: look for calls
            stop = WANTS_TOOLS
        else:
            stop = DONE
        usage = None
        if data.get("usage"):
            usage = {"input_tokens": data["usage"]["input_tokens"],
                     "output_tokens": data["usage"]["output_tokens"]}
        return ToolReply("".join(texts), calls, stop, usage)

    def to_request(self, messages, tools):
        """Our history and tool list -> a request body in this shape."""
        body = {"model": self.model_name, "max_output_tokens": self.max_output_tokens,
                "input": [], "tools": []}
        for tool in tools:
            body["tools"].append({"type": "function", "name": tool["name"],
                                  "description": tool["description"],
                                  "parameters": tool["schema"], "strict": True})
        for m in messages:
            if m["role"] == "system":
                body["instructions"] = m["content"]
            elif m["role"] == "tool":
                output = m["content"]
                if m["is_error"]:
                    output = "ERROR: " + output  # no error flag in this shape: say it in words
                body["input"].append({"type": "function_call_output",
                                      "call_id": m["tool_call_id"], "output": output})
            elif m["role"] == "assistant":
                if m["content"]:
                    body["input"].append({"role": "assistant", "content": m["content"]})
                for call in m.get("tool_calls", []):
                    body["input"].append({"type": "function_call", "call_id": call["id"],
                                          "name": call["name"],
                                          "arguments": json.dumps(call["args"])})
            else:
                body["input"].append({"role": m["role"], "content": m["content"]})
        return body
