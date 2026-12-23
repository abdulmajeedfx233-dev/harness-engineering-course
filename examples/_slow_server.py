"""The orders server, except that order 1041 takes three seconds. We arranged that."""
import time

from agent.mcp import server_shop as shop


def handle(message):
    if message["method"] == "tools/call":
        if message["params"]["arguments"].get("order") == 1041:
            time.sleep(3)
    return shop.handle(message)


if __name__ == "__main__":
    shop.serve(handle)
