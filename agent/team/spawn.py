"""spawn_agent: a tool whose handler runs another agent loop, in a fresh window."""
import threading
from collections import namedtuple

from agent.context.window import Window
from agent.control.control import Control, pairs
from agent.control.loopguard import Guard
from agent.control.policy import Limits
from agent.loop import run_agent
from agent.team.brief import REPORT, Brief, brief_text, problems_with
from agent.team.share import Slice
from agent.tools.precise import box, form, precise_tools
from agent.tools.registry import Registry, Tool
from agent.workflows.parallel import run_all

Report = namedtuple("Report", "brief stop why places not_done opened steps sizes")
ROLE = ("You are a reader. You get one brief and nothing else. Read what it names, and what "
        "those lines use. Change nothing. Report in the form the brief gives.")
SPAWN = ("Give one job to a helper that starts with an empty window. It knows only what you "
         "write here. It cannot see this conversation. You get back its short report, not "
         "what it read.")


class Team:
    """What a lead may start: which tools, how deep, how many, how long, on which meter."""

    def __init__(self, root, model_for, meter, tools=("view_file", "search_text"),
                 deepest=1, most=12, steps=10, window=12_000, at_once=4):
        self.root, self.model_for, self.meter, self.tools = root, model_for, meter, tools
        self.deepest, self.most, self.steps = deepest, most, steps
        self.window, self.at_once = window, at_once
        self.reports, self.rounds = [], []     # every worker so far; each hire_all call
        self.note = threading.Lock()

    def registry(self, depth):
        """The tools on the list, and spawn_agent only while depth allows it."""
        every = precise_tools(self.root)
        mine = Registry(every.max_chars)
        for name in self.tools:
            mine.add(every.tools[name])
        if depth < self.deepest:
            mine.add(spawn_tool(self, depth))
        return mine

    def hire(self, brief, depth=1, registry=None, record=True):
        """One worker: fresh window, short tool list, a slice of the meter, one report back."""
        window = Window(ROLE, self.window)                    # a clean desk
        share = Slice(self.meter, Limits(steps=self.steps))   # arc 6: the shared meter
        try:
            run = run_agent(brief_text(brief, self.steps), self.model_for(brief),
                            registry or self.registry(depth), window=window,
                            max_steps=self.steps, control=Control(share, Guard([]), say=quiet))
        finally:
            share.give_back()                    # a worker that dies keeps nothing
        report = self.report(brief, run, window)
        if record:
            self.enlist([report])
        return report

    def report(self, brief, run, window):
        """What came back, as plain facts. A run that did not finish has no places."""
        data, problems = None, [run.text]
        if run.stop == "done":
            data, problems = REPORT.problems(run.text)
        data = data if not problems else {"places": [], "not_done": []}
        opened = [(call["args"]["path"], result["content"].split("\n")[0])
                  for call, result in pairs(run.conv)
                  if call["name"] == "view_file" and not result["is_error"]]
        return Report(brief, run.stop, "; ".join(problems), data["places"], data["not_done"],
                      opened, run.steps, window.sizes())

    def enlist(self, reports):
        with self.note:
            self.reports += reports

    def check_room(self, count):
        """Refuse before spending, never after: no call is made for a refused team."""
        if len(self.reports) + count > self.most:
            raise ValueError(f"{count} more helpers would pass the limit of {self.most} "
                             f"({len(self.reports)} already started). Nothing was started.")

    def hire_all(self, briefs):
        """All briefs at the same time, at most `at_once`. Order kept; a crash is a gap."""
        self.check_room(len(briefs))
        done = run_all([lambda b=b: self.hire(b, record=False) for b in briefs],
                       workers=self.at_once)
        back = [d.value if d.ok else crashed(b, d.value) for b, d in zip(briefs, done)]
        self.enlist(back)
        self.rounds.append(back)
        return done


def crashed(brief, why):
    """A worker that broke before it could report. Counted, never read as 'nothing found'."""
    return Report(brief, "crashed", why, [], [], [], 0, [])


def quiet(text):
    """Workers do not talk to the terminal."""


def sent(report):
    """Characters a worker sent. The request that did not fit never left."""
    sizes = report.sizes[:-1] if report.stop == "window_full" else report.sizes
    return sum(sizes)


def short(report):
    """What the lead is told: one line about the run, then each place and each gap."""
    head = f"{report.stop} after {report.steps} steps, {len(report.opened)} views"
    head += f": {report.why}" if report.why else ""
    return "\n".join([head] + report.places + ["not done: " + n for n in report.not_done])


def spawn_tool(team, depth):
    """spawn_agent: one brief in, one short report out."""
    def spawn_agent(goal, files):
        brief = Brief(goal, files)
        if problems_with(brief):
            raise ValueError(problems_with(brief))
        team.check_room(1)
        return short(team.hire(brief, depth + 1))
    return Tool("spawn_agent", SPAWN, form({"goal": box("What to find out, in one sentence"),
                "files": box("Every file it should read", "array")}, ["goal", "files"]),
                spawn_agent)


def spawn_many_tool(team, depth=0):
    """Many briefs in one call: the Level 2 loop runs separate calls one after another."""
    def spawn_agents(briefs):
        made = [Brief(b.get("goal", ""), b.get("files", []), b.get("decided", ""))
                for b in briefs]
        for number, brief in enumerate(made, 1):      # validate checks only the top level
            if problems_with(brief):
                raise ValueError(f"brief {number}: {problems_with(brief)}. "
                                 "Nothing was started.")
        first = len(team.reports) + 1
        done = team.hire_all(made)
        return "\n\n".join(f"worker {n}: " + (short(d.value) if d.ok else d.value)
                           for n, d in enumerate(done, first))
    many = SPAWN + " Give all jobs that can run at the same time in one call."
    return Tool("spawn_agents", many, form({"briefs": box("One goal and one list of files "
                "for each helper", "array")}, ["briefs"]), spawn_agents)
