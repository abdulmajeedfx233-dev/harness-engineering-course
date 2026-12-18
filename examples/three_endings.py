"""Three ways a run can end: a final answer, a cut-off reply, and the step limit."""
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.schema import CUT_OFF, ToolReply, tool_call
from agent.tools.coding import coding_tools

look = {"path": "shop"}
finishes = [ask("call_1", "list_dir", look), answer("Here is what is in shop/.")]
half = [ToolReply("I will list", [tool_call("call_1", "list_dir", look)], CUT_OFF)]
never = []
for number in range(1, 100):
    never.append(ask("call_" + str(number), "list_dir", look))

for name, script in [("finishes", finishes), ("cut off", half), ("never stops", never)]:
    result = run_agent("List the shop.", ScriptedToolModel(script),
                       coding_tools("."), max_steps=10)
    print(name, "->", result.stop, "after", result.steps, "step(s):", result.text)
