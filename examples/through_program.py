"""The same question, answered by a small program that the model writes and we run.

The program is examples/november.py (read it: it is 16 lines). It calls the same server
through the same client and prints one line. The stand-in model only hands it over: we did
not test that a real model would write it. The key is counted straight from the data."""
import os
from decimal import Decimal

from agent.loop import run_agent
from agent.mcp.bridge import bridge
from agent.mcp.client import load, open_server
from agent.mcp.orders_data import make_orders
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.tools.command import Command
from agent.tools.precise import box, form
from agent.tools.registry import Registry, Tool
from examples.through_window import QUESTION, Count

FOLDER = os.path.join("runs", "v09")


def run_program(code):
    """Write the model's program to a file and run it with Video 3's clock."""
    os.makedirs(FOLDER, exist_ok=True)
    with open(os.path.join(FOLDER, "program.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write(code)
    return Command(".", timeout=90).run_command("python -B -m runs.v09.program")


def key():
    """TEE-02 units and money in November, counted straight from the data by other code."""
    lines = [line for order in make_orders().values() if order["date"].startswith("2026-11")
             for line in order["lines"] if line["sku"] == "TEE-02"]
    return sum(line["units"] for line in lines), sum(Decimal(line["paid"]) for line in lines)


def main():
    code = open(os.path.join("examples", "november.py"), encoding="utf-8").read()
    with open_server("orders") as server:
        registry = Registry()
        for tool in bridge(server, load()["orders"]["allow"])[0]:
            registry.add(tool)
        about = ("Run a short Python program that you write and get back what it prints. "
                 "It can call the orders tools. A person must approve each one.")
        shape = form({"code": box("The whole program")}, ["code"])
        registry.add(Tool("run_program", about, shape, run_program, needs_ok=True))
        done = lambda c, m: answer("The program printed the answer.")      # noqa: E731
        rules = [("result", "TEE-02 in", done)]
        counted = Count(RuleModel(rules, lambda c, m: ask(c, "run_program", {"code": code})))
        result = run_agent(QUESTION, counted, registry, approve=lambda call: True)
    printed = [m["content"] for m in result.conv.messages if m["role"] == "tool"][0]
    sizes = ", ".join(f"{size:,}" for size in counted.sizes)
    print(f"stop: {result.stop}. calls to the model: {len(counted.sizes)}.")
    print(f"requests: {sizes}. all together: {sum(counted.sizes):,} characters")
    print("what the program printed:")
    print("   " + printed.split("\n", 1)[1])
    units, paid = key()
    print(f"the key, counted from the data by other code: {units} units, {paid} paid")
    print("This program opened the server itself. It walked past our guest list.")
    print("For 16 lines that we wrote, fine. For a program that a model wrote: Level 10.")


if __name__ == "__main__":
    main()
