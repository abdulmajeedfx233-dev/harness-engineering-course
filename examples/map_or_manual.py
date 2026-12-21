"""A map, not a manual: the size of our notes, the pasted-in manual, and two checks."""
import os

from agent.cli import PROJECT, copy_project, read_prompt
from agent.context.checks import notes_check, stale_copies
from examples._run4 import run_job
import tempfile

system, notes = read_prompt("system.md"), read_prompt("shop_notes.md")
print(f"system.md          {len(system):5,} characters")
print(f"the shop's notes   {len(notes):5,} characters")
print(f"together           {len(system) + len(notes):5,} characters, sent first on every request")

work = copy_project(tempfile.mkdtemp())
pasted = {}
for folder in ("shop", "tests/shop"):
    for name in sorted(os.listdir(os.path.join(work, folder))):
        if name.endswith(".py"):
            with open(os.path.join(work, folder, name), encoding="utf-8") as f:
                pasted[folder + "/" + name] = f.read()
shop = sum(len(t) for p, t in pasted.items() if p.startswith("shop/"))
tests = sum(len(t) for p, t in pasted.items() if p.startswith("tests/"))
print(f"\nthe manual way: paste every file in: shop/ {shop:,} + tests {tests:,} = {shop + tests:,} more characters on every request")

run_job(workspace=work, max_steps=4)         # four steps: the first edit (cart.py) has happened
print("after step 4 (the first edit, in shop/cart.py), pasted copies that no longer match the disk:")
print("  " + ", ".join(stale_copies(pasted, work)))

print("\nnotes check on our notes:", notes_check(notes, work) or "every path exists")
bad = notes.replace("`tests/shop/`", "`test/shop/`")
print("notes check on a copy with test/ in place of tests/ (hand-written bad copy):")
print("  missing:", ", ".join(notes_check(bad, work)))
