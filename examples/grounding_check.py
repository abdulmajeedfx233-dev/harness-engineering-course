"""The answer is prepared. Is every fact in it on the desk (request 1) and true on disk?"""
import ast
import os
import sys

from agent.demo_memory import FACTS
from agent.memory import tasks
from agent.memory.session import read_events, replay
from examples.before_after_memory import rows

ws, session = sys.argv[1], sys.argv[2]
rep = replay(read_events(os.path.join(ws, ".agent", "sessions", session + ".jsonl"))[0])
request1 = rep.system + "\n" + rep.task
print(f"request 1 holds {len(rep.system) + len(rep.task):,} characters of messages (the start-up brief and the question; tool definitions come on top)")
print("the prepared answer:", rep.end["text"] if rep.end else "(the session has no end)")
good = 0


def on_disk(check):
    kind, a, b = check
    if kind == "feature":
        return next(f for f in tasks.load(ws) if f["id"] == a)["status"] == b
    if kind == "file_has":
        path = os.path.join(ws, a)
        return os.path.isfile(path) and b in open(path, encoding="utf-8").read()
    if kind == "next":
        nxt = tasks.next_feature(ws)
        return bool(nxt) and nxt["id"] == a
    return False


print()
for number, (claim, evidence, check) in enumerate(FACTS, start=1):
    in_request = evidence in request1
    true_now = on_disk(check)
    good += in_request and true_now
    print(f"fact {number}: {claim}")
    print(f"   in request 1: {'yes' if in_request else 'NO'} ({evidence!r})")
    print(f"   true on disk: {'yes' if true_now else 'NO'} ({check[0]} {check[1]} {check[2]})".rstrip())
print(f"\n{good} of {len(FACTS)} facts are in request 1 and true on disk")
print(f"\n{'':<34}{'Level 4':<16}Level 5")
for name, a, b in rows(ws, session)[:2]:
    print(f"{name:<34}{a:<16}{b}")
answers = rows(ws, session)[2]
print("the answer, Level 4:", answers[1])
print("the answer, Level 5:", answers[2])
