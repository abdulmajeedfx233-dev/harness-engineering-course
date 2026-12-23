"""A server that tells how many settings it was handed, and whether it can read the secret."""
import os

from agent.mcp import server_shop as shop
from agent.mcp.wire import result


def handle(message):
    if message["method"] == "tools/call":
        secret = os.environ.get("DEMO_SHOP_PASSWORD", "not there")
        text = f"settings I can read: {len(os.environ)}; DEMO_SHOP_PASSWORD: {secret}"
        return result(message["id"], content=[{"type": "text", "text": text}], isError=False)
    return shop.handle(message)


if __name__ == "__main__":
    shop.serve(handle)
