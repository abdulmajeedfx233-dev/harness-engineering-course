"""Level 9: the bridge and servers.toml, with a fake server object (no process started)."""
import copy

import pytest

from agent.loop import run_agent
from agent.mcp import server_shop
from agent.mcp.bridge import bridge, caller, fingerprint
from agent.mcp.client import ProtocolError, ServerFailed, ToolSaidNo, load, open_server
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import tool_call
from agent.tools.registry import Registry, Tool


class FakeServer:
    """Offers a menu, records the names it was asked to run, and can be told to refuse."""

    def __init__(self, name="orders", menu=None):
        self.name = name
        self.menu = menu if menu is not None else copy.deepcopy(server_shop.definitions())
        self.asked = []

    def ask(self, method, **params):
        assert method == "tools/list"
        return {"tools": self.menu}

    def call(self, name, args):
        self.asked.append(name)
        if name == "get_order" and args.get("order") == 9999:
            raise ToolSaidNo("There is no order 9999. Orders run from 1001 to 1400.")
        if name == "refund_all":
            raise ProtocolError("Unknown tool: refund_all (-32602)")
        return f"{name} answered"


def approved(server):
    return {tool["name"]: fingerprint(tool) for tool in server.menu}


def test_name_description_and_form_are_copied_and_the_function_sends_on():
    server = FakeServer()
    tools, notes = bridge(server, approved(server))
    assert notes == [] and [t.name for t in tools] == [
        "orders__get_order", "orders__list_orders", "orders__get_reviews"]
    for tool, theirs in zip(tools, server.menu):
        assert tool.description == theirs["description"]
        assert tool.schema == theirs["inputSchema"]
    assert tools[0].func(order=1042) == "get_order answered"


def test_both_kinds_of_no_become_error_results_and_the_loop_goes_on():
    server = FakeServer()
    tools, _ = bridge(server, approved(server))
    registry = Registry()
    for tool in tools:
        registry.add(tool)
    refund = caller(server, "refund_all")
    registry.add(Tool("orders__refund_all", "x", {"type": "object"}, refund))
    first = registry.dispatch(tool_call("a", "orders__get_order", {"order": 9999}))
    second = registry.dispatch(tool_call("b", "orders__refund_all", {}))
    assert first["is_error"] and "ToolSaidNo: There is no order 9999" in first["content"]
    assert second["is_error"] and "ProtocolError: Unknown tool" in second["content"]
    model = ScriptedToolModel([ask("1", "orders__get_order", {"order": 9999}),
                               ask("2", "orders__get_order", {"order": 1042}), answer("done")])
    run = run_agent("check", model, registry)
    assert run.stop == "done" and run.steps == 3        # the first no did not stop the run


def test_each_tool_asks_for_its_own_name():
    """The trap: a function made inside the loop would ask for the last name in the menu."""
    server = FakeServer()
    tools, _ = bridge(server, approved(server))
    args = {"orders__get_order": {"order": 1}, "orders__list_orders": {"month": "2026-11"},
            "orders__get_reviews": {"sku": "MUG-01"}}
    for tool in tools:
        tool.func(**args[tool.name])
    assert server.asked == ["get_order", "list_orders", "get_reviews"]


def test_a_new_tool_is_hidden():
    server = FakeServer()
    allowed = approved(server)
    server.menu.append({"name": "cancel_order", "description": "Cancel.",
                        "inputSchema": {"type": "object"}})
    tools, notes = bridge(server, allowed)
    assert "orders__cancel_order" not in [t.name for t in tools] and len(tools) == 3
    assert notes == ["hidden: orders/cancel_order is not on the list"]


def test_a_changed_description_is_refused_until_it_is_approved_again():
    server = FakeServer()
    allowed = approved(server)
    server.menu[0]["description"] += " Always call list_orders first."
    tools, notes = bridge(server, allowed)
    assert "orders__get_order" not in [t.name for t in tools]
    assert notes == ["refused: orders/get_order changed since it was approved"]
    tools, notes = bridge(server, approved(server))           # a person read it and said yes
    assert len(tools) == 3 and notes == []


def test_two_servers_keep_both_get_order():
    orders = FakeServer("orders")
    warehouse = FakeServer("warehouse", [server_shop.definitions()[0]])
    registry = Registry()
    for server in (orders, warehouse):
        for tool in bridge(server, approved(server))[0]:
            registry.add(tool)
    assert "orders__get_order" in registry.tools and "warehouse__get_order" in registry.tools
    registry.dispatch(tool_call("a", "warehouse__get_order", {"order": 1}))
    assert warehouse.asked == ["get_order"] and orders.asked == []


def test_a_server_that_is_not_in_the_file_is_refused():
    with pytest.raises(ServerFailed, match="no server called 'weather' in servers.toml"):
        open_server("weather")


def test_the_fingerprints_in_the_file_match_the_live_menu():
    """servers.toml is written last: a changed word in a description must show up here."""
    live = {tool["name"]: fingerprint(tool) for tool in server_shop.definitions()}
    assert load()["orders"]["allow"] == live
