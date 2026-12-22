"""Triage as fixed steps: code opens the ticket, one call picks a label, code checks it."""
from agent.tools.precise import box
from agent.workflows.step import ask_once
from agent.workflows.structured import Shape

LABELS = ("refunds", "pricing", "catalog", "cart", "orders")
FORM = Shape({"label": box("One of: " + ", ".join(LABELS))}, allowed={"label": LABELS})
PICK = ("Read this support ticket. Pick one label: refunds, pricing, catalog, cart or orders. "
        "Answer with the label only.\n\nTicket:\n")


def triage(ticket, model, meter=None):
    """One call, no tools. The label counts only if it is one of the five, else 'unsure'."""
    label = ask_once(model, PICK + ticket, meter).strip().lower()
    return label if label in LABELS else "unsure"


def attach(label):
    """The file a person needs for this label (code, no model)."""
    return f"shop/{label}.py"
