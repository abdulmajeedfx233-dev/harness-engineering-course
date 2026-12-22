"""The same twenty tickets in fixed steps, counted next to the saved agent night."""
import sys
import time

from agent.demo_control import triage_rules
from agent.demo_workflows import Counting, stand_in
from agent.memory import checkpoint
from agent.workflows.triage import PICK, triage
from examples._saved import key, saved_run, scratch, tickets

texts, answers = tickets(), key()
agent_labels, agent = saved_run(sys.argv[1] if len(sys.argv) > 1 else None)
model = Counting(stand_in())
began = time.monotonic()
labels = {name: triage(text, model) for name, text in texts.items()}
steps_seconds = time.monotonic() - began
began = time.monotonic()
checkpoint.test_state(scratch())               # the tests, once for the night: really run
tests_seconds = time.monotonic() - began
runs = sum(r.tool_calls[0]["name"] == "run_tests" for name, text in texts.items()
           for r in triage_rules(name + ".txt", text) if r.tool_calls)
same = sum(labels[n] == agent_labels[n] for n in texts)
by_agent = sum(agent_labels[n] == answers[n] for n in texts)
by_steps = sum(labels[n] == answers[n] for n in texts)
both = steps_seconds + tests_seconds
seconds = f"{both:.1f} (tests {tests_seconds:.1f}, rest {steps_seconds:.1f})"
rows = [("model calls", agent["calls"], model.calls),
        ("tool calls", agent["tools"], model.asked),
        ("characters sent", f"{agent['chars']:,}", f"{model.sent:,}"),
        ("test runs", runs, 1), ("seconds", agent["seconds"], seconds),
        ("same label as the agent run", "", f"{same} of 20"),
        ("label matches our key", f"{by_agent} of 20", f"{by_steps} of 20")]
print(f"{'':<30}{'twenty agents (saved run)':<28}fixed steps")
for name, was, now in rows:
    print(f"{name:<30}{was!s:<28}{now}")
chars = sum(map(len, texts.values()))
print(f"\ncheck: the instruction is {len(PICK)} characters, sent 20 times: "
      f"{len(PICK) * 20:,}.")
print(f"The twenty tickets together: {chars:,}. Sum: {len(PICK) * 20 + chars:,}.")
for name in texts:
    if labels[name] != answers[name] or agent_labels[name] != answers[name]:
        print(f"{name}: agent {agent_labels[name]}, fixed {labels[name]}, key {answers[name]}")
