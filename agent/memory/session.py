"""The session log: one JSON line per event, appended and forced to disk, and the replay of it."""
import hashlib
import json
import os
import time


class LogCorrupt(Exception):
    """A line in the middle of the log is broken: that is damage, not a cut-off last line."""


class SessionLog:
    """Appends events to one file. Earlier bytes are never changed. `n` goes up by one."""

    def __init__(self, path, session):
        self.path = path
        self.session = session
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.n = 0
        if os.path.exists(path):
            events, torn = read_events(path)       # a broken middle line raises here
            self.n = events[-1]["n"] if events else 0
            if torn:                               # a half line at the end: remove it before appending
                self.drop_torn_tail()

    def drop_torn_tail(self):
        with open(self.path, "rb") as f:
            data = f.read()
        end = data.rstrip(b"\n").rfind(b"\n") + 1
        with open(self.path, "wb") as f:
            f.write(data[:end])

    def append(self, kind, **data):
        self.n += 1
        record = {"n": self.n, "session": self.session, "time": round(time.time(), 3), "kind": kind}
        record.update(data)
        with open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(record) + "\n")
            f.flush()                              # from Python's buffer to the operating system
            os.fsync(f.fileno())                   # from the operating system to the disk
        return record


def read_events(path):
    """(events, torn). A broken LAST line is dropped and reported; a broken middle line raises."""
    with open(path, encoding="utf-8", newline="") as f:
        lines = [line for line in f.read().split("\n") if line.strip()]
    events, torn = [], False
    for number, line in enumerate(lines):
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            if number == len(lines) - 1:
                torn = True
            else:
                raise LogCorrupt(f"line {number + 1} of {os.path.basename(path)} is broken, "
                                 "and it is not the last line") from None
    return events, torn


def fingerprint(messages):
    """sha256 of the history written as JSON with sorted keys; the first 12 hex characters."""
    text = json.dumps(messages, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


class Replayed:
    """What the events say: the history rebuilt, the replies and results, the seen list, the open calls."""

    def __init__(self):
        self.task = ""
        self.system = ""
        self.start = {}
        self.conv = []            # the history rebuilt, as the loop would have built it
        self.replies = []         # the reply events
        self.results = {}         # call id -> result message
        self.seen = {}            # path -> fingerprint of what the editor noted last
        self.open_calls = []      # [(call, started)] for calls of the last reply with no result
        self.finished = False
        self.stop = None
        self.end = None
        self.steps = 0


def replay(events):
    """Start from nothing and apply the events in order. The same events give the same history."""
    rep = Replayed()
    started = set()
    last_calls = []
    for event in events:
        kind = event["kind"]
        if kind == "start":
            rep.start, rep.task, rep.system = event, event["task"], event.get("system", "")
            rep.conv.append({"role": "user", "content": rep.task})
        elif kind == "reply":
            rep.replies.append(event)
            rep.steps = len(rep.replies)
            rep.conv.append({"role": "assistant", "content": event["text"], "tool_calls": event["tool_calls"]})
            last_calls = event["tool_calls"]
        elif kind == "tool_start":
            started.add(event["call"]["id"])
        elif kind == "seen":
            rep.seen[event["path"]] = event["digest"]
        elif kind == "tool_result":
            rep.results[event["result"]["tool_call_id"]] = event["result"]
            rep.conv.append(event["result"])
        elif kind == "harness_message":
            rep.conv.append({"role": "user", "content": event["text"]})
        elif kind == "end":
            rep.finished, rep.stop, rep.end = True, event["stop"], event
    rep.open_calls = [(call, call["id"] in started) for call in last_calls if call["id"] not in rep.results]
    return rep


def summary(events):
    """Status, counts, open calls, checkpoints, and the longest run of one call with one result."""
    rep = replay(events)
    calls = {}
    for reply in rep.replies:
        for call in reply["tool_calls"]:
            calls[call["id"]] = call
    pairs = []
    for event in events:
        if event["kind"] == "tool_result":
            result = event["result"]
            call = calls.get(result["tool_call_id"], {"name": "?", "args": {}})
            pairs.append((call["name"], json.dumps(call["args"], sort_keys=True), result["content"]))
    longest = best = 0
    for i, pair in enumerate(pairs):
        best = best + 1 if i and pair == pairs[i - 1] else 1
        longest = max(longest, best)
    return {"status": "finished" if rep.finished else "interrupted",
            "stop": rep.stop, "replies": len(rep.replies), "results": len(rep.results),
            "open": [(c["name"], c["args"], started) for c, started in rep.open_calls],
            "checkpoints": sum(1 for e in events if e["kind"] == "checkpoint"),
            "refused": sum(1 for e in events if e["kind"] == "checkpoint_refused"),
            "longest_repeat": longest, "events": len(events)}
