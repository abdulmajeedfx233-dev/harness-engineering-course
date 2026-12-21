"""The notes, grouped by the session that wrote them."""
import sys

from agent.memory.notes import NOTES_MAX, NoteStore

store = NoteStore(sys.argv[1])
notes = store.live()
sessions = sorted({n["session"] for n in notes})
print(f"{len(notes)} notes from {len(sessions)} sessions:")
for session in sessions:
    print(f"session {session}:")
    for n in notes:
        if n["session"] == session:
            print(f"  {n['id']} [importance {n['importance']}, step {n['step']}] {n['text']}")
print(f"\ncharacters in all notes: {store.total_chars():,} of {NOTES_MAX:,}")
archived = store.archived()
print(f"archived: {len(archived)}")
