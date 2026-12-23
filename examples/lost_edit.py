"""One file, two writers: a plain write loses a line; the editor refuses; a gap is left."""
import threading

from agent.loop import run_agent
from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.tools.edit import Editor
from agent.tools.precise import box, form, precise_tools
from agent.tools.registry import Tool
from agent.workflows.parallel import run_all
from examples._scratch_shop import fresh

PATH = "shop/pricing.py"
A_EDIT = ('CENT = Decimal("0.01")', 'CENT = Decimal("0.01")\nMAX_PERCENT = 50')
B_EDIT = ('"""Round to whole cents; a half cent rounds up."""',
          '"""Round to whole cents. A half cent rounds up."""')


def state(folder):
    with open(folder + "/" + PATH, encoding="utf-8") as f:
        text = f.read()
    return {"A's line": "MAX_PERCENT" in text, "B's line": "cents. A half" in text}


def viewed_text(result):
    """The file's text from a view_file result: drop the head and the 'n | ' numbers."""
    return "\n".join(row.partition(" | ")[2] for row in result.split("\n")[1:]) + "\n"


def helper(old, new, plain):
    """A stand-in helper: view the file, then write its one change, then say Done."""
    def go(call_id, messages):
        results = [m["content"] for m in messages if m["role"] == "tool"]
        if not results or "has changed since you viewed" in results[-1]:
            return ask(call_id, "view_file", {"path": PATH})
        if results[-1].startswith(PATH + ", lines"):
            if plain:      # the whole file goes back, with this helper's change in it
                text = viewed_text(results[-1]).replace(old, new)
                return ask(call_id, "put_file", {"path": PATH, "text": text})
            change = {"path": PATH, "old_text": old, "new_text": new}
            return ask(call_id, "replace_text", change)
        return answer("Done.")
    return RuleModel([], go)


def registry(folder, both_viewed, role, a_wrote):
    """Level 3's tools plus a plain whole-file write. role: "plain", "first" or "second"."""
    tools = precise_tools(folder)
    view, replace = tools.tools["view_file"], tools.tools["replace_text"]
    looked, viewing, writing = [], view.func, replace.func

    def view_then_wait(**args):
        text = viewing(**args)
        if not looked:                   # the first view waits until both helpers have viewed
            looked.append(1)
            both_viewed.wait(20)
        return text

    def write_in_turn(**args):
        if role == "second":
            a_wrote.wait(20)             # B writes only after A has written
        text = writing(**args)
        if role == "first":
            a_wrote.set()
        return text

    def put_file(path, text):
        with open(folder + "/" + path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return "written " + path
    view.func, replace.func = view_then_wait, write_in_turn
    boxes = {"path": box("Path"), "text": box("The whole new text")}
    tools.add(Tool("put_file", "Write the whole file.", form(boxes, ["path", "text"]),
                   put_file, needs_ok=True))
    return tools


def two_helpers(folder, plain):
    both, wrote = threading.Barrier(2), threading.Event()
    jobs = []
    for (old, new), role in ((A_EDIT, "first"), (B_EDIT, "second")):
        tools = registry(folder, both, "plain" if plain else role, wrote)
        jobs.append(lambda t=tools, o=old, n=new: run_agent(
            "job", helper(o, n, plain), t, max_steps=8, approve=lambda call: True))
    return run_all(jobs, workers=2)


def gap(folder):
    """Both editors past the check at the same moment: each saves from the text it checked."""
    a, b = Editor(folder), Editor(folder)
    a.view_file(PATH), b.view_file(PATH)
    inside = threading.Barrier(2)
    for editor in (a, b):
        real = editor.save

        def slow(path, text, real=real):
            inside.wait(20)               # both have passed the check; now both save
            real(path, text)
        editor.save = slow
    run_all([lambda: a.replace_text(PATH, *A_EDIT), lambda: b.replace_text(PATH, *B_EDIT)], 2)


if __name__ == "__main__":
    print("1. A plain write: each helper reads the file, changes one place, writes it back")
    folder = fresh("lost-plain")
    done = two_helpers(folder, plain=True)
    print("   helpers say:", [d.value.text for d in done], "| the file holds:", state(folder))
    print("\n2. Level 3's editor remembers how the file looked when each helper viewed it")
    folder = fresh("lost-editor")
    done = two_helpers(folder, plain=False)
    refusals = [m["content"].replace("\n", " ") for d in done
                for m in d.value.conv.messages if m["role"] == "tool" and m["is_error"]]
    print("   the second write was refused:", refusals)
    print("   the helper viewed again and wrote:", [d.value.text for d in done], state(folder))
    print("\n3. The gap that is left: between the check and the write there is a moment.")
    folder = fresh("lost-gap")
    gap(folder)
    print("   both helpers forced into it:", state(folder))
    print("   A check makes a lost line rare. It does not make it impossible.")
