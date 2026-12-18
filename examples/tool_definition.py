"""What the model is shown about our tools: names, descriptions and schemas."""
import json

from agent.tools.coding import coding_tools

definitions = coding_tools(".").definitions()
print(json.dumps(definitions[0], indent=2))
print()
for definition in definitions:
    size = len(json.dumps(definition))
    print(definition["name"], "-", size, "characters, sent with every request")
