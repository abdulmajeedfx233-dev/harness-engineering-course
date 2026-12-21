"""A definition of done that survives: the feature list, the progress diary, the start-up brief."""
import ast
import json
import os
import subprocess
import sys
import time

FEATURES = "features.json"
PROGRESS = "PROGRESS.md"
PROTECTED = (FEATURES, PROGRESS, ".agent/")        # the edit tools refuse these

DEFAULT_FEATURES = [
    {"id": "F1", "title": "Every function in shop/ has help text", "check": "help-text", "status": "failing"},
    {"id": "F2", "title": "A partial refund rounds to the nearest cent",
     "check": "tests/shop/test_refunds.py::test_partial_refund_rounds_to_nearest_cent", "status": "failing"},
    {"id": "F3", "title": "Refunding more than was bought is refused",
     "check": "tests/shop/test_refunds.py::test_cannot_refund_more_than_bought", "status": "failing"},
    {"id": "F4", "title": "A half cent rounds up",
     "check": "tests/shop/test_pricing.py::test_half_cent_rounds_up", "status": "failing"},
    {"id": "F5", "title": "An empty cart costs nothing",
     "check": "tests/shop/test_cart.py::test_empty_cart_costs_nothing", "status": "failing"},
    {"id": "F6", "title": "An unknown product gives a clear error",
     "check": "tests/shop/test_catalog.py::test_unknown_product_is_a_clear_error", "status": "failing"},
]


def path_of(ws, name=FEATURES):
    return os.path.join(ws, name)


def load(ws):
    with open(path_of(ws), encoding="utf-8") as f:
        return json.load(f)


def save(ws, features):
    with open(path_of(ws), "w", encoding="utf-8", newline="\n") as f:
        json.dump(features, f, indent=2)
        f.write("\n")


def only_status_changed(old, new):
    """The guard: a list of problems (empty if only status fields differ)."""
    problems = []
    if len(new) != len(old):
        problems.append(f"{len(old)} items expected, found {len(new)}")
    for a, b in zip(old, new):
        for key in sorted(set(a) | set(b)):
            if key != "status" and a.get(key) != b.get(key):
                problems.append(f"{a['id']}: only status may change, but {key} did")
    return problems


def claims_not_backed(ws, old, new):
    """Problems for each item that now says passing although its own check fails (a status written without the check)."""
    problems = []
    for a, b in zip(old, new):
        if a["status"] != "passing" and b["status"] == "passing":
            passed, detail = run_check(ws, b)
            if not passed:
                problems.append(f"{b['id']}: says passing, but its check fails ({detail})")
    return problems


def help_text_missing(ws):
    """Functions in the workspace's shop/ folder that have no help text (a docstring)."""
    missing = []
    folder = os.path.join(ws, "shop")
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py"):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                for node in ast.walk(ast.parse(f.read())):
                    if isinstance(node, ast.FunctionDef) and ast.get_docstring(node) is None:
                        missing.append(f"shop/{name}:{node.name}")
    return missing


def run_check(ws, feature):
    """(passed, detail): the item's own check. 'help-text' reads the code; others run one pytest test."""
    check = feature["check"]
    if check == "help-text":
        missing = help_text_missing(ws)
        return (not missing), (f"{len(missing)} functions have no help text" if missing else "every function has help text")
    done = subprocess.run([sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", check],
                          cwd=ws, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = done.stdout.strip().splitlines()
    last = lines[-1].split(" in ")[0] if lines else "no output"
    if done.returncode in (4, 5):                      # pytest: no such file or test
        last = "that test does not exist yet"
    return done.returncode == 0, last


def mark(ws, fid):
    """The ONLY writer of status: run the item's check, write what it says. Returns (status, detail)."""
    features = load(ws)
    for feature in features:
        if feature["id"] == fid:
            passed, detail = run_check(ws, feature)
            new = [dict(f) for f in features]
            for item in new:
                if item["id"] == fid:
                    item["status"] = "passing" if passed else "failing"
            assert not only_status_changed(features, new)
            if new != features:
                save(ws, new)
            return ("passing" if passed else "failing"), detail
    raise ValueError(f"there is no feature {fid}. Features: " + ", ".join(f["id"] for f in features))


def next_feature(ws):
    """The first item in list order that is not passing (the list is in priority order), or None."""
    for feature in load(ws):
        if feature["status"] != "passing":
            return feature
    return None


def rows(ws):
    return [f"{f['id']}  {f['status']:<8} {f['title']}" for f in load(ws)]


def progress_entry(session, task, steps, commits, changed, tests, nxt):
    changed_text = ", ".join(changed) if changed else "none"
    commit_text = ", ".join(commits) if commits else "none"
    nxt_text = f"{nxt['id']} {nxt['title']}" if nxt else "nothing: every feature passes"
    return (f"## {time.strftime('%Y-%m-%d')} {session}: {task}\n"
            f"- steps: {steps}\n- commits: {commit_text}\n- features changed: {changed_text}\n"
            f"- tests now: {tests}\n- next: {nxt_text}\n")


def append_progress(ws, entry):
    with open(path_of(ws, PROGRESS), "a", encoding="utf-8", newline="\n") as f:
        f.write("\n" + entry)


def diary_entries(ws, n=2):
    path = path_of(ws, PROGRESS)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        parts = f.read().split("\n## ")[1:]
    return ["### " + p.strip() for p in parts[-n:]]


def setup(ws, print_fn=print):
    """Once per workspace (agent init): write the list, run every check, write the diary."""
    features = [dict(f) for f in DEFAULT_FEATURES]
    for feature in features:
        passed, detail = run_check(ws, feature)
        feature["status"] = "passing" if passed else "failing"
        print_fn(f"{feature['id']}  {feature['status']:<8} {feature['title']}  ({detail})")
    save(ws, features)
    with open(path_of(ws, PROGRESS), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Progress diary\n\nOne entry per session, written by the harness from the log.\n")
    return features


class Brief:
    def __init__(self, sections):
        self.sections = sections                    # [(title, text)] in order
        self.text = "\n\n".join(f"# {title}\n{text}" for title, text in sections)
        self.size = len(self.text)


def startup_brief(ws, parts, branch="agent/work"):
    """The start-up routine: where am I, the last commits, the diary, the features, the tests now,
    then the notes and the skills index. `parts` says which memories are on."""
    from agent.memory import checkpoint
    sections = []
    if "git" in parts and checkpoint.own_repo(ws):
        sections.append(("Where we are", f"branch: {branch}"))
        sections.append(("Last commits", "\n".join(checkpoint.last_commits(ws, 3))))
    if "features" in parts:
        entries = diary_entries(ws, 2)
        sections.append(("Diary (last two entries)", "\n".join(entries) if entries else "no entries yet"))
        nxt = next_feature(ws)
        sections.append(("Features", "\n".join(rows(ws)) + "\nnext: "
                         + (f"{nxt['id']} {nxt['title']}" if nxt else "none")))
        summary, _ = checkpoint.test_state(ws)
        sections.append(("Tests now", summary))
    if "notes" in parts:
        from agent.memory.notes import NoteStore
        text = NoteStore(ws).render()
        sections.append(("Notes", text or "no notes yet"))
    if "skills" in parts:
        from agent.memory.skills import index_text, load_all
        from agent.cli import PROJECT
        sections.append(("Skills (ask for one with load_skill)", index_text(load_all(os.path.join(PROJECT, "agent", "skills")))))
    return Brief(sections)
