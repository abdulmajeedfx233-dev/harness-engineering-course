"""A router with a way out: three tickets take three paths, a strange one takes the exit."""
from agent.demo_workflows import REFUND_STAGES, ROUTE, Counting, stand_in
from agent.workflows.router import route
from agent.workflows.step import run_chain
from agent.workflows.structured import ask_for
from agent.workflows.triage import FORM, LABELS, attach
from examples._saved import tickets

GIFT = ("Ticket T-99\nFrom: customer99@example.com\nSubject: Gift cards?\n\n"
        "Do you sell gift cards?\n\nThanks,\nA customer of example.com")
model = Counting(stand_in())


def refunds(ticket):
    chain = run_chain(REFUND_STAGES, ticket, model)
    return f"chain {chain.state}" + (f", {chain.why}" if chain.why else "")


PATHS = {label: (lambda ticket, label=label: f"file {attach(label)}") for label in LABELS}
PATHS["refunds"] = refunds
FALLBACK = lambda ticket: "for a person"        # noqa: E731


def handle(name, ticket):
    answer = ask_for(model, ROUTE + ticket, FORM)
    path, run = route(answer, PATHS, FALLBACK)
    print(f"{name}: answer {answer.data}, {answer.calls} calls -> {path}: {run(ticket)}")
    if path == "fallback":
        print("  why: " + "; ".join(answer.problems))


texts = tickets()
for name in ("T-01", "T-05", "T-13"):
    handle(name, texts[name])
print("\nA ticket nobody planned for:\n" + GIFT + "\n")
handle("T-99", GIFT)
print("(prepared: the stand-in answers 'gift cards', which is not on the list)")
