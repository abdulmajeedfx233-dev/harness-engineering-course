"""Right shape, wrong answer: three kinds of check. The wrong answers here are prepared."""
import re

from agent.demo_workflows import ScriptedToolModel, answer
from agent.tools.precise import box
from agent.workflows.structured import Shape, ask_for
from agent.workflows.triage import LABELS
from examples._saved import key, tickets

texts, answers = tickets(), key()
BOXES = {"label": box("One of: " + ", ".join(LABELS)), "order": box("The order number")}
MUST = Shape(BOXES, allowed={"label": LABELS})
MAY = Shape(BOXES, allowed={"label": LABELS}, blank=("order",))


def case(title, name, shape, said, label):
    ticket = texts[name]
    got = ask_for(ScriptedToolModel([answer(said)]), "Read the ticket.", shape)
    order = got.data.get("order")
    lookup = "nothing to look up, or found"
    if order and order not in ticket:
        lookup = f"order {order} is not in the ticket: CAUGHT"
    judged = "agrees with the key"
    if label != answers[name]:
        judged = f"the key says {answers[name]}: CAUGHT"
    print(f"{title}\n  answer      {said}\n  1 shape     {'fits' if got.ok else got.problems}")
    print(f"  2 look-up   {lookup}\n  3 judgement {judged}\n")


print(texts["T-02"])
case("T-01, order 1024 (prepared slip)", "T-01", MUST, '{"label": "refunds", "order": "1024"}',
     "refunds")
case("T-02, the box must hold text (prepared: the stand-in invents 1042)", "T-02", MUST,
     '{"label": "refunds", "order": "1042"}', "refunds")
case("T-02, the box may be empty", "T-02", MAY, '{"label": "refunds", "order": null}',
     "refunds")
case("T-11, label catalog", "T-11", MAY, '{"label": "catalog", "order": null}', "catalog")
named = sum(bool(re.search(r"\border \d+", text, re.I)) for text in texts.values())
unnamed = len(texts) - named
print(f"{named} of {len(texts)} tickets name an order. {named} + {unnamed} = {len(texts)}.")
print(f"Force that box and {unnamed} answers have nothing true to put in it.")
