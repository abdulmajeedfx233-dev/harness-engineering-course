"""The FIRST version of the bridge (arc 6), kept so that the code on screen really runs.

Every tool on the menu becomes one Tool of ours, under its own name. No prefix, no guest
list yet: arc 9 adds both. The registry and the loop are not touched."""
from agent.mcp.bridge import caller
from agent.tools.registry import Tool


def bridge_first(server):
    tools = []
    for theirs in server.ask("tools/list")["tools"]:
        tools.append(Tool(theirs["name"], theirs["description"],
                          theirs["inputSchema"], caller(server, theirs["name"])))
    return tools
