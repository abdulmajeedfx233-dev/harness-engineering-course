"""Print what each logged request held: how many messages, and their roles."""
import json
import sys

from agent.budget import estimate_request

path = "runs/chat.jsonl"
if len(sys.argv) > 1:
    path = sys.argv[1]                      # or pass another log file

with open(path, encoding="utf-8") as f:
    for line in f:
        record = json.loads(line)
        if record["kind"] == "request":
            roles = []
            for message in record["messages"]:
                roles.append(message["role"])
            tokens = estimate_request(record["messages"])
            print(len(roles), "messages, about", tokens, "tokens:", roles)
