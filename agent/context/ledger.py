"""The context ledger: sort one request into categories and count each."""
import json


def size(message):
    """Characters in one message: its text plus the inputs of any tool calls in it."""
    total = len(message["content"])
    for call in message.get("tool_calls", []):
        total += len(json.dumps(call["args"]))
    return total


def definitions_size(tools):
    """Characters in the tool definitions: one json.dumps per tool, added up."""
    return sum(len(json.dumps(tool)) for tool in tools)


def ledger(request, tools):
    """Rows of (category, characters), biggest category last. Empty rows are left out."""
    names = {}                                  # tool call id -> tool name
    for message in request:
        for call in message.get("tool_calls", []):
            names[call["id"]] = call["name"]
    totals = {}

    def add(category, amount):
        totals[category] = totals.get(category, 0) + amount

    seen_task = False
    for message in request:
        if message["role"] == "system":
            add("system prompt", size(message))
        elif message["role"] == "tool":
            add("results of " + names.get(message["tool_call_id"], "?"), size(message))
        elif message["role"] == "assistant":
            add("the model's words and calls", size(message))
        elif not seen_task:
            seen_task = True
            add("the task", size(message))
        else:
            add("later user messages", size(message))
    add("tool definitions", definitions_size(tools))
    rows = [(name, amount) for name, amount in totals.items() if amount > 0]
    return sorted(rows, key=lambda row: row[1])


def total(rows):
    return sum(amount for _, amount in rows)


def bar(rows, width=40):
    """A text bar for each row: how much of the request it takes up."""
    whole = total(rows)
    lines = []
    for name, amount in reversed(rows):
        share = amount / whole
        lines.append(f"{name:<30}{amount:>8,} {share * 100:5.1f}%  " + "#" * max(1, round(share * width)))
    lines.append(f"{'total':<30}{whole:>8,}")
    return "\n".join(lines)
