"""Thinking and the answer share one cap. The sum, by hand, then a hand-written response through the real loop."""
from agent.control.control import Control
from agent.control.stop import render
from agent.loop import run_agent
from agent.providers.messages_style import MessagesStyle
from agent.providers.replay import ReplayModel
from agent.tools.registry import Registry

CAP, THINKING, ANSWER = 1000, 900, 300
print("HAND-MADE NUMBERS (not from a real model), to show the sum:")
print(f"  the reply cap is {CAP:,} tokens. Thinking used {THINKING}. The answer needs {ANSWER}.")
print(f"  {CAP:,} - {THINKING} = {CAP - THINKING} tokens are left, and the answer needs {ANSWER}: it is cut off.")
print()
body = {"content": [{"type": "thinking", "thinking": "(900 tokens of thinking)", "signature": "x"},
                    {"type": "text", "text": "The refund is wrong because the rounding mode drops the"}],
        "stop_reason": "max_tokens", "usage": {"input_tokens": 2600, "output_tokens": CAP}}
model = ReplayModel(MessagesStyle(max_tokens=CAP), [body])
result = run_agent("Fix the refund rounding.", model, Registry(), control=Control())
print("a hand-written response body, through the real loop (the stand-in cannot think; the loop is real):")
print(f"  stop_reason in the body: {body['stop_reason']}; usage output_tokens: {CAP}")
print(f"  the loop ran no tool and ended: {result.stop} after {result.steps} step")
print("  the report's last two lines:")
for line in render(result.report).split("\n")[-2:]:
    print("   " + line)
