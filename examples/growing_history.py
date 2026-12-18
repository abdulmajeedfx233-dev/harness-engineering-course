"""The refund run, request by request: which messages the model was sent."""
import tempfile

from agent.cli import copy_project
from agent.demo import REFUND_FIX
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel
from agent.tools.coding import coding_tools

model = ScriptedToolModel(REFUND_FIX)
shop_copy = copy_project(tempfile.mkdtemp())
run_agent("Fix the failing refund test.", model, coding_tools(shop_copy),
          approve=lambda call: True)
for number, messages in enumerate(model.calls, start=1):
    roles = [message["role"] for message in messages]
    print("request", number, ":", " ".join(roles))
