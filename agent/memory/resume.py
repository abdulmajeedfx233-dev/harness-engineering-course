"""Carry on safely after a stop: replay the log, restore what the tools knew, settle what was in doubt."""
import os

from agent.memory.session import SessionLog, read_events, replay


class Resume:
    """What the loop needs to carry on: the history, the steps done, and the open calls with how to treat each."""

    def __init__(self, messages, steps, open_calls, ask_text=""):
        self.messages = messages
        self.steps = steps
        self.open_calls = open_calls      # [(call, "run" | "already_done" | "ask")]
        self.ask_text = ask_text


def settle(call, started, tool, workspace=None):
    """How to treat one call that has no result in the log:
    "replay" (it has one: use it), "run" (never started, or started but its effect is not there),
    "rerun" (in doubt but safe to repeat), "already_done" (in doubt, and its effect is there) or "ask" (a person decides)."""
    if not started:
        return "run"
    if tool is None:
        return "ask"
    if tool.idempotent:
        return "rerun"
    if tool.already_done:
        try:
            return "already_done" if tool.already_done(call["args"]) else "run"
        except Exception:
            return "ask"
    return "ask"


def explain(call, how, started, step):
    """One printed line for each open call."""
    args = call["args"]
    where = args.get("path") or args.get("command") or (str(next(iter(args.values()))) if args else "")
    name = f"{call['name']} {where}".strip()
    if not started:
        return f"step {step}'s call never started ({name}): running it"
    if how == "rerun":
        return f"step {step} {name} was in doubt; it is safe to run twice: running it again"
    if how == "already_done":
        return f"step {step} {name} in doubt; not safe to run twice; checked {where}: already applied; not run again"
    if how == "run":
        return f"step {step} {name} in doubt; not safe to run twice; checked {where}: not applied; running it"
    return f"step {step} {name} in doubt; there is no check for it: stop and ask a person"


def prepare(workspace, session_path, registry):
    """Replay the log, restore the editor's seen list, settle the open calls.
    Returns (replayed, Resume, lines to print, torn)."""
    events, torn = read_events(session_path)
    rep = replay(events)
    editor = getattr(registry, "editor", None)
    if editor:
        for path, digest in rep.seen.items():
            editor.restore_seen(path, digest)
    open_calls, lines, reruns = [], [], 0
    ask_text = ""
    for call, started in rep.open_calls:
        how = settle(call, started, registry.tools.get(call["name"]), workspace)
        reruns += how == "rerun"
        lines.append(explain(call, how, started, rep.steps))
        open_calls.append((call, how))
        if how == "ask":
            ask_text = lines[-1]
    head = (f"replayed {len(rep.replies)} replies, {len(rep.results)} tool results and the editor's seen list "
            f"({len(rep.seen)} files) from the log; tools re-run: {reruns}")
    return rep, Resume(rep.conv, rep.steps, open_calls, ask_text), [head] + lines, torn
