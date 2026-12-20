"""What the model is told about our tools, old set and new set, in characters."""
import json

from agent.budget import estimate_tokens
from agent.tools.coding import coding_tools
from agent.tools.precise import precise_tools

for title, toolset in (("Level 2", coding_tools), ("Level 3", precise_tools)):
    total = 0
    for definition in toolset(".").definitions():
        size = len(json.dumps(definition))
        total += size
        print(f"{title}  {definition['name']:13}{size:5}")
    tokens = estimate_tokens("x" * total)
    print(f"{title}  {'all':13}{total:5} characters, about {tokens} tokens\n")
