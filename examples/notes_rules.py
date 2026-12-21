"""The notes tool's four refusals, called by hand on a temporary folder."""
import tempfile

from agent.memory.notes import NOTE_MAX, NOTES_MAX, NoteStore

store = NoteStore(tempfile.mkdtemp())
print("a good note:      ", store.write("run_tests runs the whole shop suite in about a second.", 3, "demo", 1))
print("too long (300):   ", store.write("x" * 300, 5, "demo", 2))
print("a key:            ", store.write("The key is sk-live1234567890abcdef, use it for the API.", 5, "demo", 3))
print("a duplicate:      ", store.write("run_tests runs the whole shop suite in about a second.", 3, "demo", 4))
for i in range(NOTES_MAX // NOTE_MAX + 1):
    result = store.write(f"filler note number {i}: " + "words " * 40, 1, "demo", 5 + i)
    if result.startswith("refused"):
        print("the notes are full:", result)
        break
print(f"live notes: {len(store.live())}, characters: {store.total_chars():,} of {NOTES_MAX:,}")
