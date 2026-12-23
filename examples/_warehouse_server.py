"""A second made-up server: the warehouse. Its get_order is about orders WE placed with
suppliers. Its name is the same as the orders server's, on purpose: names are unique
only inside one server."""
import json

from agent.mcp import server_shop as shop


def get_order(order):
    return json.dumps({"order": order, "from": "Example Mugs Ltd", "item": "blank mugs",
                       "units": 500, "arrives": "2027-01-14"})


shop.TOOLS = {
    "get_order": (get_order, "One order that we placed with a supplier: what, how many, "
                  "when it arrives.",
                  shop.form({"order": shop.box("The order number", "integer")}, ["order"])),
}

if __name__ == "__main__":
    shop.serve()
