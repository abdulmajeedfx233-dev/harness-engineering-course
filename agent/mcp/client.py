"""Our side of the pipe: start another program, ask it, wait with a clock, close it.

Like a phone call: dial (start), ask, keep an eye on the clock, hang up (close).
We trust nothing about the other program: not its format, speed, health or size."""
import json
import os
import queue
import subprocess
import sys
import threading
import time
import tomllib

from agent.mcp.wire import request, to_line
from agent.tools.command import stop_all

KEEP = ("SYSTEMROOT", "PATH", "TEMP", "HOME", "LANG")     # what a program needs to start
CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "servers.toml")


class ServerFailed(Exception):
    """The other program broke: gone, silent, or talking nonsense."""


class ProtocolError(Exception):
    """The server answered: I cannot handle this request."""


class ToolSaidNo(Exception):
    """The tool ran and refused. Its words are for the model."""


def small_env():
    """The few named settings a server really needs. No passwords travel with it."""
    return {name: os.environ[name] for name in KEEP if name in os.environ}


def load(path=CONFIG):
    with open(path, "rb") as f:
        return tomllib.load(f)


def open_server(name, config=None, **more):
    """A Server for a name in servers.toml. A name that is not there is never started."""
    config = config or load()
    if name not in config:
        raise ServerFailed(f"no server called '{name}' in servers.toml")
    return Server(name, config[name]["command"], **more)


class Server:
    def __init__(self, name, words, seconds=5, start_seconds=60, env=None, log=None,
                 trace=None):
        self.name, self.words = name, words
        self.seconds, self.start_seconds = seconds, start_seconds    # two clocks
        self.env = small_env() if env is None else env
        self.log = log or subprocess.DEVNULL     # a file for its notes, not a pipe
        self.trace = trace                       # trace(">" or "<", line): both ways
        self.process, self.number, self.started, self.aside = None, 0, [], 0

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.close()

    def start(self):
        """Dial: start the program with both pipes in our hands, then say hello."""
        words = [sys.executable if word == "python" else word for word in self.words]
        self.process = subprocess.Popen(words, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self.log, env=self.env, start_new_session=True)
        self.started.append(self.process.pid)
        self.lines = queue.Queue()
        reader = threading.Thread(target=self.read, args=(self.process, self.lines))
        reader.daemon = True
        reader.start()
        try:
            self.tell("server/discover", self.start_seconds)      # awake? the long clock
        except ProtocolError:
            self.close()
            raise

    @staticmethod
    def read(process, lines):
        """A second pair of hands: puts each line in the tray as it arrives."""
        try:
            for line in process.stdout:
                lines.put(line)
        except (OSError, ValueError):
            pass
        lines.put(None)                          # the pipe ended: the program is gone

    def ask(self, method, **params):
        """One question on the short clock. A closed server is started again first."""
        if self.process is None:
            self.start()
        return self.tell(method, self.seconds, **params)

    def call(self, name, args):
        """Run one tool over there. Its text comes back, or ToolSaidNo with its reason."""
        answer = self.ask("tools/call", name=name, arguments=args)
        text = "\n".join(part["text"] for part in answer["content"] if part["type"] == "text")
        if answer.get("isError"):
            raise ToolSaidNo(text)
        return text

    def tell(self, method, seconds, **params):
        self.number += 1
        line = to_line(request(self.number, method, **params))
        self.note(">", line)
        try:
            self.process.stdin.write(line.encode("utf-8") + b"\n")
            self.process.stdin.flush()
            reply = self.wait_for(self.number, seconds)
        except OSError:                          # the pipe is broken: nobody is there
            raise ServerFailed(f"'{self.name}' is gone (exit code {self.close()})") from None
        except ServerFailed:
            self.close()                         # a broken rule: close; next ask starts anew
            raise
        return self.unwrap(reply)

    def wait_for(self, number, limit):
        """Wait for the answer that carries OUR number. Other lines are put aside."""
        end = time.monotonic() + limit
        while True:
            try:
                line = self.lines.get(timeout=max(0, end - time.monotonic()))
            except queue.Empty:
                raise ServerFailed(f"no answer from '{self.name}' in {limit} seconds; "
                                   "stopped it") from None
            if line is None:                     # the output pipe ended
                raise ServerFailed(self.ended())
            text = line.decode("utf-8", "replace").strip()
            reply = self.parse(text)
            if reply.get("id") == number:        # the number check: an old answer is not ours
                return reply
            self.aside += 1

    def ended(self):
        """Its output is closed. Two seconds to end by itself; one that stays is stopped."""
        try:
            code = self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            stop_all(self.process)
            self.process.wait()
            return f"'{self.name}' closed its output but kept running; stopped it"
        return f"'{self.name}' ended in the middle (exit code {code})"

    def parse(self, text):
        self.note("<", text)
        try:
            message = json.loads(text)
        except ValueError:
            message = None
        if not isinstance(message, dict):
            raise ServerFailed(f"'{self.name}' sent a line that is not a message: "
                               f"{text[:60]!r}")
        return message

    def unwrap(self, reply):
        if "error" in reply:
            raise ProtocolError(f"{reply['error']['message']} ({reply['error']['code']})")
        done = reply["result"].get("resultType", "complete")      # missing counts as complete
        if done != "complete":
            self.close()
            raise ServerFailed(f"'{self.name}' wants something from a person ({done}); "
                               "this client cannot give it")
        return reply["result"]

    def note(self, arrow, text):
        if self.trace:
            self.trace(arrow, text)

    def close(self):
        """Hang up: close the pipe, and a good server ends by itself. If not, stop it."""
        process, self.process = self.process, None
        if process is None:
            return None
        try:
            process.stdin.close()
        except OSError:
            pass
        try:
            return process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            stop_all(process)                    # Video 3's tool: the program and its children
            return process.wait()
