"""Where is line_for used? Send every file, or search. Count what the model must read."""
from agent.budget import estimate_tokens
from agent.tools.search import Search

search = Search(".")
everything = ""
for path in search.all_files("."):
    with open(path, encoding="utf-8") as f:
        everything += f.read()
print("every file:", f"{len(everything):,}", "characters, about",
      f"{estimate_tokens(everything):,}", "tokens")

answer = search.search_text("line_for", "shop")
print("one search:", len(answer), "characters, about", estimate_tokens(answer), "tokens")
print(answer)
