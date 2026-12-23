"""A brief is everything a worker will ever know: two lines from the lead, two from us."""
from collections import namedtuple

from agent.tools.precise import box
from agent.workflows.structured import Shape

Brief = namedtuple("Brief", "goal files decided", defaults=("",))
REPORT = Shape({"places": box("one text per place: path:line verdict, why", "array"),
                "not_done": box("what you could not do, and why", "array")})
FILES = "FILES (these and no others, except what they use): "


def brief_text(brief, steps):
    """GOAL and FILES come from the lead. ANSWER and LIMITS are added every time."""
    lines = ["GOAL: " + brief.goal]
    if brief.files:
        lines.append(FILES + ", ".join(brief.files))
    if brief.decided:
        lines.append("DECIDED: " + brief.decided)
    lines.append("ANSWER: " + REPORT.describe())
    lines.append(f"LIMITS: at most {steps} steps. Change nothing.")
    return "\n".join(lines)


def problems_with(brief):
    """What is wrong with a brief a lead wants to send: nothing, or one sentence."""
    if not str(brief.goal).strip():
        return "a brief needs a goal: one sentence about what to find out"
    if not brief.files:
        return "a brief needs FILES: name the files to read, or the helper must search"
    return ""


def pack(rows, room):
    """rows: (name, size). Groups of whole files that each fit in `room` characters."""
    groups, now, used = [], [], 0
    for name, size in rows:
        if now and used + size > room:     # this file would not fit: start a new group
            groups.append(now)
            now, used = [], 0
        now.append(name)
        used += size
    return groups + ([now] if now else [])
