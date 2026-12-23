"""A server that dies on its first call (arranged by us) and is healthy after that.

The model reads the failure and asks again. The client starts a new server: two starts,
one answer. Safe, because no question depends on an earlier one."""
import os

from agent.mcp.client import Server
from agent.schema import tool_call
from examples.four_faults import LOGS, registry_for

MARKER = os.path.join(LOGS, "died-once")


def main():
    os.makedirs(LOGS, exist_ok=True)
    if os.path.exists(MARKER):
        os.remove(MARKER)
    words = ["python", "-m", "examples._bad_server", "once", MARKER]
    server = Server("orders", words, seconds=4)
    registry = registry_for(server)
    for attempt in (1, 2):
        call = tool_call(f"c{attempt}", "orders__get_order", {"order": 1042})
        result = registry.dispatch(call)
        print(f"ask {attempt}: is_error={result['is_error']}")
        print("   " + result["content"][:90])
    print(f"servers started: {len(server.started)}. answers: 1.")
    print("(Reading twice is safe. Paying twice is not: that is Video 5's question.)")
    server.close()


if __name__ == "__main__":
    main()
