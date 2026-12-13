"""A pretend agent loop: one hard-coded model, one pretend tool."""


def pretend_model(history):
    """Hard-coded: ask for the tests once, then give a final answer."""
    for message in history:
        if message["role"] == "tool":       # we already have a tool result
            return {"type": "final", "text": "One refund test fails: a rounding bug."}
    return {"type": "tool_request", "tool": "run_tests"}


def run_tests():
    return "1 failed, 5 passed"             # pretend result, for now


history = [{"role": "user", "content": "Check the shop's tests."}]
for step in range(5):                       # a hard cap, so it always ends
    reply = pretend_model(history)
    if reply["type"] == "final":
        print("final:", reply["text"])
        break
    result = run_tests()                    # the HARNESS runs the tool
    history.append({"role": "tool", "content": result})
    print("step", step, ": ran", reply["tool"], "->", result)
