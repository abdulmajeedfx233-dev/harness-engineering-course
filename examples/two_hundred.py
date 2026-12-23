"""Two hundred tools: what their definitions cost, and what a search in front of them saves.

197 of the 200 are made by code, for counting. The three real ones come from the orders
server through the bridge. Tokens are estimates: characters divided by three."""
import json

from agent.context.ledger import definitions_size, ledger, total
from agent.context.prefix import layout, shared_start
from agent.loop import run_agent
from agent.mcp.bridge import bridge
from agent.mcp.client import load, open_server
from agent.mcp.tool_search import ToolSearch
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.tools.registry import Registry
from examples._many_tools import made_up

QUESTION = "Has order 1042 been sent yet?"


class Count:
    """Wraps a stand-in model and records what each request carried."""

    def __init__(self, inner):
        self.inner, self.defs, self.all, self.layouts, self.counts = inner, [], [], [], []

    def complete(self, messages, tools):
        self.defs.append(definitions_size(tools))
        self.all.append(total(ledger(messages, tools)))
        self.layouts.append(layout(messages, tools))
        self.counts.append(len(tools))
        return self.inner.complete(messages, tools)


def model(first):
    """Asks `first`; once get_order is found it asks it; once it has the order it answers."""
    done = lambda c, m: answer("Order 1042 is packed, not sent.")      # noqa: E731
    rules = [("result", '"order": 1042', done),
             ("result", "orders__get_order: ",
              lambda c, m: ask(c, "orders__get_order", {"order": 1042}))]
    return Count(RuleModel(rules, lambda c, m: first(c)))


def everything():
    """All two hundred tools: three real ones in the middle of 197 made up ones."""
    with open_server("orders") as server:
        real, _ = bridge(server, load()["orders"]["allow"])
    return made_up()[:99] + real + made_up()[99:]


def run_all(tools):
    registry = Registry()
    for tool in tools:
        registry.add(tool)
    counted = model(lambda c: ask(c, "orders__get_order", {"order": 1042}))
    run = run_agent(QUESTION, counted, registry)
    return counted, run, registry


def run_search(tools):
    registry = Registry()
    ToolSearch(registry, tools)
    counted = model(lambda c: ask(c, "find_tools", {"words": "order by its number"}))
    run = run_agent(QUESTION, counted, registry)
    return counted, run, registry


def main():
    tools = everything()
    sizes = [len(json.dumps({"name": t.name, "description": t.description,
                             "schema": t.schema})) for t in tools]
    print(f"{len(tools)} tools: 3 real, {len(tools) - 3} made by code, for counting.")
    print(f"definitions: {sum(sizes):,} characters, about {round(sum(sizes) / 3):,} tokens")
    print("(tokens are an estimate: characters divided by three)")
    print(f"the question: {QUESTION}")
    print()
    big, big_run, _ = run_all(tools)
    small, small_run, found = run_search(tools)
    row = "{:<28}{:>16}{:>18}"
    print(row.format("", "all two hundred", "with find_tools"))
    print(row.format("calls to the model", len(big.defs), len(small.defs)))
    for call in range(max(len(big.defs), len(small.defs))):
        one = lambda c, m: f"{m.defs[c]:,}" if c < len(m.defs) else "-"   # noqa: E731
        print(row.format(f"definitions, call {call + 1}", one(call, big), one(call, small)))
    print(row.format("definitions in all", f"{sum(big.defs):,}", f"{sum(small.defs):,}"))
    print(row.format("whole requests in all", f"{sum(big.all):,}", f"{sum(small.all):,}"))
    print()
    print("check:", " + ".join(f"{d:,}" for d in small.defs), "=", f"{sum(small.defs):,}")
    print(f"check: {len(big.defs)} x {big.defs[0]:,} = {sum(big.defs):,}")
    print("it added:", ", ".join(n for n in found.tools if n != "find_tools"))
    print("(one of them was needed. The search is rough, and we say so.)")
    print()
    print("the shared start of call one and call two (what a cache can reuse):")
    print(f"  with find_tools: {shared_start(small.layouts[0], small.layouts[1]):,} "
          f"of {len(small.layouts[1]):,} characters")
    print(f"  all two hundred: {shared_start(big.layouts[0], big.layouts[1]):,} "
          f"of {len(big.layouts[1]):,} characters")
    print("stops:", big_run.stop, small_run.stop)


if __name__ == "__main__":
    main()
