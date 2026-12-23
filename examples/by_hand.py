"""By hand: start the orders server and talk to it with nothing but lines of text.

No client class yet. We write one line to the server's standard input and read one line from
its standard output. That is the whole protocol (a teaching subset of 2026-07-28)."""
import json
import os
import subprocess
import sys

from agent.mcp.wire import KEY, VERSION, request, to_line
from examples._lines import indent, show

OLD_HANDSHAKE = ('{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": '
                 '{"protocolVersion": "2024-11-05", "capabilities": {}, '
                 '"clientInfo": {"name": "ExampleClient", "version": "1.0.0"}}}')


def start():
    """Start the server as a second program with both pipes in our hands."""
    return subprocess.Popen([sys.executable, "-m", "agent.mcp.server_shop"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, start_new_session=True)


def exchange(process, line, label):
    """One line out, one line back. Both are shown. The answer is returned as a dict."""
    show("->", line, label)
    process.stdin.write(line.encode("utf-8") + b"\n")
    process.stdin.flush()
    back = process.stdout.readline().decode("utf-8").rstrip("\n")
    show("<-", back)
    return json.loads(back)


def main():
    process = start()
    note = process.stderr.readline().decode("utf-8").strip()      # the server's own note
    print(f"my process: {os.getpid()}. The server said on standard error: {note!r}")
    print()
    menu = exchange(process, to_line(request(1, "tools/list")), "request 1")
    print("the menu:", ", ".join(t["name"] for t in menu["result"]["tools"]))
    print()
    ask = exchange(process, to_line(request(2, "tools/call", name="get_order",
                                            arguments={"order": 1042})), "request 2")
    print("the text inside the answer:")
    indent(ask["result"]["content"][0]["text"])
    print()
    two = exchange(process, to_line(request(3, "tools/call", name="get_reviews",
                                            arguments={"sku": "PIN-03"})),
                   "request 3, a review with a line break inside")
    print("as text, the line break is a real break:")
    indent(two["result"]["content"][0]["text"])
    print()
    old = request(4, "tools/list")
    old["params"]["_meta"][KEY + "protocolVersion"] = "2025-11-25"
    print(f"a request that speaks 2025-11-25 (the server speaks {VERSION}):")
    exchange(process, to_line(old), "request 4")
    print()
    print("the handshake of the older versions, once (we do not build it):")
    exchange(process, OLD_HANDSHAKE, "old request")
    process.stdin.close()                                   # nothing more to say: hang up
    print()
    print("after we closed the pipe the server ended by itself, exit code",
          process.wait(timeout=5))


if __name__ == "__main__":
    main()
