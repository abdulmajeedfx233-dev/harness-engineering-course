"""One whole trip: a question, a request, a result and an answer."""
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.tools.coding import coding_tools

script = [ask("call_1", "list_dir", {"path": "tests"}),
          answer("There are three folders: agent, examples and shop.")]
result = run_agent("What's in the tests folder?", ScriptedToolModel(script),
                   coding_tools("."))
for message in result.conv.messages:
    if message["role"] == "tool":
        print("tool     ", message["tool_call_id"], "->", message["content"].split())
    elif message.get("tool_calls"):
        call = message["tool_calls"][0]
        print("assistant asks:", call["name"], call["args"], "id:", call["id"])
    else:
        print(message["role"].ljust(9), message["content"])
