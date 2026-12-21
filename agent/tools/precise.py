"""The Level 3 toolset: seven tools designed for the one who uses them, a model."""
from agent.tools.command import Command
from agent.tools.edit import Editor
from agent.tools.registry import Registry, Tool
from agent.tools.search import Search
from agent.tools.shell import Shell


def box(note, kind="string"):
    """One box on a tool's form: its type, and a note for the model."""
    return {"type": kind, "description": note}


def form(boxes, required):
    """A whole form: which boxes there are, and which must be filled in."""
    return {"type": "object", "properties": boxes, "required": required,
            "additionalProperties": False}


PATH = box("Path relative to the project root, e.g. shop/refunds.py")
FOLDER = box("Look only in this folder, e.g. shop. Leave it out to look everywhere")

FIND_FILES = (
    "Find files by name. Use it when you know roughly what a file is called. "
    "Returns the paths of files whose name contains your text, 20 at most. "
    "To look for words inside files, use search_text instead."
)

SEARCH_TEXT = (
    "Find every line that contains some exact text, in all files or one folder. "
    "Use it to find where something is defined or used, before you view a file. "
    "Returns path, line number and line, 20 at most, with the total first. "
    "Capital and small letters must match. It does not understand patterns."
)

VIEW_FILE = (
    "Show up to 100 lines of a file, with line numbers, and say how long the file is. "
    "Always view a file before you change it. For a long file, pass start. "
    "The numbers and the bar are not part of the file: never copy them into an edit."
)

REPLACE_TEXT = (
    "Change one place in a file you have viewed. old_text must be copied exactly, "
    "spaces included, and must fit exactly one place; add a line above or below "
    "to make it unique. Everything outside old_text stays as it is. "
    "If anything is unclear, nothing is changed and you are told why. "
    "A person must approve each change."
)

CREATE_FILE = (
    "Make a new file. It never replaces a file that exists: use replace_text for that. "
    "Missing folders are created. A person must approve each new file."
)

RUN_TESTS = (
    "Run the shop's tests and return how many passed and failed, plus one line "
    "for each failure. Use it before a change to see what fails, and after every "
    "change to check it. It takes no inputs."
)

RUN_COMMAND = (
    "Run one program inside the project and return its exit code and output. "
    "Use it only when no other tool fits. It is stopped after 30 seconds, it can't "
    "ask questions, and long output is cut in the middle. No pipes or other shell "
    "signs. A person must approve each command."
)


def precise_tools(root, protected=()):
    """A registry with the seven Level 3 tools, all working inside `root`."""
    editor, search = Editor(root, protected), Search(root)
    registry = Registry(max_chars=10_000)  # each tool below has its own limit first
    registry.add(Tool("find_files", FIND_FILES,
                      form({"name": box("Part of the file name, e.g. refund"),
                            "folder": FOLDER}, ["name"]), search.find_files, idempotent=True))
    registry.add(Tool("search_text", SEARCH_TEXT,
                      form({"text": box("The exact text to look for"),
                            "folder": FOLDER}, ["text"]), search.search_text, idempotent=True))
    registry.add(Tool("view_file", VIEW_FILE,
                      form({"path": PATH, "start": box("First line to show", "integer")},
                           ["path"]), editor.view_file, idempotent=True))
    registry.add(Tool("replace_text", REPLACE_TEXT,
                      form({"path": PATH, "old_text": box("The exact text to replace"),
                            "new_text": box("The text to put in its place")},
                           ["path", "old_text", "new_text"]),
                      editor.replace_text, needs_ok=True,
                      already_done=lambda a: editor.edit_applied(a["path"], a["old_text"], a["new_text"])))
    registry.add(Tool("create_file", CREATE_FILE,
                      form({"path": PATH, "content": box("All the text of the new file")},
                           ["path", "content"]), editor.create_file, needs_ok=True,
                      already_done=lambda a: editor.file_created(a["path"], a["content"])))
    registry.add(Tool("run_tests", RUN_TESTS, form({}, []), Shell(root).run_tests, idempotent=True))
    registry.add(Tool("run_command", RUN_COMMAND,
                      form({"command": box("The program and its inputs, "
                                           "e.g. python -m pytest -q tests/shop")},
                           ["command"]), Command(root).run_command, needs_ok=True))
    registry.editor = editor           # Level 5: resume restores what the editor had seen
    return registry
