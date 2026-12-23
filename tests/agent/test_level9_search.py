"""Level 9: our tool search, over the two hundred tools (197 made by code, 3 stand-ins)."""
from agent.loop import run_agent
from agent.mcp.tool_search import ToolSearch
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import tool_call
from agent.tools.registry import Registry, Tool
from examples._many_tools import made_up


def shelf():
    """Made-up tools, plus three stand-ins named like the orders server's tools."""
    notes = (("get_order", "One order by its number: date, status."),
             ("list_orders", "The orders of one month, 15 to a page."),
             ("get_reviews", "What customers wrote about one product."))
    stand_ins = [Tool(f"orders__{name}", note, {"type": "object"}, lambda **a: "stand-in")
                 for name, note in notes]
    return made_up()[:99] + stand_ins + made_up()[99:]


def find(words):
    registry = Registry()
    ToolSearch(registry, shelf())
    result = registry.dispatch(tool_call("c", "find_tools", {"words": words}))
    return registry, result


def test_there_are_two_hundred_tools_and_the_right_one_is_among_the_first_five():
    assert len(shelf()) == 200
    registry, result = find("order by its number")
    assert not result["is_error"] and "orders__get_order" in registry.tools
    assert len(registry.tools) <= 1 + 5                    # find_tools and at most five more


def test_a_miss_names_the_areas_and_adds_nothing():
    registry, result = find("where is the parcel")
    assert result["is_error"] and "nothing matches 'where is the parcel'" in result["content"]
    assert "shipments" in result["content"] and "orders" in result["content"]
    assert len(result["content"].split("areas: ")[1].split(", ")) == 21
    assert list(registry.tools) == ["find_tools"]
    again, found = find("track the shipment")
    assert not found["is_error"] and "shipments__list" in again.tools


def test_found_tools_are_in_the_next_request():
    registry = Registry()
    ToolSearch(registry, shelf())
    model = ScriptedToolModel([ask("1", "find_tools", {"words": "order by its number"}),
                               ask("2", "orders__get_order", {"order": 1042}), answer("done")])
    run = run_agent("Has order 1042 been sent?", model, registry)
    assert run.stop == "done"
    assert model.tools_seen[0] == ["find_tools"]            # the first request: one tool
    assert "orders__get_order" in model.tools_seen[1]       # the second one: it was found
