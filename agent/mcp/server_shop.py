"""The shop's orders server: its own program. Questions arrive on standard input, one JSON
line each; answers leave on standard output, one JSON line each. Notes go to standard error."""
import json
import os
import sys

from agent.mcp.orders_data import REVIEWS, make_orders
from agent.mcp.wire import KEY, VERSION, error, result, to_line
from agent.tools.validate import validate

ORDERS = make_orders()
SHOWN = ("order", "date", "status", "lines", "total")     # what goes OUT; e-mail, address stay
PAGE = 15                                                 # orders to a page
CACHE = {"ttlMs": 300000, "cacheScope": "public"}         # how long the menu may be kept


class Refused(Exception):
    """The tool ran and says no. The text is for the model."""


def box(note, kind="string"):
    return {"type": kind, "description": note}


def form(boxes, required):
    return {"type": "object", "properties": boxes, "required": required,
            "additionalProperties": False}


def get_order(order):
    if order not in ORDERS:
        raise Refused(f"There is no order {order}. Orders run from {min(ORDERS)} "
                      f"to {max(ORDERS)}.")
    return json.dumps({field: ORDERS[order][field] for field in SHOWN})


def list_orders(month, page=1):
    found = [o for o in ORDERS.values() if o["date"].startswith(month)]
    if not found:
        raise Refused(f"No orders in {month}. Write the month like 2026-11.")
    pages = -(-len(found) // PAGE)
    if not 1 <= page <= pages:
        raise Refused(f"There is no page {page}. {month} has pages 1 to {pages}.")
    rows = found[(page - 1) * PAGE:page * PAGE]
    lines = [json.dumps({f: o[f] for f in ("order", "date", "lines", "total")}) for o in rows]
    return f"page {page} of {pages}, {len(found)} orders\n" + "\n".join(lines)


def get_reviews(sku):
    if sku not in REVIEWS:
        raise Refused(f"No reviews for {sku}.")
    return "\n".join("- " + text for text in REVIEWS[sku])


TOOLS = {
    "get_order": (get_order, "One order by its number: date, status, lines and total paid. "
                  "Read only. No customer names or addresses.",
                  form({"order": box("The order number, e.g. 1042", "integer")}, ["order"])),
    "list_orders": (list_orders, "The orders of one month, 15 to a page. Read only.",
                    form({"month": box("Year and month, e.g. 2026-11"),
                          "page": box("Which page, 1 is the first", "integer")}, ["month"])),
    "get_reviews": (get_reviews, "What customers wrote about one product. Read only.",
                    form({"sku": box("The product code, e.g. MUG-01")}, ["sku"])),
}


def definitions():
    """The menu: name, description and form of every tool."""
    return [{"name": name, "description": note, "inputSchema": schema}
            for name, (_, note, schema) in TOOLS.items()]


def call(number, params):
    name, args = params.get("name"), params.get("arguments", {})
    if name not in TOOLS:
        return error(number, -32602, f"Unknown tool: {name}")
    func, _, schema = TOOLS[name]
    problems = validate(args, schema)              # never trust the caller's check
    try:
        text = func(**args) if not problems else "; ".join(problems)
    except Refused as no:
        problems, text = [str(no)], str(no)
    return result(number, content=[{"type": "text", "text": text}], isError=bool(problems))


def handle(message):
    number, method = message.get("id"), message.get("method")
    params = message.get("params", {})
    version = params.get("_meta", {}).get(KEY + "protocolVersion")
    if version is None:
        return error(number, -32602, "Missing _meta protocolVersion")
    if version != VERSION:
        return error(number, -32022, "Unsupported protocol version",
                     supported=[VERSION], requested=version)
    if method == "tools/list":
        return result(number, tools=definitions(), **CACHE)
    if method == "tools/call":
        return call(number, params)
    if method == "server/discover":
        return result(number, supportedVersions=[VERSION], capabilities={"tools": {}}, **CACHE)
    return error(number, -32601, f"Method not found: {method}")


def serve(handle=handle):
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    print(f"orders server, process {os.getpid()}", file=sys.stderr, flush=True)
    for line in sys.stdin:                         # ends when the client closes the pipe
        try:
            message = json.loads(line)
        except ValueError:
            print(to_line(error(None, -32700, "Parse error")), flush=True)
            continue
        if "id" in message:                        # no id: a notice, nobody waits for it
            print(to_line(handle(message)), flush=True)


if __name__ == "__main__":
    serve()
