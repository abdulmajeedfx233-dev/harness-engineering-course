"""Checks that prove we kept what matters. They run on recorded runs, after the fact."""
import os
import re


def window_text(request):
    """Everything the model could read in one request: text and the inputs of earlier calls."""
    parts = []
    for message in request:
        parts.append(message["content"])
        for call in message.get("tool_calls", []):
            parts.extend(str(value) for value in call["args"].values())
    return "\n".join(parts)


def needs_check(requests, replies):
    """For every edit the model asked for, was its old_text inside the window it was sent?
    requests[i] is what the model saw at step i + 1; replies[i] is what it answered.
    Returns the failures as (step, path, first line of old_text). Empty list: it passes.
    It tells us the model COULD have seen the text, not what a real model would do."""
    failures = []
    for step, (request, reply) in enumerate(zip(requests, replies), start=1):
        text = window_text(request)
        for call in reply.tool_calls:
            if call["name"] == "replace_text" and call["args"]["old_text"] not in text:
                old = call["args"]["old_text"].strip().splitlines()[0]
                failures.append((step, call["args"]["path"], old))
    return failures


def stale_copies(pasted, workspace):
    """pasted maps a path to the file text that was pasted into the window.
    Returns the paths whose file on disk no longer matches that copy."""
    stale = []
    for path, text in pasted.items():
        with open(os.path.join(workspace, path), encoding="utf-8") as f:
            if f.read() != text:
                stale.append(path)
    return stale


PATH_WORD = re.compile(r"[\w./-]+")


def notes_check(notes_text, workspace):
    """Every path the notes name (written in backticks) must exist. Returns the missing ones."""
    missing = []
    for span in re.findall(r"`([^`]+)`", notes_text):
        for word in PATH_WORD.findall(span):
            word = word.strip(".")
            if "/" in word or word.endswith(".py"):
                if word not in missing and not os.path.exists(os.path.join(workspace, word)):
                    missing.append(word)
    return missing


def pins_missing(messages, pins):
    """Which pinned strings no longer appear anywhere in these messages?"""
    text = "\n".join(m["content"] for m in messages)
    return [pin for pin in pins if pin not in text]
