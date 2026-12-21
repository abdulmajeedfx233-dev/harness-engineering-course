"""Clearing old tool results: keep the newest few at every step, or clear in batches."""
from agent.context.clearing import ClearRule
from agent.providers.messages_style import MessagesStyle
from examples._run4 import every_step, fresh_total, run_job, units

policies = [("keep all (no clearing)", None),
            ("keep last 2, every step", every_step(2)),
            ("keep last 3, every step", every_step(3)),
            ("keep last 4, every step", every_step(4)),
            ("batched: 9,000 down to 6,000, keep 2", ClearRule(9_000, 6_000, 2))]
print(f"{'policy':<38}{'biggest':>8}{'all 15':>9}{'fresh':>8}{'cached units':>14}{'clears':>8}")
for label, rule in policies:
    run = run_job(clear=rule)
    rows, fresh = fresh_total(run)
    cached = units(rows)
    shown = f"{cached[1]:,}" if cached else "not yet checked"
    clears = len(run["window"].events)
    print(f"{label:<38}{max(run['sizes']):>8,}{sum(run['sizes']):>9,}{fresh:>8,}{shown:>14}{clears:>8}")
print("units are arithmetic, not a bill; both columns come from the same 15 requests")

print("\nsanity checks:")
none = run_job(clear=every_step(0))
stubs = [m["content"] for m in none["window"].requests[-1] if m["role"] == "tool"]
print("  keep none: every result in request 15 is a stub:", all(s.startswith("[cleared") for s in stubs))
print("  a stub:", stubs[0])
body = MessagesStyle().to_request(none["window"].requests[-1], none["window"].tools)
calls = [b["id"] for m in body["messages"] if m["role"] == "assistant" for b in m["content"] if b["type"] == "tool_use"]
results = [b["tool_use_id"] for m in body["messages"] if m["role"] == "user" and isinstance(m["content"], list)
           for b in m["content"]]
print("  every call still has its result in the request body:", calls == results)
