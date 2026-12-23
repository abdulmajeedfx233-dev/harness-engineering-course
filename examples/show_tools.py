"""Read what a server offers, so that a person can decide. Prints the lines to paste into
servers.toml under [<server>.allow] after reading every description.

python -m examples.show_tools orders"""
import sys
import textwrap

from agent.mcp.bridge import fingerprint
from agent.mcp.client import open_server


def main(name):
    with open_server(name) as server:
        menu = server.ask("tools/list")["tools"]
    for tool in menu:
        text = f"{tool['name']}: " + tool.get("description", "")
        print(textwrap.fill(text, 92, subsequent_indent="    "))
        print(textwrap.indent(textwrap.fill(str(tool["inputSchema"]), 88), "    form: "))
    print()
    print(f"paste under [{name}.allow] when you have read them:")
    for tool in menu:
        print(f'{tool["name"]} = "{fingerprint(tool)}"')


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "orders")
