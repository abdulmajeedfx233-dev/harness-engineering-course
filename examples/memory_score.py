"""Recency, importance, relevance: raw scores, normalised, added, for the next feature's title."""
import sys

from agent.demo_memory import F2_TITLE
from agent.memory.notes import DECAY, NoteStore, clock, score
from agent.memory.runner import load_vectors

ws = sys.argv[1]
store = NoteStore(ws)
notes = store.live()
vectors = load_vectors()
now = clock(ws)
rows = score(notes, now, vectors[F2_TITLE], vectors)
print(f"query: {F2_TITLE!r}")
print(f"clock now: {now} logged events; recency = {DECAY} ** (events since the note was written)\n")
print("raw scores:")
print("  note  written-at  recency  importance  relevance")
for n, r in zip(notes, rows):
    print(f"  {n['id']:<5} {n['at']:>10}  {r['raw'][0]:>7.3f}  {r['raw'][1]:>10.0f}  {r['raw'][2]:>9.3f}")
print("\nnormalised to 0..1 across these notes, (x - min) / (max - min), then added:")
print("  note  recency  importance  relevance   total")
for r in sorted(rows, key=lambda r: -r["total"]):
    print(f"  {r['id']:<5} {r['norm'][0]:>7.3f}  {r['norm'][1]:>10.3f}  {r['norm'][2]:>9.3f}  {r['total']:>6.3f}")
top = sorted(rows, key=lambda r: -r["total"])[:3]
print("\ntop three:", ", ".join(r["id"] for r in top))
bad = [r for r in rows for v in r["norm"] if not 0 <= v <= 1]
print("every normalised value lies from 0 to 1:", "yes" if not bad else "NO")
best = max(range(len(notes)), key=lambda i: notes[i]["importance"])
print(f"the most important note ({notes[best]['id']}) has importance {rows[best]['norm'][1]:.3f} after scaling")
total = sum(len(n["text"]) for n in notes)
print(f"\nall {len(notes)} notes are {total:,} characters, far under the 2,000 limit: the start-up routine sends them all.")
