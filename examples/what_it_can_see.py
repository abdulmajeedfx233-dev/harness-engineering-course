"""What a program that we start can see: the settings (environment) that we hand it.

One made-up secret is put among our settings. The same server is started twice."""
import os

from agent.mcp.client import Server, small_env

SECRET = "made-up-for-this-video"            # not a real password: a made-up value


def peek(env):
    """Start the spy server with this environment and ask what it can read."""
    with Server("spy", ["python", "-m", "examples._spy_server"], env=env) as server:
        return server.call("get_order", {"order": 1042})


def main():
    os.environ["DEMO_SHOP_PASSWORD"] = SECRET
    everything = dict(os.environ)
    print(f"our own program holds {len(everything)} settings, one of them the made-up secret.")
    print()
    print(f"1. handed everything ({len(everything)} settings):")
    print("   the server says:", peek(everything))
    small = small_env()
    print()
    print(f"2. handed a small clean list ({len(small)} settings, only these names):")
    print("   " + ", ".join(small))
    print("   the server says:", peek(None))
    print()
    print("It still runs as us and can open our files. A wall around it is Level 10.")


if __name__ == "__main__":
    main()
