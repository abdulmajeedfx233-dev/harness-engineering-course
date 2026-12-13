"""Arc 6: read the log of an agent run, one line per record."""
import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "runs/agent.jsonl"
with open(path, encoding="utf-8") as f:
    for line in f:
        record = json.loads(line)
        if record["kind"] == "request":
            print("step", record["step"], ": sent", len(record["messages"]), "messages")
        elif record["kind"] == "reply":
            asked = []
            for call in record["tool_calls"]:
                asked.append(call["name"])
            print("step", record["step"], ": model said", record["stop_reason"], "and asked for", asked)
        else:
            print("         harness ran a tool ->", record["content"].splitlines()[0])
