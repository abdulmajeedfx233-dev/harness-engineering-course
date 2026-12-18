"""One of our error results, sent back in two providers' shapes."""
import json

from agent.providers.messages_style import MessagesStyle
from agent.providers.responses_style import ResponsesStyle
from agent.schema import tool_result

history = [tool_result("call_1", "there is no file called shop/refund.py", is_error=True)]
print(json.dumps(MessagesStyle().to_request(history, [])["messages"][0], indent=2))
print(json.dumps(ResponsesStyle().to_request(history, [])["input"][0], indent=2))
