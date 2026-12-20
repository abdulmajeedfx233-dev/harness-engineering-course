"""One long output, cut in two ways. Which one still holds the answer?"""
import subprocess
import sys

from agent.tools.limits import head_and_tail
from agent.tools.registry import clip

output = subprocess.run([sys.executable, "examples/check_orders.py"],
                        capture_output=True, text=True).stdout.strip()
print("the program printed", len(output), "characters")

print("\nLevel 2, keep the start. The last two lines the model sees:")
print("\n".join(clip(output).splitlines()[-2:]))

print("\nLevel 3, keep both ends. The last two lines the model sees:")
print("\n".join(head_and_tail(output).splitlines()[-2:]))
