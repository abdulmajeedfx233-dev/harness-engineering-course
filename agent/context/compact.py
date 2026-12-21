"""Compaction: fold the older part of the history into one handover note."""
import re

# Hand-written. This is the prompt we would give a REAL model to write the note.
# It is never sent anywhere in this course: our note is written by code.
COMPACT_PROMPT = """You are writing a handover note for the next worker on this job.
Keep word for word: the task, the last error message, the name of every failing test.
List: what is done, which files were changed, which files were looked at, what comes next.
Do not guess. Leave out anything you cannot find in the history above."""

NOTE_HEAD = "[Notes so far, written by the harness]"


def last_result(messages, tool):
    """The text of the newest result from one tool, matched through the calls' ids."""
    ids = {c["id"] for m in messages for c in m.get("tool_calls", []) if c["name"] == tool}
    found = ""
    for m in messages:
        if m["role"] == "tool" and m["tool_call_id"] in ids:
            found = m["content"]
    return found


def tail_start(messages, keep_tail):
    """Where the kept tail begins: a model reply, so no result is left without its call."""
    start = max(1, len(messages) - keep_tail)
    while start > 1 and messages[start]["role"] != "assistant":
        start -= 1
    return start


def calls_in(messages, tool):
    return [c["args"] for m in messages for c in m.get("tool_calls", []) if c["name"] == tool]


def split_goal(first_message):
    """The goal, and the earlier note if this history was compacted before."""
    goal, _, earlier = first_message["content"].partition("\n\n" + NOTE_HEAD)
    return goal, earlier


def compact(messages, keep_tail, last_test=None):
    """Return a new history: the task with a handover note, then the newest messages.
    The goal (the first message) is kept word for word at the start."""
    start = tail_start(messages, keep_tail)
    old, tail = messages[:start], messages[start:]
    goal, earlier = split_goal(messages[0])
    edits = calls_in(old, "replace_text")
    viewed = {a["path"] for a in calls_in(old, "view_file")}
    changed = {a["path"] for a in edits}
    count = len(edits)
    if earlier:                                  # a second compaction: carry the first note's facts
        count += int(re.search(r"Edits made: (\d+)", earlier).group(1))
        changed |= set(re.findall(r"shop/\w+\.py", earlier.split("Files viewed")[0]))
        viewed |= set(re.findall(r"shop/\w+\.py", earlier.split("Files viewed")[1].split("Last test run")[0]))
    tests = last_test if last_test is not None else last_result(messages, "run_tests")
    if not tests and earlier:
        tests = earlier.split("Last test run:\n")[-1]
    note = [NOTE_HEAD,
            f"Edits made: {count}" + (" (" + ", ".join(sorted(changed)) + ")" if changed else ""),
            "Files viewed: " + (", ".join(sorted(viewed)) or "none"),
            "Last test run:", tests or "none yet"]
    first = {"role": "user", "content": goal + "\n\n" + "\n".join(note)}
    return [first] + tail


def careless_compact(messages, keep_tail):
    """The tempting version: keep only the first line of each tool result. It loses things."""
    start = tail_start(messages, keep_tail)
    old, tail = messages[:start], messages[start:]
    lines = [m["content"].splitlines()[0] for m in old if m["role"] == "tool" and m["content"]]
    first = {"role": "user", "content": split_goal(messages[0])[0] + "\n\n" + NOTE_HEAD + "\n" + "\n".join(lines)}
    return [first] + tail
