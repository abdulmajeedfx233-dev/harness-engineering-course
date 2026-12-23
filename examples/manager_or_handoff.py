"""One customer, two ways: the front desk asks a specialist, or hands the call over."""
from agent.context.window import Window
from agent.demo_team import answer, ask
from agent.loop import run_agent
from agent.providers.reactive import RuleModel
from agent.team.handoff import Desk, take_over, transfer_tool
from agent.tools.precise import box, form, precise_tools
from agent.tools.registry import Registry, Tool
from examples._frozen import frozen

CHAT = "Customer: I sent back one of my two shirts. The receipt says 15.73. I got 15.72. Why?"
QUESTION = "Does refund_amount round to the nearest cent?"


def front_manager(call_id, messages):
    if any(m["role"] == "tool" for m in messages):
        return answer("You are right, one cent is missing. I have asked for it back.")
    return ask(call_id, "ask_refunds", {"question": QUESTION})


def front_hand(call_id, messages):
    return ask(call_id, "transfer_to_refunds", {})


def specialist(call_id, messages):
    seen = [m for m in messages if m["role"] == "tool" and "refunds.py," in m["content"]]
    if not seen:
        return ask(call_id, "view_file", {"path": "shop/refunds.py"})
    return answer("Refunds here. Line 18 rounds down, so one cent is missing.")


def readers(root):
    """The specialist may only read: the one tool view_file."""
    every, mine = precise_tools(root), Registry(10_000)
    mine.add(every.tools["view_file"])
    return mine


def holds(window, words="15.73"):
    return words in str(window.requests[0])


if __name__ == "__main__":
    root = frozen()
    print(CHAT, "\n")
    wr = Window("You are the refunds specialist.", 12_000)

    def ask_refunds(question):
        return run_agent(question, RuleModel([], specialist), readers(root), window=wr).text
    tools = Registry(10_000)
    note = "Ask the refunds specialist one question. You keep the conversation."
    tools.add(Tool("ask_refunds", note, form({"question": box("One question")}, ["question"]),
                   ask_refunds))
    wf = Window("You are the front desk.", 12_000)
    run = run_agent(CHAT, RuleModel([], front_manager), tools, window=wf)
    print("MANAGER (spawn_agent all along)")
    print(f"  the specialist saw the customer's words: {holds(wr)}; it saw only {QUESTION!r}")
    print(f"  front desk ended {run.stop}. Last word, the front desk: {run.text}")

    tools = Registry(10_000)
    gone = "Hand the whole conversation to refunds. It will not come back to you."
    tools.add(transfer_tool("refunds", gone))
    wf = Window("You are the front desk.", 12_000)
    desk = Desk(say=print)
    first = run_agent(CHAT, RuleModel([], front_hand), tools, window=wf, control=desk)
    print("\nHAND-OFF")
    print(f"  front desk ended {first.stop}: {first.text} (after {first.steps} step)")
    ws = Window("You are the refunds specialist.", 12_000)
    second = take_over(first, RuleModel([], specialist), readers(root), ws)
    print(f"  the specialist's first request holds the customer's words: {holds(ws)}")
    print(f"  Last word, the specialist: {second.text}")
    print("\nNeed a fact? Ask. Need to leave? Hand over. Nothing brings the call back.")
