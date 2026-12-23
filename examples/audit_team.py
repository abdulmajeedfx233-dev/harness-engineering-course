"""The audit one agent could not finish, given to a team. --check adds the merge table."""
import sys

from agent.context.window import Window
from agent.control.control import Control
from agent.control.loopguard import Guard
from agent.control.policy import Limits
from agent.demo_team import lead_model, worker
from agent.loop import run_agent
from agent.team.merge import check, line_text
from agent.team.share import Slice
from agent.team.spawn import Team, sent, short, spawn_many_tool
from agent.tools.precise import form
from agent.tools.registry import Registry, Tool
from agent.workflows.shared import SharedMeter
from examples._frozen import frozen, python_files, read
from examples.answer_key import places

JOB = "audit every Python file in this repository for rounding"
LEAD = ("You are the lead. Do not read files yourself. Give each job to a helper, check what "
        "comes back, and send a new helper where one failed.")


def audit(root, limit=150_000, at_once=4, model_for=worker, lead=None):
    """Run it all. Returns team, lead run, lead window, meter, places plain code found."""
    files, found = python_files(root), places(root)
    rows = {}
    for path, number, _ in found:
        rows.setdefault(path, []).append(str(number))

    def find_rounding():
        top = f"{len(files)} files read by plain code, {len(found)} places in {len(rows)}"
        top += " files"
        size = {p: len(read(root, p)) for p in rows}
        return top + "".join(f"\n{p} {size[p]} {' '.join(v)}" for p, v in rows.items())

    meter = SharedMeter(Limits(tokens=limit))
    team = Team(root, model_for, meter, most=16, at_once=at_once)
    tools = Registry(10_000)
    said = "Plain code reads every Python file and lists each place that rounds."
    tools.add(Tool("find_rounding", said, form({}, []), find_rounding))
    tools.add(spawn_many_tool(team))
    window = Window(LEAD, 12_000)
    run = run_agent(JOB, lead or lead_model(), tools, window=window, max_steps=8,
                    control=Control(Slice(meter, Limits(steps=8)), Guard([]), say=print))
    return team, run, window, meter, found


def show_pass(number, reports):
    print(f"\nround {number}: {len(reports)} helpers")
    for r in reports:
        files = r.brief.files
        names = ", ".join(files) if len(files) < 3 else f"{len(files)} files"
        note = f"  <- {r.why}" if r.stop != "done" else ""
        print(f"  {r.stop:12} {r.steps} steps, {len(r.places):2} places, {names}{note}")


def merge_table(team, found, root):
    key = {f"{p}:{n}" for p, n, _ in found}
    print("\n| after | reported | confirmed | invented | missing | dead | never opened |")
    shown = []
    for number, reports in enumerate(team.rounds, 1):
        shown += reports
        c = check(shown, key)
        died = [r for r in shown if r.stop != "done"]
        lost = {m.split(":")[0] for m in c.missing}
        left = [r for r in died if lost & {f.split(":")[0] for f in r.brief.files}]
        print(f"| round {number} | {len(c.reported)} | {len(c.confirmed)} of {len(key)} | "
              f"{len(c.invented)} | {len(c.missing)} | "
              f"{len(died)} died, {len(left)} left open | {len(c.never_opened)} |")
    first = check(team.rounds[0], key)
    both = len(first.confirmed) + len(first.missing)
    print(f"\nsanity check after round 1: {len(first.confirmed)} + {len(first.missing)} "
          f"= {both}, and the key has {len(key)}")
    final = check(shown, key)
    for place in final.invented:
        print("invented:", place, "->", line_text(root, place, read))
    for line in first.dead:
        print("dead after round 1:", line)
    print("missing after round 1:", ", ".join(first.missing))
    print(f"never opened: {len(final.never_opened)} of the files on the short list")
    plain = len(python_files(root)) - len({p for p, _, _ in found})
    print(f"the other {plain} files were read by plain code only")


if __name__ == "__main__":
    root = frozen()
    team, run, window, meter, found = audit(root)
    if "--check" in sys.argv:
        merge_table(team, found, root)
    else:
        where = len({p for p, _, _ in found})
        print(f"repository: {len(python_files(root))} Python files; "
              f"plain code found {len(found)} places in {where} files")
        for number, reports in enumerate(team.rounds, 1):
            show_pass(number, reports)
        print(f"\nlead ended {run.stop}: {run.text}")
        print(f"helpers: {len(team.reports)}; model calls on the meter: {meter.calls}; "
              f"characters sent by helpers: {sum(sent(r) for r in team.reports):,}")
        sizes = window.sizes()
        print(f"lead's requests: {', '.join(f'{n:,}' for n in sizes)}; largest {max(sizes):,}")
        print(f"tokens spent {meter.budget.spent:,} of 150,000, held {meter.held}")
