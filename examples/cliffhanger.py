"""The model asks for something. Our Level 1 chat can only print it."""
import json

from agent.chat import chat_turn
from agent.messages import Conversation
from agent.model import ScriptedModel

request = {"tool": "read_file", "path": "shop/refunds.py"}
model = ScriptedModel([json.dumps(request)])
reply = chat_turn(Conversation(), model, "Fix the failing refund test.")
print("model>", reply.text)
