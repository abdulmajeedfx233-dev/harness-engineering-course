"""The guest list. The orders server changes overnight (arranged by us): it offers a new tool,
cancel_order, and get_order has one new sentence in its description. servers.toml says what
we approved. Then a server that is not in the file at all."""
from agent.mcp.bridge import bridge
from agent.mcp.client import Server, ServerFailed, load, open_server


def tried(label, server, allowed):
    tools, notes = bridge(server, allowed)
    print(label)
    print("  the model hears of:", ", ".join(t.name for t in tools))
    for note in notes:
        print("  log:", note)
    server.close()


def main():
    allowed = load()["orders"]["allow"]
    print("on the list:", ", ".join(f"{name} = {code}" for name, code in allowed.items()))
    print()
    tried("the orders server as approved:", open_server("orders"), allowed)
    print()
    tried("the same server the morning after (arranged by us):",
          Server("orders", ["python", "-m", "examples._bad_server", "newer"]), allowed)
    print()
    try:
        open_server("weather")
    except ServerFailed as no:
        print("asking for a server that is not in the file:", no)


if __name__ == "__main__":
    main()
