"""Four answers that do not fit a form, each with its exact problem line, then one repair."""
from agent.demo_workflows import ScriptedToolModel, answer
from agent.tools.precise import box
from agent.workflows.structured import Shape, ask_for
from agent.workflows.triage import LABELS

SHAPE = Shape({"label": box("One of: " + ", ".join(LABELS)), "order": box("The order number"),
               "units": box("How many units came back", "integer")}, allowed={"label": LABELS})
GOOD = '{"label": "refunds", "order": "1042", "units": 1}'
WRONG = ['Sure! Here you go: ' + GOOD, GOOD.replace("1}", '"one"}'),
         '{"label": "refunds", "units": 1}', GOOD.replace("refunds", "refund")]
print("Four prepared answers (our stand-in is acting):\n")
for text in WRONG:
    print("answer  " + text)
    print("problem " + "; ".join(SHAPE.problems(text)[1]) + "\n")
fixed = ScriptedToolModel([answer(WRONG[1]), answer(GOOD)])
result = ask_for(fixed, "Read ticket T-01.", SHAPE)
print(f"one repair: ok={result.ok}, {result.calls} calls, data={result.data}")
print("the second request began: " + fixed.calls[1][0]["content"].split("\n")[2])
stuck = ScriptedToolModel([answer(WRONG[1]), answer(WRONG[1])])
result = ask_for(stuck, "Read ticket T-01.", SHAPE)
print(f"still wrong: ok={result.ok} after {result.calls} calls; we give up and say so")
