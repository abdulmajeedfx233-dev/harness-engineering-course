"""Read Video 6's saved nightly_triage capture, and the tickets and the key of Video 7."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # example-shop
SAVED = os.path.join(ROOT, "..", "build", "v06", "captures", "nightly_triage.txt")
TICKETS = os.path.join(ROOT, "examples", "tickets")


def tickets():
    """{name: text}, read as UTF-8 the way nightly_triage reads them."""
    names = sorted(os.listdir(TICKETS))
    return {n[:-4]: open(os.path.join(TICKETS, n), encoding="utf-8").read() for n in names}


def key():
    """{ticket: label}: our own answer key, written before any comparison was run."""
    path = os.path.join(ROOT, "examples", "ticket_labels.txt")
    lines = open(path, encoding="utf-8").read().split("\n")
    return {line.split()[0]: line.split()[1] for line in lines if line.strip()}


def saved_run(path=None):
    """(labels by ticket, totals) from the saved agent run."""
    text = open(path or SAVED, encoding="utf-8").read()
    labels = dict(re.findall(r"^(T-\d+)  done  .*Label: (\w+)$", text, re.M))
    words = r"(\d+) model calls, (\d+) tool calls, ([\d,]+) characters sent, (\d+) seconds"
    found = re.search(words, text.split("totals for")[1])
    calls, tools, chars, seconds = (int(x.replace(",", "")) for x in found.groups())
    return labels, {"calls": calls, "tools": tools, "chars": chars, "seconds": seconds}


def scratch():
    """A fresh copy of the Level 6 base workspace, in runs/v07-scratch (not V6's scratch)."""
    import shutil

    from examples import _scratch
    folder = os.path.abspath(os.path.join("runs", "v07-scratch"))
    if os.path.exists(folder):
        shutil.rmtree(folder, onerror=_scratch.force)
    _scratch.folders.append(folder)                  # _scratch's own exit hook deletes it
    shutil.copytree(_scratch.BASE, folder)
    return folder
