"""197 made-up tools, made by code, for counting. They do nothing: "made up".

20 things times 10 actions is 200; the first 197 are kept, so that three real tools of the
orders server make exactly 200. The numbers counted from them are a count of our own text."""
from agent.tools.precise import box, form
from agent.tools.registry import Tool

THINGS = ["invoices", "shipments", "suppliers", "coupons", "customers", "payments", "stock",
          "returns", "campaigns", "tickets", "warehouses", "couriers", "contracts", "budgets",
          "employees", "shifts", "reports", "taxes", "gift_cards", "bundles"]
NUMBER = box("The number, e.g. 1042", "integer")
MONTH = box("Year and month, e.g. 2026-11")
ACTIONS = {
    "list": ("List {t}, newest first, 20 to a page. Use it when you do not know the number "
             "yet.",
             {"page": box("Which page, 1 is the first", "integer")}, []),
    "get": ("Show one of the {t} by its number, with every field a member of staff may see.",
            {"id": NUMBER}, ["id"]),
    "search": ("Find {t} whose text contains your words. Returns numbers and titles only.",
               {"text": box("The words to look for")}, ["text"]),
    "create": ("Make a new entry in {t}. Fails if one with the same title exists.",
               {"title": box("A short title"), "note": box("Anything staff should know")},
               ["title"]),
    "update": ("Change the title or the note of one of the {t}. Other fields stay as they "
               "are.",
               {"id": NUMBER, "title": box("The new title"), "note": box("The new note")},
               ["id"]),
    "cancel": ("Cancel one of the {t}. It stays in the list, marked as cancelled.",
               {"id": NUMBER, "reason": box("Why, in one line")}, ["id", "reason"]),
    "count": ("Count {t} for one month.", {"month": MONTH}, ["month"]),
    "export": ("Write {t} for one month to a file and return its name.",
               {"month": MONTH, "format": box("csv or json")}, ["month"]),
    "assign": ("Give one of the {t} to a member of staff.",
               {"id": NUMBER, "to": box("The staff name")}, ["id", "to"]),
    "history": ("Show who changed one of the {t}, and when.", {"id": NUMBER}, ["id"]),
}


def made_up():
    """The first 197 tools, named like invoices__get. Their function only says "made up"."""
    tools = []
    for thing in THINGS:
        for action, (note, boxes, required) in ACTIONS.items():
            tools.append(Tool(f"{thing}__{action}", note.format(t=thing.replace("_", " ")),
                              form(boxes, required), lambda **args: "made up"))
    return tools[:197]
