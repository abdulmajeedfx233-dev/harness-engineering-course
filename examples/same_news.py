"""Three real test runs on unchanged code: three texts, one plain text."""
import re

from agent.control.loopguard import plain
from agent.schema import tool_call
from agent.tools.precise import precise_tools
from examples._scratch import copy

workspace = copy()
registry = precise_tools(workspace)
texts = []
for n in range(1, 4):
    call = tool_call(f"c{n}", "run_command", {"command": "python -m pytest -q -p no:cacheprovider tests/shop"})
    texts.append(registry.dispatch(call, approve=lambda c: True)["content"])
    print(f"--- run {n}: {texts[-1].splitlines()[-1]}")
print()
print("the texts are different:", len(set(texts)) > 1)
print("the lines that differ:")
for text in texts:
    print("  " + re.findall(r"^.*(?:passed|failed).*$", text, flags=re.M)[-1])
print()
plains = [plain(t) for t in texts]
print("after plain(): " + plains[0].splitlines()[-1])
print("the three plain texts are equal:", len(set(plains)) == 1)
print('"1 failed" to "2 failed" is still news:', plain("1 failed, 6 passed") != plain("2 failed, 5 passed"))
