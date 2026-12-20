"""We allow two seconds. How long do we really wait, if the program starts another one?"""
import subprocess
import sys
import time

from agent.tools.command import Command

CHILD = "import time; time.sleep(20)"
PARENT = f"import subprocess, sys; subprocess.run([sys.executable, '-c', '{CHILD}'])"

began = time.time()
try:
    subprocess.run([sys.executable, "-c", PARENT], capture_output=True, timeout=2)
except subprocess.TimeoutExpired:
    print("stop only the program:   we waited", round(time.time() - began), "seconds")

began = time.time()
try:
    Command(".", timeout=2).run_command(f'python -c "{PARENT}"')
except ValueError:
    print("stop everything it began: we waited", round(time.time() - began), "seconds")
