"""Statelessness, proved by looking at what each call actually received."""
from agent.messages import Conversation
from agent.model import ScriptedModel

# Experiment 1: two separate requests. Nothing is shared between them.
model = ScriptedModel(["Nice to meet you, Sam.", "I don't know your name."])
first = Conversation()
first.add("user", "My name is Sam.")
model.complete(first.to_request())
second = Conversation()
second.add("user", "What is my name?")
model.complete(second.to_request())
print("WITHOUT history, call 2 received:")
for message in model.calls[1]:
    print("  ", message)

# Experiment 2: one conversation, resent in full every time.
model = ScriptedModel(["Nice to meet you, Sam.", "Your name is Sam."])
conv = Conversation()
conv.add("user", "My name is Sam.")
reply = model.complete(conv.to_request())
conv.add("assistant", reply.text)           # the harness keeps the reply
conv.add("user", "What is my name?")
model.complete(conv.to_request())
print("WITH history, call 2 received:")
for message in model.calls[1]:
    print("  ", message)
