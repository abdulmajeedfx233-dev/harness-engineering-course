"""Three envelopes: the request could not be handled, the tool said no, or (not built) the
server needs a person. Here two of them, as the raw line and as the model reads them."""
import json
import textwrap

from agent.mcp.bridge import caller
from agent.mcp.client import open_server
from agent.schema import tool_call
from agent.tools.registry import Registry, Tool
from examples._lines import show

LOOSE = {"type": "object"}        # no form: our own check lets everything through, on purpose
CASES = [("refund_all", {}, "a tool the server never offered"),
         ("get_order", {"order": 9999}, "an order that does not exist"),
         ("get_order", {"order": "1042"}, "the number sent as text (past our own check)")]


def main():
    wire = []
    with open_server("orders", trace=lambda arrow, line: wire.append(line)) as server:
        server.ask("server/discover")
        registry = Registry()
        for number, (name, args, why) in enumerate(CASES, 1):
            ours = f"orders__{name}"
            registry.add(Tool(ours, why, LOOSE, caller(server, name)))
            wire.clear()
            result = registry.dispatch(tool_call(f"c{number}", ours, args))
            print(f"{number}. {why}, arranged by us:")
            print(f"   tools/call {name} {json.dumps(args)}")
            show("<-", wire[-1])
            print("   what the model reads (is_error=%s):" % result["is_error"])
            print(textwrap.fill(result["content"], 88, initial_indent="      ",
                                subsequent_indent="      "))
            print()
    print("1 is a protocol error: no result, an error. 2 and 3 are tool errors: isError true.")
    print("All three reach the model as an error result, and the loop goes on.")


if __name__ == "__main__":
    main()
