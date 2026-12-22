"""Why a run ends, and the report a person reads afterwards."""
import os
from collections import namedtuple

from agent.tools.precise import box, form
from agent.tools.registry import Tool

Say = namedtuple("Say", "text")             # a harness message: add it, then carry on
Stop = namedtuple("Stop", "reason text")    # end the run now, for this reason

# reason -> (what it means, what a person should do next). None: the question itself.
REASONS = {
    "done": ("the check passed", "Read the changes, then keep them."),
    "out_of_budget": ("a meter reached its limit",
                      "If `tried` shows progress, run it again with more. "
                      "It carries on from the save point."),
    "no_progress": ("steps went by with nothing new",
                    "More steps will not help. Give it something new: a hint, a file, "
                    "a different way."),
    "not_verified": ("it said done, and the check said no",
                     "Read the failing line. Fix it yourself, or tell the agent "
                     "what it is missing."),
    "check_broken": ("the check cannot judge the work",
                     "Repair or replace the check first. Then run it again."),
    "needs_person": ("only a person can decide", None),
    "cut_off": ("a reply hit its length cap",
                "Raise the cap or lower the effort setting, then run again."),
    "window_full": ("the request no longer fits the window",
                    "Start a new session from the save point."),
    "error": ("the model or a tool failed", "Read the error above and fix its cause."),
    "unexpected": ("the model stopped for a reason we did not plan for",
                   "Read the last reply by hand."),
    "step_limit": ("the last wall: the step cap",
                   "Run it again with more steps, if `tried` shows progress."),
}

FIELDS = ("why it ended", "asked", "last check", "changed",
          "tried", "spent", "it says", "next")
StopReport = namedtuple("StopReport",
                        "why asked last_check changed tried spent it_says next")


def render(report):
    """Eight lines, one per field, each starting with the question it answers."""
    return "\n".join(f"{label:<14}{value}" for label, value in zip(FIELDS, report))


def save(ws, session, text):
    """Write the report next to the session log: .agent/reports/<session>.txt"""
    folder = os.path.join(ws, ".agent", "reports")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, session + ".txt")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + "\n")
    return path


ASK = ("Ask a person one question and end the run. Use it only when no check can judge "
       "the work, or two answers would both pass, or you are out of tries. Say what "
       "you found, what the choice is, and what you would do.")


def ask_person_tool():
    """The way out for a question only a person can answer."""
    boxes = {"question": box("What you found, the choice, and what you would do")}
    return Tool("ask_person", ASK, form(boxes, ["question"]),
                lambda question: "question passed on")
