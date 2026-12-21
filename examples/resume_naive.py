"""The mistake: rebuild the conversation from the log, run the open call, forget what the editor had seen."""
import os
import shutil
import sys
import tempfile

from agent.cli import SCRIPTS
from agent.memory.session import read_events, replay
from agent.tools.precise import precise_tools

ws = sys.argv[1]
temp = os.path.join(tempfile.mkdtemp(), "copy")
shutil.copytree(ws, temp, ignore=shutil.ignore_patterns(".git"))         # the real workspace is never touched
session = sorted(os.listdir(os.path.join(temp, ".agent", "sessions")))[0][:-6]
rep = replay(read_events(os.path.join(temp, ".agent", "sessions", session + ".jsonl"))[0])
print(f"rebuilt {len(rep.conv)} messages from the log; open call: {rep.open_calls[0][0]['name']} {rep.open_calls[0][0]['args']['path']}")
registry = precise_tools(temp)                  # a new process: a new editor with an empty seen list
call, _ = rep.open_calls[0]
print("running the open call ...")
print(registry.dispatch(call, lambda c: True)["content"])
print(f"\nwhat the log knew and the new editor did not: {len(rep.seen)} files seen: {', '.join(sorted(rep.seen))}")
