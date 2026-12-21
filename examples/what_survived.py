"""After yesterday's job, what is on disk and what is not?"""
import ast
import json
import os
import sys

from agent.cli import PROJECT

ws = sys.argv[1]


def without_help(folder):
    count = total = 0
    for name in sorted(os.listdir(os.path.join(folder, "shop"))):
        if name.endswith(".py"):
            with open(os.path.join(folder, "shop", name), encoding="utf-8") as f:
                for node in ast.walk(ast.parse(f.read())):
                    if isinstance(node, ast.FunctionDef):
                        total += 1
                        count += ast.get_docstring(node) is None
    return count, total


def changed(folder):
    files = []
    for name in sorted(os.listdir(os.path.join(PROJECT, "shop"))):
        if name.endswith(".py"):
            with open(os.path.join(PROJECT, "shop", name), "rb") as a, open(os.path.join(folder, "shop", name), "rb") as b:
                if a.read() != b.read():
                    files.append("shop/" + name)
    return files


now, total = without_help(ws)
before, _ = without_help(PROJECT)
print(f"functions in shop/ without help text: {now} of {total} here; the untouched shop has {before} of {total}")
files = changed(ws)
print(f"files that differ from the original shop: {len(files)} ({', '.join(files)})")
print("\nwhat no file says:")
kinds = set()
with open(os.path.join(ws, "runs", "agent.jsonl"), encoding="utf-8") as f:
    for line in f:
        kinds.add(json.loads(line)["kind"])
print("  the kinds of line in the log:", ", ".join(sorted(kinds)))
print("  which step the job reached: not written down (no line marks a finish)")
print("  what was left to do: not written down")
print("  what was learned (for example that replace_text needs the exact line): not written down")
extra = sorted(n for n in os.listdir(ws) if n not in ("shop", "tests", "runs", "AGENTS.md", "pyproject.toml"))
print("  other files for this job:", ", ".join(extra) if extra else "none")
