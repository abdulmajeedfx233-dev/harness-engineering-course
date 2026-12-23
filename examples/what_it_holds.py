"""What the orders server holds, and what it hands out. E-mail and address stay inside."""
import json

from agent.mcp import server_shop
from agent.mcp.wire import request


def answer_for(number):
    """The text that the get_order tool gives for one order, asked the way a client asks."""
    message = request(1, "tools/call", name="get_order", arguments={"order": number})
    return server_shop.handle(message)["result"]["content"][0]["text"]


def main():
    record = server_shop.ORDERS[1042]
    print("the record that the server holds for order 1042 (made up, example.com):")
    print(json.dumps(record, indent=2))
    print()
    print("the answer that goes out for order 1042:")
    print(json.dumps(json.loads(answer_for(1042)), indent=2))
    print()
    missing = [field for field in record if field not in server_shop.SHOWN]
    shown = len(server_shop.SHOWN)
    print(f"fields in the record: {len(record)}. fields in the answer: {shown}.")
    print("left out:", ", ".join(missing))
    leaks = 0
    for number in server_shop.ORDERS:
        text = answer_for(number)
        leaks += "@" in text or "Example Street" in text
    print(f"checked all {len(server_shop.ORDERS)} orders: {leaks} answers hold an e-mail "
          "address or a street.")


if __name__ == "__main__":
    main()
