"""A two-call chain on T-01: first without a gate, then with one. The slip 1024 is prepared."""
from agent.demo_workflows import NO_GATE, REFUND_STAGES, Counting, stand_in
from agent.workflows.step import run_chain
from examples._saved import tickets

ticket = tickets()["T-01"]
print(ticket + "\n")
for name, stages in (("no gate", NO_GATE), ("with the gate no_new_numbers", REFUND_STAGES)):
    model = Counting(stand_in())
    chain = run_chain(stages, ticket, model)
    print(f"{name}: {chain.state}, {model.calls} model calls")
    print("  facts: " + chain.texts[0])
    print("  reply: " + (chain.texts[1] if len(chain.texts) > 1 else "(never written)"))
    print("  " + (f"stopped at {chain.why}; the ticket goes to a person" if chain.why else
                  "the reply goes to the customer"))
print("\nThe prepared slip: the stand-in's facts say order 1024. The ticket says 1042.")
print("\nSmall errors multiply (an assumption, not a measurement of any model):")
print("each step right 95 times in 100, every step equally good, mistakes independent")
right = 100
for steps in (1, 2, 3):
    right = right * 0.95
    print(f"  of 100 tickets, about {right:.0f} are fine after step {steps}")
print(f"shortcut: 0.95 x 0.95 x 0.95 = {0.95 ** 3:.3f}; ten steps: {0.95 ** 10:.3f}")
