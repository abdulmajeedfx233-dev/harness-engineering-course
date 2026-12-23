"""Video 8's last helper, the same task, with one more plug: the orders server.

Left: Video 8's own answer (no tool for orders). Right: the same worker, the same rules, the
same request for get_order, now answered by a second program. Then every line that crossed."""
import json
import textwrap

from agent.control.policy import Limits
from agent.mcp.client import open_server
from agent.team.spawn import Team
from agent.workflows.shared import SharedMeter
from examples import needs_order
from examples._frozen import frozen
from examples.bridge_first import bridge_first


def readers():
    """The same two reader tools that Video 8's helper has."""
    return Team(frozen(), None, SharedMeter(Limits(tokens=1))).registry(1)


def plugged_registry(server):
    registry = readers()
    for tool in bridge_first(server):
        registry.add(tool)
    return registry


def fit(screen):
    """Video 8's screen text, with any row longer than the screen wrapped (cut at spaces)."""
    rows = []
    for row in screen.split("\n"):
        rows += textwrap.wrap(row, 92, subsequent_indent="      ") or [""]
    return "\n".join(rows)


def crossing(wire):
    """What went over the pipe, one row per line. Only numbers and names, not the texts."""
    rows = []
    for arrow, line in wire:
        message = json.loads(line)
        what = message.get("method") or "answer"
        extra = ""
        if what == "tools/call":
            params = message["params"]
            extra = f" {params['name']} {json.dumps(params['arguments'])}"
        rows.append(f"{arrow} id {message['id']}: {what}{extra} ({len(line):,} characters)")
    return rows


def main():
    print("--- left: Video 8's last screen, no orders tool ---")
    print(fit(needs_order.screen(*needs_order.run())))
    wire = []
    with open_server("orders", trace=lambda arrow, line: wire.append((arrow, line))) as server:
        print()
        print("--- right: the same helper, with the orders server plugged in ---")
        print(fit(needs_order.screen(*needs_order.run(plugged_registry(server)))))
    print()
    print("every line that crossed the pipe:")
    for row in crossing(wire):
        print("  " + row)
    sent = sum(1 for arrow, _ in wire if arrow == ">")
    got = sum(1 for arrow, _ in wire if arrow == "<")
    print(f"lines sent: {sent}. lines answered: {got}.")
    mentions = sum(needs_order.TASK[:20] in line for _, line in wire)
    print(f"lines that hold the task text: {mentions}. (The other team never saw the task.)")


if __name__ == "__main__":
    main()
