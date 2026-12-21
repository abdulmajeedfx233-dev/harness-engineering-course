"""Level 4's desk against Level 5's, in the same rows."""
import json
import os
import sys

from agent.cli import PROJECT
from agent.demo_memory import FACTS, WHAT_WERE_WE_DOING_V5
from agent.memory.session import read_events, replay


def v4_request1(folder):
    """The last 'request step 1' in V4's transcript: the question 'What were we doing?'."""
    path = os.path.join(folder, "runs", "agent.jsonl")
    if not os.path.exists(path):
        return None
    last = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["kind"] == "request" and r["step"] == 1:
                last = r["messages"]
    return last


def rows(ws, session):
    rep = replay(read_events(os.path.join(ws, ".agent", "sessions", session + ".jsonl"))[0])
    five = sum(len(m["content"]) for m in (rep.conv[:1])) + len(rep.system)
    old = v4_request1(os.path.join(PROJECT, "runs", "v04"))
    four = sum(len(m["content"]) for m in old) if old else None
    return [("characters in request 1", f"{four:,}" if four else "n/a", f"{five:,}"),
            ("facts from yesterday on the desk", "0", str(len(FACTS))),
            ("the answer", "I can't tell. This is the first message I can see.", rep.end["text"] if rep.end else "(none)")]


if __name__ == "__main__":
    print(f"{'':<34}{'Level 4':<16}Level 5")
    for name, a, b in rows(sys.argv[1], sys.argv[2])[:2]:
        print(f"{name:<34}{a:<16}{b}")
    for name, a, b in rows(sys.argv[1], sys.argv[2])[2:]:
        print(f"{name}, Level 4: {a}\n{name}, Level 5: {b}")
