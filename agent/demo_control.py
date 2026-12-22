"""Prepared rules and scripts for the Level 6 demos. Nothing here understands language.

RuleModel answers exact text with a prepared reply. Files, edits, tests and clocks are real.
"""
import re

from agent.demo_edit import NEW_IMPORTS, OLD_IMPORTS, REFUNDS, add_help, ORDERS, REAL_LINE
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.tools.precise import precise_tools

CLAIM = "Done. Partial refunds now round to the nearest cent."
WRAP_UP = ("Not finished. The refund test still fails; I would look at the rounding line "
           "in shop/refunds.py next.")
ROUND_LINE = "    return share.quantize(CENT, rounding=ROUND_DOWN)"
ROUNDING = {"path": REFUNDS, "old_text": ROUND_LINE, "new_text": "    return to_money(share)"}
IMPORTS = {"path": REFUNDS, "old_text": OLD_IMPORTS, "new_text": NEW_IMPORTS}


def call(name, args):
    """A rule's reply: ask for one tool."""
    return lambda call_id, messages: ask(call_id, name, args)


def say(text):
    """A rule's reply: a final answer."""
    return lambda call_id, messages: answer(text)


def refund_rules(habit):
    """The stand-in's whole mind for the refund job. habit: "repeat" or "claim"."""
    return [
        ("harness", "Time to wrap up", say(WRAP_UP)),
        ("harness", "Nothing new", call("view_file", {"path": REFUNDS})),
        ("harness", "Not done yet", call("view_file", {"path": REFUNDS})),
        ("result", "shop/refunds.py, lines 1 to", call("replace_text", ROUNDING)),
        ("result", "changed one place", call("run_tests", {})),
        ("result", "2 failed", call("replace_text", IMPORTS)),
        ("result", "7 passed", say(CLAIM)),
        ("result", "1 failed", call("run_tests", {}) if habit == "repeat" else say(CLAIM)),
    ]


def refund_model(habit):
    return lambda: RuleModel(refund_rules(habit), call("run_tests", {}))


# The plan demo: plan one comes from Video 5's stale note (shop/refund.py does not exist).
PLANS = [
    "[>] open shop/refund.py\n[ ] fix the rounding line\n[ ] run the tests\n[ ] say done",
    "[>] open shop/refunds.py\n[ ] fix the rounding line\n[ ] run the tests\n[ ] say done",
    "[x] open shop/refunds.py\n[x] fix the rounding line\n[>] add the to_money import\n"
    "[ ] run the tests\n[ ] say done",
]
WHY = ["the first plan", "there is no shop/refund.py: the file is shop/refunds.py",
       "the edit broke an import: the new rounding needs to_money"]


def plan_reply(call_id, messages):
    """After a Surprise: the next plan. After a plan is saved: do the step marked [>]."""
    last = messages[-1]["content"]
    if last.startswith("[harness] Surprise"):
        n = sum(1 for m in messages if m["content"].startswith("[harness] Surprise"))
        return ask(call_id, "update_plan", {"plan": PLANS[min(n, 2)], "why": WHY[min(n, 2)]})
    doing = re.search(r"\[>\] (.+)", last).group(1)
    if "open" in doing:
        return ask(call_id, "view_file", {"path": re.search(r"shop/\w+\.py", doing).group(0)})
    if "import" in doing:
        return ask(call_id, "replace_text", IMPORTS)
    return ask(call_id, "run_tests", {})


def plan_model():
    rules = [("harness", "Surprise", plan_reply),
             ("result", "plan saved, version", plan_reply),
             ("result", "shop/refunds.py, lines 1 to", call("replace_text", ROUNDING)),
             ("result", "changed one place", call("run_tests", {})),
             ("result", "7 passed", say(CLAIM))]

    def first(call_id, messages):
        if call_id == "call_1":
            return ask(call_id, "update_plan", {"plan": PLANS[0], "why": WHY[0]})
        return ask(call_id, "run_tests", {})
    return RuleModel(rules, first)


# F6 has no test: the best honest ending is a question.
F6_QUESTION = ("shop/catalog.py raises KeyError('unknown product: ...') for an unknown SKU, "
               "and no test judges it. Is that clear enough, or should the shop have its own "
               "error? I would keep the KeyError and add a test, unless you want your own "
               "error type.")


def ask_model():
    question = call("ask_person", {"question": F6_QUESTION})
    rules = [("result", "shop/catalog.py, lines 1 to", question)]
    return RuleModel(rules, call("view_file", {"path": "shop/catalog.py"}))


# The easy job of Video 5 (one help text), with a plan: same edit, more steps.
HELP_LINE = "The line for one product. KeyError if the order has none."
STEPS = "[%s] view shop/orders.py\n[%s] add the help text\n[%s] run the tests"
HELP_ONE_PLAN = [
    ask("call_1", "update_plan", {"plan": STEPS % (">", " ", " ")}),
    ask("call_2", "view_file", {"path": ORDERS}),
    ask("call_3", "update_plan", {"plan": STEPS % ("x", ">", " ")}),
    ask("call_4", "replace_text", add_help(ORDERS, REAL_LINE, HELP_LINE)),
    ask("call_5", "update_plan", {"plan": STEPS % ("x", "x", ">")}),
    ask("call_6", "run_tests", {}),
    ask("call_7", "update_plan", {"plan": STEPS % ("x", "x", "x")}),
    answer("Added help text to Order.line_for. Tests: 1 failed, 6 passed, as before."),
]
ALWAYS_DONE = [answer(CLAIM) for _ in range(5)]

# Nightly triage: twenty tickets, one short list for each. The path is the same by design.
AREAS = [("refund", "refunds"), ("price", "pricing"), ("discount", "pricing"),
         ("product", "catalog"),
         ("sku", "catalog"), ("cart", "cart"), ("basket", "cart"), ("order", "orders")]


def triage_rules(name, text):
    """The prepared answers for one ticket: open it, find, search, open, test, label."""
    lower = text.lower()
    word, area = next((w, a) for w, a in AREAS if w in lower)
    return [ask("call_1", "view_file", {"path": f"tickets/{name}"}),
            ask("call_2", "find_files", {"name": area}),
            ask("call_3", "search_text", {"text": "def ", "folder": "shop"}),
            ask("call_4", "view_file", {"path": f"shop/{area}.py"}),
            ask("call_5", "run_tests", {}),
            answer(f"Label: {area} (matched the word '{word}' in the ticket).")]


CONTROL_SCRIPTS = {"refund-claims": (refund_model("claim"), precise_tools),
                   "refund-repeats": (refund_model("repeat"), precise_tools),
                   "refund-plan": (plan_model, precise_tools),
                   "ask-about-f6": (ask_model, precise_tools),
                   "always-done": (ALWAYS_DONE, precise_tools),
                   "help-one-plan": (HELP_ONE_PLAN, precise_tools)}
