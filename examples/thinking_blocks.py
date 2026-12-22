"""Keep the thinking blocks. A hand-written response body, before and after the fix."""
import json

from agent.providers.messages_style import MessagesStyle
from agent.schema import ToolReply, assistant_message

BODY = {"content": [{"type": "thinking", "thinking": "I should look at the refund code first.", "signature": "sig-1"},
                    {"type": "text", "text": "Let me look at the refund code."},
                    {"type": "tool_use", "id": "t1", "name": "view_file", "input": {"path": "shop/refunds.py"}}],
        "stop_reason": "tool_use", "usage": {"input_tokens": 2500, "output_tokens": 120}}
style = MessagesStyle()
reply = style.from_response(BODY)
history = [{"role": "user", "content": "Fix the refund rounding."}]
print("HAND-WRITTEN response body, three blocks: " + ", ".join(b["type"] for b in BODY["content"]))


def next_request(reply):
    messages = history + [assistant_message(reply),
                          {"role": "tool", "tool_call_id": "t1", "content": "shop/refunds.py, lines 1 to 17", "is_error": False}]
    return style.to_request(messages, [])


before = ToolReply(reply.text, reply.tool_calls, reply.stop_reason, reply.usage)      # Video 5's assistant_message: no raw
print("\nBEFORE the fix (the reply keeps only the text and the calls):")
print("  blocks sent back:", [b["type"] for b in next_request(before)["messages"][1]["content"]])
print("\nAFTER the fix (ToolReply.raw carries the provider's own blocks, untouched):")
sent = next_request(reply)["messages"][1]["content"]
print("  blocks sent back:", [b["type"] for b in sent])
print("  identical to what came in:", json.dumps(sent) == json.dumps(BODY["content"]))
