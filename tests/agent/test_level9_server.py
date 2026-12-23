"""Level 9: the orders server, tested by calling handle() directly (no process started)."""
import json

import pytest

from agent.mcp import server_shop
from agent.mcp.wire import KEY, VERSION, request
from agent.tools.registry import MAX_RESULT_CHARS


def ask(method, **params):
    return server_shop.handle(request(1, method, **params))


def text_of(answer):
    return answer["result"]["content"][0]["text"]


def test_the_three_answers_have_the_required_fields():
    menu = ask("tools/list")["result"]
    assert menu["resultType"] == "complete" and menu["ttlMs"] > 0 and menu["cacheScope"]
    for tool in menu["tools"]:
        assert {"name", "description", "inputSchema"} <= set(tool)
    one = ask("tools/call", name="get_order", arguments={"order": 1042})["result"]
    assert one["resultType"] == "complete" and one["isError"] is False
    assert one["content"][0]["type"] == "text"
    hello = ask("server/discover")["result"]
    assert hello["supportedVersions"] == [VERSION] and "tools" in hello["capabilities"]
    assert json.loads(one["content"][0]["text"])["total"] == "52.73"


def test_an_unknown_tool_is_a_protocol_error():
    answer = ask("tools/call", name="refund_all", arguments={})
    assert "result" not in answer
    assert answer["error"]["message"] == "Unknown tool: refund_all"


def test_an_unknown_method_is_a_protocol_error():
    assert "Method not found: orders/burn" in ask("orders/burn")["error"]["message"]


def test_a_missing_version_is_refused():
    message = request(1, "tools/list")
    del message["params"]["_meta"][KEY + "protocolVersion"]
    assert "Missing _meta protocolVersion" in server_shop.handle(message)["error"]["message"]


def test_a_wrong_version_lists_the_right_one():
    message = request(1, "tools/list")
    message["params"]["_meta"][KEY + "protocolVersion"] = "2025-11-25"
    data = server_shop.handle(message)["error"]["data"]
    assert data["supported"] == [VERSION] and data["requested"] == "2025-11-25"


def test_a_wrong_type_is_a_tool_error_and_so_is_an_unknown_order():
    typed = ask("tools/call", name="get_order", arguments={"order": "1042"})["result"]
    assert typed["isError"] is True
    assert typed["content"][0]["text"] == "field 'order' must be of type integer"
    missing = ask("tools/call", name="get_order", arguments={"order": 9999})["result"]
    assert missing["isError"] is True and "1001 to 1400" in missing["content"][0]["text"]


def test_no_answer_holds_an_email_address_or_a_street():
    for number in server_shop.ORDERS:                      # all 400
        text = text_of(ask("tools/call", name="get_order", arguments={"order": number}))
        assert "@" not in text and "Example Street" not in text
    assert len(server_shop.ORDERS) == 400


@pytest.mark.parametrize("month, orders", [("2026-10", 204), ("2026-11", 196)])
def test_every_page_of_every_month_is_under_the_registry_limit(month, orders):
    page, pages = 1, 1
    while page <= pages:
        text = text_of(ask("tools/call", name="list_orders",
                           arguments={"month": month, "page": page}))
        assert len(text) < MAX_RESULT_CHARS, (month, page, len(text))
        pages = int(text.split("\n")[0].split()[3].strip(","))
        page += 1
    assert pages == -(-orders // server_shop.PAGE)         # 15 to a page: 14 pages each
