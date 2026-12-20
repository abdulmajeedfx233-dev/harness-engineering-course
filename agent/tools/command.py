"""run_command: any one program, with limits. NOT a sandbox (that is Level 10)."""
import os
import shlex
import signal
import subprocess
import sys

from agent.tools.limits import head_and_tail


def stop_all(process):
    """Stop a program and every program that it started."""
    if os.name == "nt":                            # Windows
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)],
                       capture_output=True)
    else:                                          # Linux and macOS
        os.killpg(process.pid, signal.SIGKILL)


class Command:
    def __init__(self, root, timeout=30):
        self.root = root           # every command starts in the workspace
        self.timeout = timeout     # seconds before we stop it

    def start(self, words):
        return subprocess.Popen(
            words,
            cwd=self.root,
            stdin=subprocess.DEVNULL,              # nobody is there to type an answer
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,              # errors and output in one stream
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            encoding="utf-8", errors="replace",
            start_new_session=True,                # its own group, so we can stop all of it
        )

    def run_command(self, command):
        words = shlex.split(command)               # "python -m pytest" -> three words
        if not words:
            raise ValueError("the command is empty")
        if words[0] == "python":
            words[0] = sys.executable              # the same Python that runs us
        try:
            process = self.start(words)
        except FileNotFoundError:
            raise ValueError(f"there is no program called {words[0]}") from None
        try:
            output, _ = process.communicate(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            stop_all(process)
            output, _ = process.communicate()      # what it printed before we stopped it
            raise ValueError(f"stopped: no end after {self.timeout} seconds.\n"
                             "Run a smaller part, or one that ends by itself. "
                             f"It printed: {head_and_tail(output.strip()) or 'nothing'}") from None
        return f"exit code {process.returncode}\n" + head_and_tail(output.strip())
