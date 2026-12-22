"""Eight calls ask for room at the same moment. Look first and pay later: all eight go."""
import threading

from agent.control.policy import Limits
from agent.schema import ToolReply
from agent.workflows.shared import OutOfBudget, SharedMeter

REQUEST = [{"role": "user", "content": "x" * 150}]       # 150 characters: 50 tokens
REPLY = ToolReply("y" * 594)              # a stand-in that always writes 594 characters
LIMIT = 1_000


def eight_calls(hold):
    meter, together = SharedMeter(Limits(tokens=LIMIT)), threading.Barrier(8)
    went, refused = [], []

    def one_call():
        if hold:
            together.wait()                # all eight ask at the same moment: the worst case
            try:
                need = meter.hold(REQUEST)     # look and reserve in one move
            except OutOfBudget:
                return refused.append(1)       # refused before any call was made
            meter.settle(need, REPLY)
        else:
            verdict, _ = meter.room(1, REQUEST, [])      # Level 6's way: look ...
            together.wait()
            if verdict == "stop":
                return refused.append(1)
            meter.record(50, REPLY)                      # ... and pay later
        went.append(1)

    threads = [threading.Thread(target=one_call) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return len(went), len(refused), meter.budget.spent


print(f"Limit {LIMIT:,} tokens. Eight calls, each wanting room for 250 (50 + 200 reserved).")
print("We make all eight look at the same moment (a barrier): the worst case, on purpose.\n")
for hold, name in ((False, "look first, pay later"), (True, "hold first, then call")):
    went, refused, spent = eight_calls(hold)
    verdict = "over the limit" if spent > LIMIT else "inside the limit"
    print(f"{name}: {went} went, {refused} refused before any call, "
          f"spent {spent:,} of {LIMIT:,} tokens  <- {verdict}")
print(f"\nCheck: {LIMIT:,} / 250 = {LIMIT // 250} calls fit.")
print(f"Each really spent 50 + 199 = 249: 4 x 249 = {4 * 249}, 8 x 249 = {8 * 249:,}.")
