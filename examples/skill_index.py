"""Skills: the index is paid every step, a body only when it is loaded. And how a task finds its skill."""
import os

from agent.cli import PROJECT
from agent.demo_memory import TASK_FOR_SKILL, VAGUE_DESCRIPTION
from agent.memory.runner import load_vectors
from agent.memory.skills import index_text, load_all, rank

skills = load_all(os.path.join(PROJECT, "agent", "skills"))
index = index_text(skills)
bodies = sum(len(s["body"]) for s in skills.values())
print(f"{len(skills)} skills: " + ", ".join(skills))
print(f"the index (names and descriptions, in every request): {len(index):,} characters")
for s in skills.values():
    print(f"  body of {s['name']}: {len(s['body']):,} characters")
print(f"all three bodies together: {bodies:,} characters")
print(f"loading none costs {len(index):,} a step; putting every body in every request would cost {len(index) + bodies:,} a step")
requests = 10
print(f"over {requests} requests: index only {len(index) * requests:,}; with every body {(len(index) + bodies) * requests:,}; saved {bodies * requests:,}")
vectors = load_vectors()
print(f"\nwhich skill fits the task: {TASK_FOR_SKILL!r}")
mixed = dict(skills)
mixed["vague"] = {"name": "vague", "description": VAGUE_DESCRIPTION}
for score, name in rank(vectors[TASK_FOR_SKILL], mixed, vectors):
    print(f"  {score:.3f}  {name}")
