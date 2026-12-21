"""Meaning versus exact: four real cases from the saved index (no model needed)."""
import os
import sys
import tempfile

from agent.cli import copy_project
from agent.context.meaning import load_index, meaning_tool, saved_embedder, search, stale_chunks
from agent.tools.search import Search

HERE = os.path.dirname(os.path.abspath(__file__))
index = load_index(os.path.join(HERE, "..", "agent", "context", "shop_index.json"))
embed = saved_embedder(index)

if sys.argv[1:2] == ["--stale"]:
    stale = stale_chunks(index, sys.argv[2])
    print(f"index built {index['date']}; workspace {sys.argv[2]}")
    print(f"{len(stale)} of {len(index['chunks'])} chunks no longer match their saved text:")
    for line in stale:
        print("  " + line)
    raise SystemExit(0)

work = copy_project(tempfile.mkdtemp())
exact = Search(work)
cases = [("1. meaning finds what exact misses", "give the buyer their cash back", "give the buyer their cash back"),
         ("2. exact wins on names", "ROUND_DOWN", "ROUND_DOWN"),
         ("3. meaning always answers", "where is sales tax added", "tax"),
         ("4. the top hit is not always right", "price of one item", "price_of"),
         ("4b. where something is called", "where is place_order called", "place_order(")]
for title, query, text in cases:
    print(f"\n{title}")
    print(f"  question: {query!r}")
    found = []
    for folder in ("shop", "tests"):       # the code and its tests, not the notes
        found += [line for line in exact.search_text(text, folder).splitlines() if ":" in line and line[0] != "n"]
    print(f"  search_text {text!r}: " + (f"{len(found)} found" if found else
          f"no line contains {text!r}. The search worked; there is nothing to find."))
    for line in found:
        print("    " + line)
    print("  by meaning:")
    for score, chunk in search(index, embed([query])[0], 3):
        print(f"    {score:.3f}  {chunk['where']:<22} {chunk['name']}")
tool = meaning_tool(index, embed)
import json
print(f"\nthe search_meaning tool's definition would add {len(json.dumps({'name': tool.name, 'description': tool.description, 'schema': tool.schema})):,} characters to every request (not used in the rerun)")
