"""Prepared answers for the Level 7 demos. Nothing here understands language.

The stand-in reads the start of a prompt and answers with a prepared rule. Every slip it makes
is prepared, and the demo that shows it says so. Files, threads, clocks and counts are real.
"""
import json
import re
import threading
import time

from agent.context.ledger import ledger, total
from agent.demo_control import AREAS
from agent.providers.reactive import RuleModel
from agent.providers.scripted import ScriptedToolModel, answer
from agent.workflows.step import Stage, no_new_numbers
from agent.workflows.triage import PICK

ROUTE = "Read this support ticket and name its label.\n\nTicket:\n"
FACTS = "List the facts in this ticket, in one short sentence.\n\n{start}"
REPLY = "Write a short reply to the customer. Use only these facts.\n\nFacts:\n{previous}"
PIECES = "Which other files must we read to judge the money in this one? Name them.\n\n"
NOTE = "Say in one line what this file does with money.\n\n"
JOIN = "Put these notes together.\n\n"
REFUND_STAGES = [Stage("facts", FACTS, no_new_numbers), Stage("reply", REPLY, None)]
NO_GATE = [Stage("facts", FACTS, None), Stage("reply", REPLY, None)]

# Prepared facts for T-01 to T-04. T-01's is a prepared slip: the ticket says order 1042.
FACTS_OF = {"T-01": "One shirt returned from order 1024.",
            "T-02": "Two items came back and the refund total does not match the share paid.",
            "T-03": "A full refund was asked for on order 1050.",
            "T-04": "A refund of four units was asked for, and three were bought."}
SLIPS = [("gift card", "gift cards")]       # a prepared slip: a label that is not on the list


def ticket_in(prompt):
    """The ticket text only: after 'Ticket:' and before the form or the repair message."""
    text = prompt.split("Ticket:\n", 1)[1]
    return re.split(r"\n\n(?:Answer with only|\[harness\])", text)[0]


def label_of(ticket):
    """Level 6's word list (AREAS), applied to the ticket text."""
    lower = ticket.lower()
    for word, slip in SLIPS:
        if word in lower:
            return slip
    return next((area for word, area in AREAS if word in lower), "unsure")


def facts_of(prompt):
    name = re.search(r"Ticket (T-\d+)", prompt).group(1)
    return FACTS_OF.get(name) or re.search(r"Subject: (.+)", prompt).group(1) + "."


def pieces_of(prompt):
    """The import lines at the top of the file we were shown."""
    names = re.findall(r"^from shop\.(\w+) import", prompt.split("File ", 1)[1], re.M)
    return json.dumps({"pieces": names})


def reply_of(prompt):
    return ("Thank you for writing to us. " + prompt.split("Facts:\n")[1]
            + " We will check this and write again within two days.")


def note_of(prompt):
    """A prepared one-line note about the file we were shown."""
    where, text = prompt.split("File ", 1)[1].split(":\n", 1)
    return f"{where}: {len(text.splitlines())} lines read."


def join_of(prompt):
    return f"{len(prompt.split(chr(10) * 2, 1)[1].splitlines())} notes put together."


RULES = [(PICK, lambda p: label_of(ticket_in(p))),
         (ROUTE, lambda p: json.dumps({"label": label_of(ticket_in(p))})),
         ("List the facts", facts_of), ("Write a short reply", reply_of),
         (PIECES, pieces_of), (NOTE, note_of), (JOIN, join_of)]


def workshop(call_id, messages):
    prompt = messages[-1]["content"]
    for start, rule in RULES:
        if prompt.startswith(start):
            return answer(rule(prompt))
    raise ValueError("the stand-in has no rule for: " + prompt[:40])


def stand_in():
    """One model for the whole workshop: triage, routing, facts, replies and file notes."""
    return RuleModel([], workshop)


class Counting:
    """Wraps a model: calls, characters sent (Level 6's sum), tool calls asked for."""

    def __init__(self, model, log=None):
        self.model, self.log, self.lock = model, log, threading.Lock()
        self.calls = self.sent = self.asked = 0

    def complete(self, messages, tools):
        reply = self.model.complete(messages, tools)
        with self.lock:
            self.calls += 1
            self.sent += total(ledger(messages, tools))
            self.asked += len(reply.tool_calls)
            if self.log:                  # written outside the program: a crash cannot lose it
                with open(self.log, "a", encoding="utf-8") as f:
                    f.write("call\n")
        return reply


class Slow:
    """Waits before every answer, to stand in for the network. The pause is ours."""

    def __init__(self, model, seconds):
        self.model, self.seconds = model, seconds

    def complete(self, messages, tools):
        time.sleep(self.seconds)
        return self.model.complete(messages, tools)


# Three prepared writers for T-02's reply. The rules that judge them live in rewrite_reply.
LONG = ("Thank you for your message about the partial refund on your returned items. We have "
        "your note and we are very sorry for the trouble this has caused you. We will refund "
        "the full amount to your card as soon as we can, and we apologise again for the "
        "mistake on your order, which should never have happened to a customer like you.")
SHORT = "Thank you for writing. We will refund the full amount to your card very soon."
GOOD = ("Thank you for writing. We will check the refund on your two returned items and "
        "email you the result within two days.")
SLOW = ["We are so sorry about this. Your full refund is on its way to the card you used, and "
        "we hope this explains everything. Thank you again for being such a patient customer "
        "and for choosing our shop, which we truly do value very much indeed.",
        "We are so sorry about this. Your full refund is on its way to the card you used.",
        "We are so sorry. We will look at it. Your full refund is on its way."]
WRITERS = {"listens": [LONG, SHORT, GOOD], "ignores": [LONG, LONG, LONG], "slow": SLOW}


def writer(name):
    """A stand-in that writes the prepared drafts of one writer, one for each call."""
    return ScriptedToolModel([answer(text) for text in WRITERS[name]])
