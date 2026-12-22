"""Three runs of the same job, recounted from their logs: Video 5's, the deaf one under control, the one that hears."""
import json
import os
import sys

from agent.memory.session import read_events
from examples._log_sizes import request_sizes

DEFAULTS = [("Video 5's run", "runs/v05"), ("under control, deaf", "runs/v06-stuck"), ("under control, hears", "runs/v06-fixed")]
folders = [(name, path) for name, path in zip([d[0] for d in DEFAULTS], sys.argv[1:] or [d[1] for d in DEFAULTS])]


def row(name, folder):
    log = os.path.join(folder, ".agent", "sessions", "s5.jsonl")
    events, _ = read_events(log)
    steps = sum(1 for e in events if e["kind"] == "reply")
    sent = sum(whole for _, whole, _ in request_sizes(log))
    calls = {c["id"]: c for e in events if e["kind"] == "reply" for c in e["tool_calls"]}
    edited = sorted({calls[e["result"]["tool_call_id"]]["args"]["path"] for e in events
                     if e["kind"] == "tool_result" and not e["result"]["is_error"]
                     and calls[e["result"]["tool_call_id"]]["name"] in ("replace_text", "create_file")})
    with open(os.path.join(folder, "features.json"), encoding="utf-8") as f:
        f2 = next(x["status"] for x in json.load(f) if x["id"] == "F2")
    report = os.path.join(folder, ".agent", "reports", "s5.txt")
    if os.path.exists(report):
        first = open(report, encoding="utf-8").read().splitlines()[0].split("  ")[-1].split(":")[0].strip()
        known = f"a report: {first}"
    else:
        known = '"Done." (nobody checked)'
    return name, steps, sent, ", ".join(edited) or "none", f2, known


rows = [row(name, folder) for name, folder in folders]
print(f"{'':<22}{'steps':>6}{'characters sent':>17}  {'files changed':<18}{'F2':<9}what a person knows")
for name, steps, sent, edited, f2, known in rows:
    print(f"{name:<22}{steps:>6}{sent:>17,}  {edited:<18}{f2:<9}{known}")
