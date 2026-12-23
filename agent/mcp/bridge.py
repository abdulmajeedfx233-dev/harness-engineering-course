"""The bridge: a tool of theirs becomes a Tool of ours. Name, description and form are copied;
the function is a small one that sends the call on."""
import hashlib
import json

from agent.tools.registry import Tool


def fingerprint(theirs):
    """Eight characters that change when the name, description or form changes."""
    seen = [theirs["name"], theirs.get("description", ""), theirs["inputSchema"]]
    return hashlib.sha256(json.dumps(seen, sort_keys=True).encode("utf-8")).hexdigest()[:8]


def caller(server, name):
    """The function part of our Tool: send the call on, hand back the text."""
    def func(**args):
        return server.call(name, args)
    return func


def bridge(server, allowed):
    """(tools, notes): a Tool for each approved tool, and a line for each one left out."""
    tools, notes = [], []
    for theirs in server.ask("tools/list")["tools"]:
        name = theirs["name"]
        if name not in allowed:
            notes.append(f"hidden: {server.name}/{name} is not on the list")
        elif allowed[name] != fingerprint(theirs):
            notes.append(f"refused: {server.name}/{name} changed since it was approved")
        else:
            tools.append(Tool(f"{server.name}__{name}", theirs.get("description", ""),
                              theirs["inputSchema"], caller(server, name)))
    return tools, notes
