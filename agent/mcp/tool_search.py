"""Our own small tool search: the model starts with one tool, find_tools, and gets only what
it finds. Found tools are added to the registry; the loop reads the list again every step."""
from agent.tools.precise import box, form
from agent.tools.registry import Tool

FIND_TOOLS = ("Look for a tool by what it does. Most tools are not in your list until "
              "you find them here. Use a few plain words, e.g. cancel invoice.")


class ToolSearch:
    def __init__(self, registry, shelf, most=5):
        self.registry, self.shelf, self.most = registry, shelf, most
        shape = form({"words": box("What the tool should do")}, ["words"])
        registry.add(Tool("find_tools", FIND_TOOLS, shape, self.find))

    @staticmethod
    def score(tool, words):
        """How many of the words stand in the tool's name and description."""
        text = (tool.name + " " + tool.description).lower()
        return sum(1 for word in words if word in text)

    def find(self, words):
        wanted = [w for w in words.lower().split() if len(w) > 3]     # four letters or more
        by_score = lambda tool: -self.score(tool, wanted)     # noqa: E731  best first
        ranked = sorted(self.shelf, key=by_score)             # a tie keeps the shelf order
        found = [tool for tool in ranked[:self.most] if self.score(tool, wanted) > 0]
        if not found:
            areas = sorted({tool.name.split("__")[0] for tool in self.shelf})
            raise ValueError(f"nothing matches '{words}'. Try one of these areas: "
                             + ", ".join(areas))
        for tool in found:
            self.registry.add(tool)
        return "Added to your list:\n" + "\n".join(f"{t.name}: {t.description}" for t in found)
