"""Who says done? A check that is not the model, run when the model claims it."""
import os
import subprocess
import sys
import time
from collections import namedtuple

from agent.control.stop import Say, Stop
from agent.memory import checkpoint, tasks
from agent.tools.edit import digest

Verdict = namedtuple("Verdict", "state evidence")
PASS, FAIL, CANNOT_TELL = "pass", "fail", "cannot_tell"


def run_node(ws, node, timeout):
    """Run one check: (exit code, output), or ("timeout", "") if it does not end in time."""
    if node == "help-text":                     # a feature check that reads code, not tests
        missing = tasks.help_text_missing(ws)
        lines = "".join(f"E  {name} has no help text\n" for name in missing)
        return (1 if missing else 0), lines
    words = [sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", node]
    try:
        done = subprocess.run(words, cwd=ws, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout", ""
    return done.returncode, done.stdout + done.stderr


def first_line(output, start):
    """The first line that starts with `start`, without it. None if there is none."""
    for line in output.splitlines():
        if line.startswith(start):
            return line[len(start):].strip()
    return None


def failing_line(output):
    """The first `E ` line of a failed check, without pytest's own AssertionError label."""
    line = first_line(output, "E ")
    return line.removeprefix("AssertionError: ") if line else None


def error_line(output):
    """Why a check could not run: pytest's own `E ` line, or its ERROR line."""
    return (first_line(output, "E ") or first_line(output, "ERROR ")
            or first_line(output, "SyntaxError") or "no error line")


class Verifier:
    """Holds the goal fixed at the start; judges by running the check, not by a word."""

    def __init__(self, ws, feature=None, max_refusals=2, timeout=None, run=run_node,
                 tests=checkpoint.test_state, clock=time.monotonic):
        self.ws, self.feature, self.max_refusals = ws, feature, max_refusals
        self.timeout, self.run, self.tests, self.clock = timeout, run, tests, clock
        self.label = feature["id"] if feature else "the goal"
        self.node = feature["check"] if feature else None   # None: no check can judge it
        self.refusals = 0          # false "done" claims refused, counted over the whole run
        self.failing = set()       # the tests that failed at the start
        self.fingerprint = None    # the check's own file, at the start
        self.limit = timeout       # seconds one run of the check may take
        self.last = None           # the last Verdict, for the report
        self.note = ""
        self.summary = ""

    def check_file(self):
        return None if self.node in (None, "help-text") else self.node.split("::")[0]

    def file_digest(self):
        path = os.path.join(self.ws, self.check_file())
        with open(path, encoding="utf-8", newline="") as f:
            return digest(f.read())

    def start(self):
        """Run the check once, time it, fingerprint it. Stop if it exists but cannot run."""
        self.summary, self.failing = self.tests(self.ws)     # e.g. "1 failed, 6 passed"
        file = self.check_file()
        if self.node and file and not os.path.exists(os.path.join(self.ws, file)):
            self.note = f"no check exists for {self.label} yet ({file} is missing)"
            self.node = None
        if self.node is None:
            return None                              # nothing to run: the report will say so
        self.fingerprint = self.file_digest() if file else None
        began = self.clock()
        code, output = self.run(self.ws, self.node, self.timeout or 120)
        if code == "timeout":
            return Stop("check_broken", "the check did not end in 120 seconds")
        if code not in (0, 1):                       # 0 passes, 1 fails: both work
            return Stop("check_broken", "the check cannot run: " + error_line(output))
        self.limit = self.timeout or max(30, 10 * (self.clock() - began))
        return None

    def verdict(self):
        """Pass, fail or cannot_tell. Never decided by the model."""
        if self.node is None and self.feature:       # a feature with no check at all
            return Verdict(CANNOT_TELL, self.note or f"no check can judge {self.label}")
        if self.node and self.check_file() and self.file_digest() != self.fingerprint:
            return Verdict(CANNOT_TELL, f"the check file {self.check_file()} changed "
                           "since the start")
        if self.node:
            code, output = self.run(self.ws, self.node, self.limit)
            if code == "timeout":                    # one more try, then give up
                code, output = self.run(self.ws, self.node, self.limit)
            if code == "timeout":
                return Verdict(CANNOT_TELL, f"the check did not end in {self.limit:g} "
                               "seconds, twice")
            if code == 1:
                return Verdict(FAIL, failing_line(output) or "the check failed")
            if code != 0:                      # it ran at the start: our change broke it
                return Verdict(FAIL, "the check ran at the start and cannot run now: "
                               + error_line(output))
        new = sorted(self.tests(self.ws)[1] - self.failing)
        if new:
            names = ", ".join(n.split("::")[-1] for n in new)
            return Verdict(FAIL, f"{len(new)} tests that passed at the start fail now: "
                           + names)
        return Verdict(PASS, "the check passes, and no test fails that passed at the start")

    def check_now(self):
        """Judge now. A pass is written to the feature list by the one tool allowed to."""
        self.last = verdict = self.verdict()
        if verdict.state == PASS and self.feature and os.path.exists(tasks.path_of(self.ws)):
            tasks.mark(self.ws, self.feature["id"])
        return verdict

    def on_done(self, text):
        """The model says done. None lets it finish; Say sends it back; Stop ends the run."""
        verdict = self.check_now()
        if verdict.state == PASS:
            return None
        if verdict.state == CANNOT_TELL:
            timeout = verdict.evidence.startswith("the check did not end")
            return Stop("check_broken" if timeout else "needs_person", verdict.evidence)
        if self.refusals >= self.max_refusals:
            return Stop("not_verified",
                        f"said done {self.refusals + 1} times; {verdict.evidence}")
        self.refusals += 1
        return Say(f"[harness] Not done yet. The check for {self.label} failed: "
                   f"{verdict.evidence}. Fix that, then say done again. "
                   f"(refusal {self.refusals} of {self.max_refusals})")
