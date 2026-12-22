"""Level 6, "off means off": what every Level 2 to 5 script does, saved from tag video-05.

`python -m tests.agent.off_reference` (or the same file by path) writes one JSON file per run into
tests/agent/reference_v05/. The files were made from the clean video-05 code, before Level 6 touched
anything. test_level6_off.py makes the same runs again and compares every part:
  - the messages sent to the model, step by step,
  - the tool definitions sent with each request,
  - the log events (without their times),
  - every printed line (and every question a person was asked).
Times, temporary folders, short git hashes and dates are masked: they differ on every run.
"""
import json
import os
import re
import shutil
import sys
import tempfile

from agent import cli
from agent.memory import runner
from agent.providers.scripted import ScriptedToolModel

HERE = os.path.dirname(os.path.abspath(__file__))
REFERENCE_DIR = os.path.join(HERE, "reference_v05")

TASK = "Work on the next failing feature."
# (label, script, extra flags). Level 2 and 3 plain, Level 4 with the window, Level 5 with every memory part.
RUNS = [("l2-refund", "refund", []),
        ("l2-docstring", "docstring", []),
        ("l3-refund-edit", "refund-edit", []),
        ("l3-docstring-edit", "docstring-edit", []),
        ("l3-help-everywhere", "help-everywhere", []),
        ("l4-help-everywhere", "help-everywhere", ["--window"]),
        ("l4-what-were-we-doing", "what-were-we-doing", ["--window"])]
for _script in ("help-one", "help-everywhere-features", "bad-edit", "flip-status", "why-refund",
                "empty-cart-test", "read-and-note", "follow-stale-note", "what-were-we-doing-v5",
                "stuck-on-refund"):
    RUNS.append(("l5-" + _script, _script, ["--memory", "all", "--session", "s1"]))


class Recorder(ScriptedToolModel):
    """The stand-in model, plus a copy of everything the loop sent it."""
    made = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.definitions = []
        Recorder.made.append(self)

    def complete(self, messages, tools):
        self.definitions.append(json.loads(json.dumps(tools)))
        return super().complete(messages, tools)


def mask(text, ws):
    """Take out what changes on every run: folders, short git hashes, dates, durations."""
    for folder, name in ((ws, "<ws>"), (cli.PROJECT, "<project>")):
        text = text.replace(folder, name).replace(folder.replace("\\", "/"), name)
    text = re.sub(r"(?<![0-9A-Za-z])[0-9a-f]{7}(?![0-9A-Za-z])", "<hash>", text)
    text = re.sub(r"\d{4}-\d{2}-\d{2}", "<date>", text)
    return re.sub(r"\bin \d+(\.\d+)?s\b", "in <t>s", text)


def masked(value, ws):
    """The same value with every string masked (a git hash sits after a newline, so mask strings, not JSON text)."""
    if isinstance(value, str):
        return mask(value, ws)
    if isinstance(value, list):
        return [masked(item, ws) for item in value]
    if isinstance(value, dict):
        return {key: masked(item, ws) for key, item in value.items()}
    return value


_template = {}


def memory_template():
    """One initialised workspace (features.json, diary, repository) to copy for every Level 5 run."""
    if "path" not in _template:
        folder = tempfile.mkdtemp(prefix="offref-")
        path = os.path.join(folder, "template")
        cli.main(["init", "--workspace", path], print_fn=lambda line: None)
        _template["path"] = path
        _template["folder"] = folder
    return _template["path"]


def drop_template():
    folder = _template.pop("folder", None)
    _template.pop("path", None)
    if folder:
        shutil.rmtree(folder, onerror=lambda func, path, _: (os.chmod(path, 0o700), func(path)))


def read_log(ws, session):
    path = os.path.join(ws, ".agent", "sessions", session + ".jsonl")
    if not os.path.exists(path):
        return []
    events = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                event = json.loads(line)
                event.pop("time", None)
                events.append(event)
    return events


def one_run(label, script, flags, folder):
    """Run one script through the real command line and collect everything that came out."""
    ws = os.path.join(folder, label)
    if "--memory" in flags:
        shutil.copytree(memory_template(), ws)
    printed, asked = [], []

    def answer(prompt=""):
        asked.append(prompt)
        return "y"

    Recorder.made = []
    real = (cli.ScriptedToolModel, runner.ScriptedToolModel)
    cli.ScriptedToolModel = runner.ScriptedToolModel = Recorder
    try:
        code = cli.main(["run", TASK, "--script", script, *flags, "--workspace", ws],
                        input_fn=answer, print_fn=printed.append)
    finally:
        cli.ScriptedToolModel, runner.ScriptedToolModel = real
    model = Recorder.made[0]
    session = flags[flags.index("--session") + 1] if "--session" in flags else "s1"
    record = {"label": label, "script": script, "flags": flags, "exit_code": code,
              "printed": printed, "asked": asked, "requests": model.calls,
              "definitions": model.definitions, "log": read_log(ws, session)}
    return masked(record, ws)


def save_reference(folder):
    os.makedirs(REFERENCE_DIR, exist_ok=True)
    for label, script, flags in RUNS:
        record = one_run(label, script, flags, folder)
        with open(os.path.join(REFERENCE_DIR, label + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(record, f, indent=0, sort_keys=True)
        print(f"saved {label}: {len(record['requests'])} requests, {len(record['log'])} log events, {len(record['printed'])} printed lines")


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
    work = tempfile.mkdtemp(prefix="offref-runs-")
    try:
        save_reference(work)
    finally:
        drop_template()
        shutil.rmtree(work, onerror=lambda func, path, _: (os.chmod(path, 0o700), func(path)))
