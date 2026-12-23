import json
from agent.mcp.client import open_server
orders = open_server("orders")
units, paid, page, pages = 0, 0, 1, 1
while page <= pages:
    text = orders.call("list_orders", {"month": "2026-11", "page": page})
    head, *rows = text.split("\n")
    pages = int(head.split()[3].strip(","))
    for row in rows:
        for line in json.loads(row)["lines"]:
            if line["sku"] == "TEE-02":
                units += line["units"]
                paid += round(float(line["paid"]) * 100)
    page += 1
orders.close()
print(f"TEE-02 in 2026-11: {units} units, {paid / 100:.2f} paid")
