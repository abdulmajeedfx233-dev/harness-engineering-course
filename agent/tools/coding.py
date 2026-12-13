"""The Level 2 toolset: four tools for a coding agent, all inside one workspace."""
from agent.tools.fs import Workspace
from agent.tools.registry import Registry, Tool
from agent.tools.shell import Shell

PATH_ONLY = {
    "type": "object",
    "properties": {
        "path": {"type": "string",
                 "description": "Path relative to the project root, e.g. shop/refunds.py"},
    },
    "required": ["path"],
    "additionalProperties": False,
}

READ_FILE = (
    "Read a text file from the example-shop project and return all of its text. "
    "Use it before you change a file, so you know exactly what is in it. "
    "The path is relative to the project root, for example shop/refunds.py. "
    "Returns an error if the file does not exist or is outside the project."
)

LIST_DIR = (
    "List the files and folders inside one folder of the example-shop project. "
    "Use it to find where code lives before you read it. "
    "The path is relative to the project root; use . for the root itself. "
    "Folder names end with a slash."
)

RUN_TESTS = (
    "Run the shop's test suite (pytest on tests/shop) and return the counts "
    "of passed and failed tests, plus one line for each failure. "
    "Use it before a change to see what fails, and after a change to check it. "
    "It takes no inputs and always runs the same command."
)

WRITE_FILE = (
    "Replace the WHOLE contents of a file with the text you send. "
    "Anything you leave out is deleted, so always send the complete file. "
    "Read the file first. A person must approve every write."
)

WRITE_SCHEMA = {
    "type": "object",
    "properties": {
        "path": {"type": "string", "description": "Path relative to the project root"},
        "content": {"type": "string", "description": "The complete new file text"},
    },
    "required": ["path", "content"],
    "additionalProperties": False,
}

NO_INPUTS = {"type": "object", "properties": {}, "required": [],
             "additionalProperties": False}


def coding_tools(root):
    """A registry with the four Level 2 tools, all working inside `root`."""
    workspace = Workspace(root)
    shell = Shell(root)
    registry = Registry()
    registry.add(Tool("read_file", READ_FILE, PATH_ONLY, workspace.read_file))
    registry.add(Tool("list_dir", LIST_DIR, PATH_ONLY, workspace.list_dir))
    registry.add(Tool("run_tests", RUN_TESTS, NO_INPUTS, shell.run_tests))
    registry.add(Tool("write_file", WRITE_FILE, WRITE_SCHEMA, workspace.write_file,
                      needs_ok=True))
    return registry
