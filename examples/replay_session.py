"""Replay one session log: the events, the history they rebuild, and the proof."""
import json
import os
import sys

from agent.memory.session import fingerprint, read_events, replay

path = sys.argv[1]
events, torn = read_events(path)
for e in events:
    if e["kind"] == "start":
        what = f"task {e['task']!r}"
    elif e["kind"] == "reply":
        what = f"step {e['step']}: " + (", ".join(f"{c['name']} {json.dumps(c['args'])[:40]}" for c in e["tool_calls"]) or "final answer")
    elif e["kind"] == "tool_start":
        what = f"about to run {e['call']['name']}"
    elif e["kind"] == "seen":
        what = f"editor noted {e['path']} {e['digest']}"
    elif e["kind"] == "tool_result":
        what = f"result {e['result']['content'].splitlines()[0][:50]!r}"
    else:
        what = ", ".join(f"{k} {str(v)[:40]}" for k, v in e.items() if k in ("stop", "steps", "fingerprint"))
    print(f"{e['n']:>3} {e['kind']:<11} {what}")
rep = replay(events)
print(f"\nrebuilt {len(rep.conv)} messages from {len(events)} events")
end = rep.end
rebuilt = fingerprint(rep.conv)
print(f"fingerprint of the rebuilt history: {rebuilt}")
print(f"fingerprint in the end event:       {end['fingerprint'] if end else 'none (no end event)'}")
print("they match:", "yes" if end and end["fingerprint"] == rebuilt else "no")
workspace = os.path.dirname(os.path.dirname(os.path.dirname(path)))
old = os.path.join(workspace, "runs", "agent.jsonl")
if os.path.exists(old):
    print(f"\nthe old transcript of this run: {os.path.getsize(old):,} characters; the session log: {os.path.getsize(path):,}")
