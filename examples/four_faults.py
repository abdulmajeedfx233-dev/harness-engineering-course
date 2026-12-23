"""When the other program breaks. We built four bad copies of the orders server (arranged by
us, labelled): a stray print, silence, death in the middle, and far too much text.

Each one is asked for order 1042 through the bridge and the registry. The model would read
the one error line printed here. Timed: take it on a quiet PC. Then the fix for the print."""
import os
import textwrap
import time

from agent.mcp import server_shop
from agent.mcp.bridge import bridge, fingerprint
from agent.mcp.client import Server
from agent.schema import tool_call
from agent.tools.registry import Registry

FAULTS = [("print", "1. a stray print"), ("hang", "2. silence"),
          ("die", "3. death in the middle"), ("flood", "4. far too much")]
CALL = tool_call("c1", "orders__get_order", {"order": 1042})
LOGS = os.path.join("runs", "v09")


def registry_for(server):
    """Our Tools for the orders menu, exactly as the real bridge makes them."""
    allowed = {t["name"]: fingerprint(t) for t in server_shop.definitions()}
    registry = Registry()
    for tool in bridge(server, allowed)[0]:
        registry.add(tool)
    return registry


def ask_through_registry(fault, seconds=4, log=None):
    """(seconds, the result the model reads, the server). The server is closed already."""
    words = ["python", "-m", "examples._bad_server", fault]
    server = Server("orders", words, seconds=seconds, log=log)
    registry = registry_for(server)
    began = time.monotonic()
    result = registry.dispatch(CALL)
    took = time.monotonic() - began
    server.close()
    return took, result, server


def show_result(result):
    text = result["content"]
    if len(text) > 400:
        head, tail = text[:60], text[-60:].replace("\n", " ")
        return f"{len(text):,} characters. It starts {head!r} and ends {tail!r}"
    return text


def main():
    for fault, label in FAULTS:
        took, result, server = ask_through_registry(fault)
        print(f"{label} (arranged by us): {took:.1f} seconds, is_error={result['is_error']}")
        print(textwrap.fill("the model reads: " + show_result(result), 92,
                            initial_indent="   ", subsequent_indent="      "))
        print()
    cut = result["content"]
    kept = len(cut.split("\n[cut:")[0])
    hidden = int(cut.rsplit("[cut: ", 1)[1].split()[0])
    print(f"check: {kept:,} kept + {hidden:,} cut = {kept + hidden:,}")
    fixed()


def fixed():
    os.makedirs(LOGS, exist_ok=True)
    path = os.path.join(LOGS, "server-notes.log")
    with open(path, "wb") as log:
        took, result, _ = ask_through_registry("log", log=log)
    print()
    print("the fix: the same note, written to standard error (file=sys.stderr):")
    print(f"   the answer arrives ({took:.1f} seconds, is_error={result['is_error']}): "
          + result["content"][:40] + "...")
    with open(path, encoding="utf-8") as notes:
        rows = notes.read().splitlines()
    print(f"   the log file holds {len(rows)} lines. The last one: {rows[-1]!r}")


if __name__ == "__main__":
    main()
