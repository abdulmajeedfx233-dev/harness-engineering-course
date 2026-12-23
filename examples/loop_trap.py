"""The trap: write the function INSIDE the loop and every tool asks for the last name.

Both versions read the same menu. We show which name really went over the pipe."""
from agent.mcp.bridge import caller
from agent.mcp.client import open_server
from agent.tools.registry import Tool


def trapped(server, menu):
    tools = []
    for theirs in menu:
        def func(**args):                     # `theirs` is read late: the last one
            return server.call(theirs["name"], args)
        tools.append(Tool(theirs["name"], theirs["description"],
                          theirs["inputSchema"], func))
    return tools


def right(server, menu):
    return [Tool(t["name"], t["description"], t["inputSchema"], caller(server, t["name"]))
            for t in menu]


def main():
    sent = []

    def trace(arrow, line):
        sent.append(line)

    with open_server("orders", trace=trace) as server:
        menu = server.ask("tools/list")["tools"]
        arguments = {"get_order": {"order": 1042}, "list_orders": {"month": "2026-11"},
                     "get_reviews": {"sku": "MUG-01"}}
        for label, tools in (("function made inside the loop", trapped(server, menu)),
                             ("function from caller()", right(server, menu))):
            print(label + ":")
            for tool in tools:
                sent.clear()
                try:
                    tool.func(**arguments[tool.name])
                except Exception as err:
                    outcome = str(err).split(";")[0]         # the first thing that is wrong
                else:
                    outcome = "answered"
                asked = [s for s in sent if '"tools/call"' in s][0].split('"name": "')[1]
                print(f"  we ask for {tool.name:<12} the server was asked for "
                      f"{asked.split(chr(34))[0]:<12} -> {outcome}")
            print()


if __name__ == "__main__":
    main()
