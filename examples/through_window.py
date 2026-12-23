"""One question, answered the long way: every page of November through the window.

How many TEE-02 did we sell in November 2026, and how much was paid for them? 14 pages.
We counted what the window had to carry. We did not add anything up: the stand-in only
reads the pages. We ran it without Video 4's limit of 12,000 characters, so that
we can count."""
import re

from agent.context.ledger import ledger, total
from agent.loop import run_agent
from agent.mcp.bridge import bridge
from agent.mcp.client import load, open_server
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.tools.registry import Registry

QUESTION = "How many TEE-02 did we sell in November 2026, and how much was paid for them?"
WINDOW = 12_000                    # Video 4's window, in characters


class Count:
    def __init__(self, inner):
        self.inner, self.sizes = inner, []

    def complete(self, messages, tools):
        self.sizes.append(total(ledger(messages, tools)))
        return self.inner.complete(messages, tools)


def next_page(call_id, messages):
    """Read the next page, until the page that says 'page 14 of 14'."""
    heads = [re.match(r"page (\d+) of (\d+)", m["content"]) for m in messages
             if m["role"] == "tool"]
    number, pages = int(heads[-1][1]), int(heads[-1][2])
    if number < pages:
        return ask(call_id, "orders__list_orders", {"month": "2026-11", "page": number + 1})
    return answer("I have read all the pages.")


def first_page(call_id, messages):
    return ask(call_id, "orders__list_orders", {"month": "2026-11", "page": 1})


def run(server):
    registry = Registry()
    for tool in bridge(server, load()["orders"]["allow"])[0]:
        registry.add(tool)
    counted = Count(RuleModel([("result", "page ", next_page)], first_page))
    result = run_agent(QUESTION, counted, registry, max_steps=40)
    return counted.sizes, result


def main():
    with open_server("orders") as server:
        sizes, result = run(server)
    print(f"stop: {result.stop}. calls to the model: {len(sizes)}. (no window limit applied)")
    over = next(n for n, size in enumerate(sizes, 1) if size > WINDOW)
    for number, size in enumerate(sizes, 1):
        mark = f"  <- first above {WINDOW:,}" if number == over else ""
        print(f"  request {number:>2}: {size:>7,} characters{mark}")
    print(f"first request {sizes[0]:,}, last {sizes[-1]:,}, all together {sum(sizes):,}")
    print("In a normal run the early pages would have been cleared, and their rows with them.")


if __name__ == "__main__":
    main()
