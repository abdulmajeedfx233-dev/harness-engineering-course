"""A plan the harness holds: steps with a state, ticks that need proof, surprises."""
import re

from agent.control.stop import Say
from agent.tools.precise import box, form
from agent.tools.registry import Tool

LINE = re.compile(r"^\[( |>|x)\] (.+?)(?: \(steps? [\d, ]+\))?$")   # the (step 3) tail is ours
FAILED = re.compile(r"(\d+) failed")


def parse(text):
    """One step per line: [ ] to do, [>] doing, [x] done. Returns [(mark, words)]."""
    steps = []
    for line in text.strip().splitlines():
        found = LINE.match(line.strip())
        if not found:
            raise ValueError(f"'{line.strip()[:40]}' is not a step. Write each step on "
                             "its own line as [ ] words, [>] words or [x] words.")
        steps.append((found.group(1), found.group(2)))
    return steps


class Plan:
    """The versions of the plan, and what the harness has seen since the last one."""

    def __init__(self):
        self.versions = []       # every accepted plan, oldest first
        self.ok_steps = []       # step numbers of the calls that worked since the last update
        self.surprise = False    # a surprise is waiting for an answer
        self.failures = None     # how many tests failed the last time they ran

    def ticks(self, steps):
        """The positions of steps that are [x] now and were not [x] in the last version."""
        old = {w for m, w in parse(self.versions[-1]) if m == "x"} if self.versions else set()
        return [i for i, (mark, words) in enumerate(steps) if mark == "x" and words not in old]

    def refuse(self, steps, why):
        """The refusals, each one an instruction (Video 3): what is wrong, and what to do."""
        if not 3 <= len(steps) <= 7:
            raise ValueError(f"a plan has 3 to 7 steps, this one has {len(steps)}. "
                             "Fewer is not a plan; more is guesswork.")
        marks = [mark for mark, _ in steps]
        if marks.count(">") != 1 and marks.count("x") != len(steps):
            raise ValueError("mark exactly one step [>], the one you are doing now.")
        if len(self.ticks(steps)) > len(self.ok_steps):
            raise ValueError(f"you ticked {len(self.ticks(steps))} steps, but only "
                             f"{len(self.ok_steps)} tool calls worked since the last plan. "
                             "Tick only what a call showed.")
        if self.surprise and not why.strip():
            raise ValueError("a surprise is waiting. Say in why what it changes, "
                             "or why the plan still holds.")

    def update(self, plan, why=""):
        """The one tool that writes the plan. A new tick gets the step that proves it."""
        steps = parse(plan)
        self.refuse(steps, why)
        ticks = self.ticks(steps)
        lines = []
        for i, (mark, words) in enumerate(steps):
            proof = f" (step {self.ok_steps[ticks.index(i)]})" if i in ticks else ""
            lines.append(f"[{mark}] {words}{proof}")
        self.versions.append("\n".join(lines))
        self.ok_steps, self.surprise = [], False
        return f"plan saved, version {len(self.versions)}:\n" + self.versions[-1]

    def worse(self, text):
        """The tests ran: did more fail than last time? Returns what to tell, or None."""
        found, before = FAILED.search(text), self.failures
        self.failures = int(found.group(1)) if found else self.failures
        if found and before is not None and self.failures > before:
            return f"the tests went from {before} failed to {self.failures} failed"
        return None

    def saw(self, calls, results, step=0):
        """Count the calls that worked. Returns a Say if something surprised the plan."""
        news = None
        for call, result in zip(calls, results):
            if call["name"] == "update_plan":
                continue
            if result["is_error"]:
                first = result["content"].splitlines()[0]
                news = news or re.sub(r"^\w+ failed: \w+: ", "", first)
                continue
            self.ok_steps.append(step)
            if call["name"] == "run_tests":
                news = news or self.worse(result["content"])
        if not self.versions or self.surprise or news is None:
            return None                 # no plan yet, already asked, or no surprise
        self.surprise = True
        return Say(f"[harness] Surprise: {news}. Does your plan still hold? "
                   "Update it, or say why it holds.")


def plan_tool(plan):
    """update_plan(plan, why): the model's only way to change the plan."""
    note = ("Write or change your plan: 3 to 7 steps, one per line, as [ ] to do, "
            "[>] doing now, [x] done. Tick a step only after a tool call showed it. "
            "Say why when a surprise changed it.")
    boxes = {"plan": box("The whole plan, one step per line"),
             "why": box("What changed, and why")}
    return Tool("update_plan", note, form(boxes, ["plan"]), plan.update)
