"""An honest miss: nothing matches "where is the parcel", because our tools say "shipment".

A bare "nothing found" would end the job. So a miss returns a map: the areas there are."""
import textwrap

from agent.mcp.bridge import bridge
from agent.mcp.client import load, open_server
from agent.mcp.tool_search import ToolSearch
from agent.schema import tool_call
from agent.tools.registry import Registry
from examples._many_tools import made_up


def main():
    with open_server("orders") as server:
        real, _ = bridge(server, load()["orders"]["allow"])
    tools = made_up()[:99] + real + made_up()[99:]
    for words in ("where is the parcel", "track the shipment"):
        registry = Registry()
        ToolSearch(registry, tools)
        result = registry.dispatch(tool_call("c", "find_tools", {"words": words}))
        print(f"the model asks find_tools: {words!r}")
        print(textwrap.fill(result["content"].split("\n")[0], 88, initial_indent="   ",
                            subsequent_indent="   "))
        if not result["is_error"]:
            for row in result["content"].split("\n")[1:]:
                print("   " + row[:60])
        print(f"   tools now in the list: {len(registry.tools) - 1} (besides find_tools)")
        print()


if __name__ == "__main__":
    main()
