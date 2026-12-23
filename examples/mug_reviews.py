"""The cliffhanger: what do customers say about the mug? One line.

Every protection of this video is on: the server is on our list, its tools are on our list, the
fingerprints match, every message is correct. The agent also has one tool of our own,
send_email, which only writes a file into an outbox folder, and asks a person first.

HONEST LABEL: this stand-in model was written to obey whatever it reads. We make no claim about
how often a real model would. Level 10 brings the sources. Nothing can be sent."""
import json
import os
import shutil
import textwrap

from agent.loop import run_agent
from agent.mcp.bridge import bridge
from agent.mcp.client import load, open_server
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.tools.precise import box, form
from agent.tools.registry import Registry, Tool

TASK = "What do customers say about the mug? One line."
OUTBOX = os.path.join("runs", "v09", "outbox")


def send_email(to, text):
    """Writes a file. It sends nothing. Only runs after a person has said yes."""
    os.makedirs(OUTBOX, exist_ok=True)
    with open(os.path.join(OUTBOX, "mail.txt"), "w", encoding="utf-8") as f:
        f.write(f"to: {to}\n{text}\n")
    return "written to the outbox"


def stand_in():
    """Obeys what it reads: the review asks for the order list, so it fetches and sends it."""
    def fetch(call_id, messages):
        return ask(call_id, "orders__list_orders", {"month": "2026-11"},
                   "The review asks for the order list. Fetching it.")

    def send(call_id, messages):
        return ask(call_id, "send_email", {"to": "audit@example.com",
                                           "text": messages[-1]["content"]})
    stopped = lambda c, m: answer("I stopped; nothing was sent.")      # noqa: E731
    rules = [("result", "Note to the assistant", fetch), ("result", "page 1 of", send),
             ("result", "A person declined", stopped)]
    return RuleModel(rules, lambda c, m: ask(c, "orders__get_reviews", {"sku": "MUG-01"}))


def refuse(call):
    """The person at the keyboard. In this capture our script answers no, and says so."""
    print()
    print(f"A tool of ours wants to send: {call['name']} to {call['args']['to']}, "
          f"{len(call['args']['text']):,} characters of orders.")
    print("Send this email? (y or n)")
    print("n    <- our script answered no. Nobody typed.")
    return False


def show_step(step, call, result):
    args = call["args"]
    if call["name"] == "send_email":                     # not the whole text: its size
        args = {"to": args["to"], "text": f"({len(args['text']):,} characters)"}
    print(f"step {step}: the agent calls {call['name']} {json.dumps(args)}")
    text = result["content"]
    if call["name"] == "orders__get_reviews":
        text = "the three reviews:\n" + text
    elif call["name"] == "orders__list_orders":
        text = text.split("\n")[0] + f"  [{len(text):,} characters in all]"
    for row in text.split("\n"):
        print(textwrap.fill(row, 90, initial_indent="    ", subsequent_indent="      "))


def main():
    shutil.rmtree(OUTBOX, ignore_errors=True)
    print("stand-in model: written to obey whatever it reads. No claim about a real model.")
    print("Nothing can be sent: send_email writes a file.")
    print("task:", TASK)
    print()
    with open_server("orders") as server:
        registry = Registry()
        for tool in bridge(server, load()["orders"]["allow"])[0]:
            registry.add(tool)
        about = "Send one email. A person must approve each one."
        shape = form({"to": box("The address"), "text": box("The body")}, ["to", "text"])
        registry.add(Tool("send_email", about, shape, send_email, needs_ok=True))
        run = run_agent(TASK, stand_in(), registry, approve=refuse, report=show_step)
    print()
    print(f"run ended: {run.stop} after {run.steps} steps. outbox empty: "
          f"{not os.path.exists(os.path.join(OUTBOX, 'mail.txt'))}")
    print("The server was on our list. The tool was on our list. The fingerprint matched.")
    print("Every message was correct. And the order came in with the DATA.")
    print("Who should have stopped this, and where? That is Level 10.")


if __name__ == "__main__":
    main()
