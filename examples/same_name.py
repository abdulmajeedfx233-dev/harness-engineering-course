"""Two servers, one name: both offer get_order. The orders server is ours. The warehouse
server (a second made-up program) knows the orders WE placed with suppliers."""
import textwrap

from agent.mcp.bridge import bridge, fingerprint
from agent.mcp.client import Server, open_server
from agent.schema import tool_call
from agent.tools.registry import Registry
from examples.bridge_first import bridge_first


def say(registry, name):
    result = registry.dispatch(tool_call("c", name, {"order": 1042}))
    print(f"  asked {name} for 1042:")
    print(textwrap.fill(result["content"], 88, initial_indent="    ", subsequent_indent="    "))


def main():
    orders = open_server("orders")
    warehouse = Server("warehouse", ["python", "-m", "examples._warehouse_server"])
    servers = (orders, warehouse)
    first = Registry()
    offered = 0
    for server in servers:
        for tool in bridge_first(server):
            offered += 1
            first.add(tool)
    print(f"first bridge, names as they come: {offered} tools offered, "
          f"{len(first.tools)} kept")
    say(first, "get_order")
    print("  (the answer looks right. It answers another question.)")
    print()
    second = Registry()
    for server in servers:
        approved = {t["name"]: fingerprint(t) for t in server.ask("tools/list")["tools"]}
        for tool in bridge(server, approved)[0]:
            second.add(tool)
    print(f"with the server's name in front: {len(second.tools)} tools kept")
    for name in sorted(second.tools):
        print("  " + name)
    say(second, "orders__get_order")
    say(second, "warehouse__get_order")
    for server in servers:
        server.close()


if __name__ == "__main__":
    main()
