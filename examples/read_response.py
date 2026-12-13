"""Arc 9: read a response envelope (an invented example in one provider's documented shape)."""
import json

from agent.model import Reply

with open("examples/sample_response.json", encoding="utf-8") as f:
    data = json.load(f)

text = ""
for block in data["content"]:             # content is a list of labelled blocks
    if block["type"] == "text":
        text = text + block["text"]
reply = Reply(text, data["stop_reason"], data["usage"])

print("text       :", reply.text)
print("stop reason:", reply.stop_reason)
print("usage      :", reply.usage)

with open("examples/sample_error.json", encoding="utf-8") as f:
    failure = json.load(f)
print("a failed call:", failure["error"]["type"], "-", failure["error"]["message"],
      "(request id", failure["request_id"] + ")")
