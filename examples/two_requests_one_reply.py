"""One reply asks for two tools. The ids say which result answers which request."""
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, answer
from agent.schema import WANTS_TOOLS, ToolReply, tool_call
from agent.tools.coding import coding_tools

both = ToolReply("", [tool_call("call_1", "read_file", {"path": "shop/pricing.py"}),
                      tool_call("call_2", "list_dir", {"path": "tests"})], WANTS_TOOLS)
result = run_agent("Look around.", ScriptedToolModel([both, answer("Done looking.")]),
                   coding_tools("."))
for message in result.conv.messages:
    if message["role"] == "tool":
        first_line = message["content"].splitlines()[0]
        print("tool     ", message["tool_call_id"], "->", first_line)
    elif message.get("tool_calls"):
        ids = [call["id"] for call in message["tool_calls"]]
        print("assistant", "asks for", ids)
    else:
        print(message["role"].ljust(9), message["content"])
