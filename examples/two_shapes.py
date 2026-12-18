"""One tool request in two providers' shapes. Our adapters turn both into one shape."""
import json

from agent.providers.messages_style import MessagesStyle
from agent.providers.responses_style import ResponsesStyle

ONE = {"stop_reason": "tool_use",
       "content": [{"type": "tool_use", "id": "toolu_01", "name": "read_file",
                    "input": {"path": "shop/refunds.py"}}]}
OTHER = {"output": [{"type": "function_call", "call_id": "fc_01", "name": "read_file",
                     "arguments": "{\"path\": \"shop/refunds.py\"}"}]}

for style, body in [(MessagesStyle(), ONE), (ResponsesStyle(), OTHER)]:
    reply = style.from_response(body)
    print(type(style).__name__)
    print("   stop:", reply.stop_reason)
    print("   call:", json.dumps(reply.tool_calls[0]))
